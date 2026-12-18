"""Read-only GitHub adapter for control.GitHubPort (WF08, WF09, WF10, WF14).

Reads go through the already-authenticated gh CLI as `gh api --method GET <path>`.
This module never reads, sets, prints or stores credentials: gh owns authentication, the
environment is inherited unchanged, and error messages carry only an HTTP status.
merge() refuses unconditionally, so this adapter has no remote write path.

Fail-closed rules: a read that is incomplete, unparseable, forbidden, rate-limited, or not
bound to the expected repo, PR, head and task raises. control._gate turns any raise into HOLD.
Review evidence for the security and acceptance roles comes only from the injected trusted
reader, never from PR text. A CI check is trusted only when its app ID matches AND the injected
trusted provenance reader proves that the exact run executed the controller-approved workflow blob
(present at PR head, the protected base branch tip and the PR merge commit) and the controller-pinned
assertion digest read from the controller-pinned assertion base revision. That base may be older and need
not contain the approved workflow. Provenance is bound to repo, PR number, PR head, run ID, run attempt, workflow path, event, and the PR base/merge snapshot the run was built on.
Path, event or app ID alone never proves trust, and without both injected inputs every CI check is untrusted.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import control

GH_TIMEOUT_SECONDS = 60
PAGE_SIZE = 100
_FULL_NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_BRANCH = re.compile(r"^[A-Za-z0-9._/-]+$")
_HTTP_STATUS = re.compile(r"HTTP (\d{3})")
_BLOB_SHA = re.compile(r"[0-9a-f]{40}\Z")
_COMMIT_SHA = re.compile(r"[0-9a-f]{40}\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ASSERTION_PATH = re.compile(r"workflow-dagu/test_[^/]+\.py\Z")  # same selection as the workflow's ls-tree grep

# Bootstrap baseline regression pins: approved main commit, its tree, and the digest of its assertion set
# (workflow-dagu/test_bridge.py and workflow-dagu/test_dagu.py). They are used only to regress the trusted-base
# check; they approve no workflow blob. test_github_read.py is NOT pinned: it stays supplemental until it is
# independently reviewed and pinned.
BOOTSTRAP_BASE_SHA = "5d9a0577e28274c29d6c241989d72effe5884170"
BOOTSTRAP_TREE_SHA = "dbc43b9e62ee967cb30059d4379c4b2fe936b018"
BOOTSTRAP_ASSERTIONS_DIGEST = "55f4d8e031e9ac9267cc43491d89b72f66398dbb629f967f8f068313092e941b"
GATE_JOB_NAME = "workflow-gate"
TRUSTED_ASSERTION_STEP = "Run trusted-base assertions against PR code"

Runner = Callable[[List[str]], Tuple[int, str, str]]


class GhReadError(Exception):
    """A read failed or returned something that cannot be trusted. Authorizes nothing."""

    def __init__(self, message: str, status: Optional[int] = None, not_protected: bool = False) -> None:
        super().__init__(message)
        self.status = status
        self.not_protected = not_protected


class RemoteWriteRefused(RuntimeError):
    """merge() is refused: this adapter is read-only by design."""


@dataclass(frozen=True)
class ApprovedWorkflow:
    """Controller-pinned identity of the approved CI workflow file.

    The blob must be present at PR head, at the protected base branch tip and at the PR merge commit.
    """

    blob_sha: str  # git blob SHA of the approved workflow file

    def __post_init__(self) -> None:
        if not isinstance(self.blob_sha, str) or not _BLOB_SHA.match(self.blob_sha):
            raise ValueError("blob_sha must be a lowercase 40-hex git blob SHA")


@dataclass(frozen=True)
class AssertionBase:
    """Controller-pinned identity of the independent assertion set and the older base commit it is read from.

    Separate from the approved workflow: this base need not contain the approved workflow blob.
    """

    base_sha: str  # trusted base commit the assertion set is read from
    assertions_digest: str  # sha256 of the independent pinned assertion set

    def __post_init__(self) -> None:
        if not isinstance(self.base_sha, str) or not _COMMIT_SHA.match(self.base_sha):
            raise ValueError("base_sha must be a lowercase 40-hex trusted base commit SHA")
        if not isinstance(self.assertions_digest, str) or not _DIGEST.match(self.assertions_digest):
            raise ValueError("assertions_digest must be a lowercase 64-hex sha256")


@dataclass(frozen=True)
class WorkflowProvenance:
    """Trusted controller evidence that one CI run executed the workflow and assertions named here."""

    repo_id: int
    run_id: int
    head_sha: str
    workflow_path: str
    blob_sha: str
    assertions_digest: str
    base_sha: str
    approved: bool
    pr_number: int  # the PR the run's pull_requests metadata names
    run_attempt: int  # the run attempt the approved job ran in
    run_base_sha: str  # the PR base SHA the run was built against (run.pull_requests base)


def _default_runner(argv: List[str]) -> Tuple[int, str, str]:
    env = dict(os.environ, GH_PROMPT_DISABLED="1")  # no interactive prompts; credentials are not touched
    done = subprocess.run(argv, capture_output=True, encoding="utf-8", errors="replace",
                          timeout=GH_TIMEOUT_SECONDS, check=False, stdin=subprocess.DEVNULL, env=env)
    return done.returncode, done.stdout, done.stderr


def _obj(value) -> dict:
    return value if isinstance(value, dict) else {}


def _items(value) -> list:
    return value if isinstance(value, list) else []


def _text(obj, key: str) -> str:
    value = _obj(obj).get(key)
    return value if isinstance(value, str) else ""


def _strings(value) -> List[str]:
    return [x for x in _items(value) if isinstance(x, str) and x]


def _contexts(value) -> List[str]:
    return [c for c in (_text(item, "context") for item in _items(value)) if c]


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_sha(value) -> bool:
    return isinstance(value, str) and bool(control.HEX40.match(value))


def _flag(obj, key: str) -> bool:
    value = _obj(obj).get(key)
    if not isinstance(value, bool):
        raise GhReadError(f"branch protection incomplete: {key}")
    return value


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise GhReadError(f"provenance: {message}")


def _gh_get(runner: Runner, path: str):
    """The only transport: `gh api --method GET <path>`. Errors carry an HTTP status at most."""
    argv = ["gh", "api", "--method", "GET", path]
    try:
        rc, out, err = runner(argv)
    except subprocess.TimeoutExpired:
        raise GhReadError("gh api timed out") from None
    except OSError:
        raise GhReadError("gh CLI unavailable") from None
    if rc != 0:
        match = _HTTP_STATUS.search(err or "")
        status = int(match.group(1)) if match else None
        raise GhReadError(f"gh api failed (HTTP {status})", status, "Branch not protected" in (err or ""))
    try:
        return json.loads(out)
    except (TypeError, ValueError):
        raise GhReadError("gh api returned unparseable JSON") from None


class GitHubReadAdapter(control.GitHubPort):
    """One adapter per (repo, PR, task). Every read is bound to these values."""

    def __init__(self, policy: control.RepoPolicy, *, pr_number: int, task_id: str, task_branch: str,
                 workflow_path: str, review_reader, workflow_event: str = "pull_request",
                 provenance_reader=None, approved_workflow: Optional[ApprovedWorkflow] = None,
                 assertion_base: Optional[AssertionBase] = None, runner: Optional[Runner] = None) -> None:
        if not _FULL_NAME.match(policy.full_name) or not _is_int(policy.repo_id) or policy.repo_id <= 0:
            raise ValueError("policy needs a full owner/name and a positive repo id")
        if not _is_int(pr_number) or pr_number <= 0 or not task_id or not workflow_path:
            raise ValueError("pr_number, task_id and workflow_path are required")
        if not task_branch or not _BRANCH.match(task_branch):
            raise ValueError("task_branch must be a plain branch name")
        if review_reader is None or not callable(getattr(review_reader, "read", None)):
            raise TypeError("a trusted review evidence reader with read(task_id, head) is required")
        if provenance_reader is not None and not callable(getattr(provenance_reader, "read", None)):
            raise TypeError("provenance_reader must expose read(run_id, head)")
        if approved_workflow is not None and not isinstance(approved_workflow, ApprovedWorkflow):
            raise TypeError("approved_workflow must be an ApprovedWorkflow")
        if assertion_base is not None and not isinstance(assertion_base, AssertionBase):
            raise TypeError("assertion_base must be an AssertionBase")
        self._policy = policy
        self._pr = pr_number
        self._task_id = task_id
        self._task_branch = task_branch
        self._workflow_path = workflow_path
        self._workflow_event = workflow_event
        self._reader = review_reader
        # Default deny: without both trusted inputs no CI check can be trusted (see _is_trusted_workflow).
        self._provenance_reader = provenance_reader
        self._approved = approved_workflow
        self._base = assertion_base
        self._runner = runner or _default_runner
        self._repo = f"repos/{policy.full_name}"
        self._repo_verified = False

    # -- transport -------------------------------------------------------------------------

    def _api(self, path: str):
        return _gh_get(self._runner, path)

    def _page(self, path: str) -> list:
        """A list endpoint read as one page. A full page means more data exists, so fail closed."""
        data = self._api(f"{path}?per_page={PAGE_SIZE}")
        if not isinstance(data, list) or len(data) >= PAGE_SIZE:
            raise GhReadError("list response is not a complete single page")
        return data

    def _verify_repo(self) -> None:
        if self._repo_verified:
            return
        repo = _obj(self._api(self._repo))
        if repo.get("id") != self._policy.repo_id or repo.get("full_name") != self._policy.full_name:
            raise GhReadError("repository ID or name does not match the policy")
        self._repo_verified = True

    def _pull(self) -> dict:
        self._verify_repo()
        pull = _obj(self._api(f"{self._repo}/pulls/{self._pr}"))
        if pull.get("number") != self._pr:
            raise GhReadError("PR response does not match the bound PR number")
        return pull

    def _approvals(self) -> Tuple[Tuple[str, str], ...]:
        """Latest non-comment review per login; only a current APPROVED state counts."""
        latest: Dict[str, Tuple[str, str]] = {}
        for raw in self._page(f"{self._repo}/pulls/{self._pr}/reviews"):
            item = _obj(raw)
            state = _text(item, "state")
            login = _text(item.get("user"), "login")
            if login and state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                latest[login] = (state, _text(item, "commit_id"))
        return tuple(sorted((login, sha) for login, (state, sha) in latest.items()
                            if state == "APPROVED" and sha))

    def _workflow_runs_by_suite(self, head: str) -> Dict[int, dict]:
        data = _obj(self._api(f"{self._repo}/actions/runs?head_sha={head}&per_page={PAGE_SIZE}"))
        runs = data.get("workflow_runs")
        if not isinstance(runs, list) or not _is_int(data.get("total_count")) or data["total_count"] > len(runs):
            raise GhReadError("workflow run list is incomplete or malformed")
        by_suite: Dict[int, dict] = {}
        for raw in runs:
            suite = _obj(raw).get("check_suite_id")
            if _is_int(suite):
                # Two runs in one suite cannot be bound to a single run ID: mark the suite ambiguous.
                by_suite[suite] = {} if suite in by_suite else _obj(raw)
        return by_suite

    def _is_trusted_workflow(self, run: dict, head: str) -> bool:
        """Trust needs the path, event and repo checks AND trusted provenance for this exact run.

        Path, event and app ID are claims made by GitHub's run object, and a PR can change the
        workflow file and the tests it runs, so they only select the candidate run.
        """
        if self._provenance_reader is None or self._approved is None or self._base is None:
            return False  # default deny
        if not (run.get("path") == self._workflow_path and run.get("event") == self._workflow_event
                and run.get("head_sha") == head
                and _obj(run.get("repository")).get("id") == self._policy.repo_id
                and _obj(run.get("head_repository")).get("id") == self._policy.repo_id):
            return False
        run_id = run.get("id")
        if not _is_int(run_id) or run_id <= 0:
            return False
        prov = self._provenance_reader.read(run_id, head)  # trusted controller evidence; errors propagate
        attempt = run.get("run_attempt")
        return (isinstance(prov, WorkflowProvenance) and prov.approved is True
                and prov.repo_id == self._policy.repo_id and prov.run_id == run_id
                and prov.pr_number == self._pr and prov.head_sha == head
                and _is_int(attempt) and prov.run_attempt == attempt
                and prov.workflow_path == self._workflow_path
                and prov.blob_sha == self._approved.blob_sha
                and prov.assertions_digest == self._base.assertions_digest
                and prov.base_sha == self._base.base_sha)

    def _branch_rulesets(self) -> List[dict]:
        """Details of active branch-targeted rulesets; bypass actors are needed for admin enforcement."""
        details: List[dict] = []
        for entry in self._page(f"{self._repo}/rulesets"):
            item = _obj(entry)
            target, enforcement = item.get("target"), item.get("enforcement")
            if not isinstance(target, str) or not isinstance(enforcement, str):
                raise GhReadError("ruleset entry missing target or enforcement")
            if target != "branch" or enforcement != "active":
                continue
            if not _is_int(item.get("id")):
                raise GhReadError("ruleset entry missing id")
            detail = _obj(self._api(f"{self._repo}/rulesets/{item['id']}"))
            if not isinstance(detail.get("bypass_actors"), list):
                raise GhReadError("ruleset bypass actors not readable")
            details.append(detail)
        return details

    # -- GitHubPort reads -------------------------------------------------------------------

    def read_pull(self, number: int) -> control.PullState:
        if number != self._pr:
            raise ValueError("adapter is bound to one PR number")
        pull = self._pull()
        head = _obj(pull.get("head"))
        base = _obj(pull.get("base"))
        if _obj(head.get("repo")).get("id") != self._policy.repo_id:
            raise GhReadError("head repository is missing or is not the target repository")
        mergeable = pull.get("mergeable")
        merge_commit = pull.get("merge_commit_sha")
        return control.PullState(
            repo_full_name=self._policy.full_name,
            repo_id=self._policy.repo_id,
            number=self._pr,
            task_id=self._task_id if head.get("ref") == self._task_branch else "",
            base=_text(base, "ref"),
            head=_text(head, "sha"),
            author=_text(pull.get("user"), "login"),
            state=_text(pull, "state"),
            merged=pull.get("merged") is True,
            mergeable=mergeable if isinstance(mergeable, bool) else None,
            merge_commit=merge_commit if isinstance(merge_commit, str) else None,
            approvals=self._approvals(),
        )

    def read_reviews(self, task_id: str, head: str) -> List[control.ReviewRecord]:
        if task_id != self._task_id or not _is_sha(head):
            raise ValueError("reviews are read only for the bound task and a full 40-hex head")
        if _text(self._pull().get("head"), "sha") != head:
            raise GhReadError("requested head is not the PR's current head")
        records = list(self._reader.read(task_id, head))  # trusted controller evidence only
        if not all(isinstance(r, control.ReviewRecord) and r.head == head for r in records):
            raise GhReadError("review evidence is not a ReviewRecord bound to this head")
        return records

    def read_checks(self, head: str) -> List[control.CheckRun]:
        if not _is_sha(head):
            raise ValueError("head must be a full 40-hex SHA")
        self._verify_repo()
        data = _obj(self._api(f"{self._repo}/commits/{head}/check-runs?filter=latest&per_page={PAGE_SIZE}"))
        runs = data.get("check_runs")
        if not isinstance(runs, list) or not _is_int(data.get("total_count")) or data["total_count"] > len(runs):
            raise GhReadError("check-run list is incomplete or malformed")
        trusted_app_id = self._policy.trusted_ci_app_id
        workflow_runs: Optional[Dict[int, dict]] = None  # fetched only if a trusted app is claimed
        out: List[control.CheckRun] = []
        for raw in runs:
            run = _obj(raw)
            app_id = _obj(run.get("app")).get("id")
            observed = app_id if _is_int(app_id) and app_id > 0 else -1  # -1 never equals a trusted ID
            if trusted_app_id > 0 and app_id == trusted_app_id:
                if workflow_runs is None:
                    workflow_runs = self._workflow_runs_by_suite(head)
                wf = workflow_runs.get(_obj(run.get("check_suite")).get("id"))
                if wf is None or not self._is_trusted_workflow(wf, head):
                    observed = -1  # right app, unproven workflow: untrusted
            conclusion = run.get("conclusion")
            out.append(control.CheckRun(
                name=_text(run, "name"), head=_text(run, "head_sha"), status=_text(run, "status"),
                conclusion=conclusion if isinstance(conclusion, str) else None, app_id=observed))
        return out

    def read_protection(self, branch: str) -> control.Protection:
        if not _BRANCH.match(branch):
            raise ValueError("invalid branch name")
        self._verify_repo()
        classic: Optional[dict] = None
        try:
            classic = self._api(f"{self._repo}/branches/{branch}/protection")
        except GhReadError as exc:
            if not exc.not_protected:  # 403/404 for any other reason is a read failure, not "no protection"
                raise
        if classic is not None and not isinstance(classic, dict):
            raise GhReadError("branch protection response is malformed")
        rules = self._page(f"{self._repo}/rules/branches/{branch}")
        rulesets = self._branch_rulesets()
        if classic is None and not rules and not rulesets:
            raise GhReadError("no readable branch protection or active branch ruleset")

        required: set = set()
        approvals = 0
        admins_enforced = False
        classic_forbids_force = False
        if classic is not None:
            for key in ("required_status_checks", "required_pull_request_reviews",
                        "enforce_admins", "allow_force_pushes"):
                if key not in classic:
                    raise GhReadError(f"branch protection incomplete: {key}")
            if classic["required_status_checks"] is not None:
                status = _obj(classic["required_status_checks"])
                required.update(_strings(status.get("contexts")))
                required.update(_contexts(status.get("checks")))
            if classic["required_pull_request_reviews"] is not None:
                count = _obj(classic["required_pull_request_reviews"]).get("required_approving_review_count")
                if not _is_int(count):
                    raise GhReadError("branch protection incomplete: required_approving_review_count")
                approvals = max(approvals, count)
            admins_enforced = _flag(classic["enforce_admins"], "enabled")
            classic_forbids_force = not _flag(classic["allow_force_pushes"], "enabled")

        ruleset_forbids_force = False
        for rule in rules:
            item = _obj(rule)
            kind, params = item.get("type"), _obj(item.get("parameters"))
            if kind == "pull_request" and _is_int(params.get("required_approving_review_count")):
                approvals = max(approvals, params["required_approving_review_count"])
            elif kind == "required_status_checks":
                required.update(_contexts(params.get("required_status_checks")))
            elif kind == "non_fast_forward":
                ruleset_forbids_force = True

        bypass_free = not any(detail["bypass_actors"] for detail in rulesets)
        return control.Protection(
            branch=branch,
            required_checks=tuple(sorted(required)),
            required_approvals=approvals,
            enforce_admins=admins_enforced and bypass_free,
            allow_force_push=not (classic_forbids_force or ruleset_forbids_force),
        )

    def is_ancestor(self, sha: str, branch: str) -> bool:
        if not _is_sha(sha) or not _BRANCH.match(branch):
            raise ValueError("ancestor check needs a 40-hex SHA and a branch name")
        self._verify_repo()
        status = _obj(self._api(f"{self._repo}/compare/{sha}...{branch}")).get("status")
        return status in ("ahead", "identical")

    # -- writes are refused -----------------------------------------------------------------

    def merge(self, number: int, head: str):
        raise RemoteWriteRefused("read-only GitHub adapter: merge refused; no request was sent")


class WorkflowProvenanceReader:
    """Read-only provenance for one CI run, built only from GET reads through _gh_get.

    read(run_id, head) returns WorkflowProvenance(approved=True) only when every check passes. A mismatch,
    an incomplete list, an unreadable object or a missing step raises GhReadError, which control._gate turns
    into HOLD. Logs are never read: the trusted step is judged from the run's job/step status objects.
    """

    def __init__(self, policy: control.RepoPolicy, *, pr_number: int, workflow_path: str, approved: ApprovedWorkflow,
                 assertion_base: AssertionBase, base_tree_sha: str, runner: Optional[Runner] = None,
                 event: str = "pull_request") -> None:
        if not _FULL_NAME.match(policy.full_name) or not _is_int(policy.repo_id) or policy.repo_id <= 0:
            raise ValueError("policy needs a full owner/name and a positive repo id")
        if not _is_int(pr_number) or pr_number <= 0 or not workflow_path:
            raise ValueError("pr_number and workflow_path are required")
        if not isinstance(approved, ApprovedWorkflow):
            raise TypeError("approved must be an ApprovedWorkflow")
        if not isinstance(assertion_base, AssertionBase):
            raise TypeError("assertion_base must be an AssertionBase")
        if not isinstance(base_tree_sha, str) or not _COMMIT_SHA.match(base_tree_sha):
            raise ValueError("base_tree_sha must be a lowercase 40-hex git tree SHA")
        self._policy = policy
        self._pr = pr_number
        self._path = workflow_path
        self._approved = approved
        self._base = assertion_base
        self._tree = base_tree_sha
        self._event = event
        self._runner = runner or _default_runner
        self._repo = f"repos/{policy.full_name}"

    def _blob(self, sha: str) -> bytes:
        obj = _obj(_gh_get(self._runner, f"{self._repo}/git/blobs/{sha}"))
        _require(obj.get("encoding") == "base64" and isinstance(obj.get("content"), str), "blob content unreadable")
        try:
            # GitHub wraps base64 at 60 columns, so line breaks are removed before strict decoding.
            data = base64.b64decode(obj["content"].replace("\n", ""), validate=True)
        except ValueError:  # binascii.Error is a ValueError
            raise GhReadError("provenance: blob content is not valid base64") from None
        _require(_is_int(obj.get("size")) and obj["size"] == len(data), "blob size mismatch")
        # The bytes must hash to the tree entry's git blob SHA, so the digest is over committed content.
        _require(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == sha, "blob does not match its git SHA")
        return data

    def _approved_blob_at(self, ref: str, where: str) -> None:
        obj = _obj(_gh_get(self._runner, f"{self._repo}/contents/{self._path}?ref={ref}"))
        _require(obj.get("type") == "file" and obj.get("sha") == self._approved.blob_sha,
                 f"approved workflow blob is not present at {where}")

    def _run_pr_base(self, run: dict, head: str) -> str:
        """The run must name exactly one entry for this PR, in this repo, at this head; returns the base SHA it was built on.

        Unrelated PR entries (a run may list several PRs sharing one head) are ignored; only the bound number counts.
        """
        repo_id = self._policy.repo_id
        bound = [pr for pr in (_obj(raw) for raw in _items(run.get("pull_requests")))
                 if _is_int(pr.get("number")) and pr["number"] == self._pr]
        _require(len(bound) == 1, "run must name exactly one entry for the bound pull request")
        pr = bound[0]
        pr_head, pr_base = _obj(pr.get("head")), _obj(pr.get("base"))
        _require(pr_head.get("sha") == head
                 and _obj(pr_head.get("repo")).get("id") == repo_id and _obj(pr_base.get("repo")).get("id") == repo_id,
                 "run pull request metadata does not match the bound PR, repo and head")
        _require(_is_sha(pr_base.get("sha")), "run base SHA is missing")
        return pr_base["sha"]

    def read(self, run_id: int, head: str) -> WorkflowProvenance:
        if not _is_int(run_id) or run_id <= 0 or not _is_sha(head):
            raise ValueError("run_id must be a positive integer and head a full 40-hex SHA")
        repo_id = self._policy.repo_id

        # 1. The exact run: repo, event, workflow path, head, attempt, and the PR snapshot (base) it was built on.
        run = _obj(_gh_get(self._runner, f"{self._repo}/actions/runs/{run_id}"))
        _require(run.get("id") == run_id, "run ID does not match")
        _require(_obj(run.get("repository")).get("id") == repo_id
                 and _obj(run.get("head_repository")).get("id") == repo_id, "run is not in the target repository")
        _require(run.get("event") == self._event and run.get("path") == self._path, "run event or workflow path mismatch")
        _require(run.get("head_sha") == head, "run was not executed for this head")
        attempt = run.get("run_attempt")
        _require(_is_int(attempt) and attempt > 0, "run attempt is missing")
        run_base = self._run_pr_base(run, head)

        # 2. The PR is still this PR and head, in the target repository, and its base is still the run's base.
        pull = _obj(_gh_get(self._runner, f"{self._repo}/pulls/{self._pr}"))
        pull_head = _obj(pull.get("head"))
        _require(pull.get("number") == self._pr and pull_head.get("sha") == head
                 and _obj(pull_head.get("repo")).get("id") == repo_id, "PR head does not match the run")
        pull_base = _obj(pull.get("base"))
        base_ref = _text(pull_base, "ref")
        _require(bool(_BRANCH.match(base_ref)), "PR base branch is missing")
        _require(pull_base.get("sha") == run_base, "PR base is not the base the run was built against (stale base)")
        merge_sha = pull.get("merge_commit_sha")
        _require(_is_sha(merge_sha), "PR merge commit is missing; merge provenance is required")

        # 3. The protected base tip is still the run's base, and the approved workflow blob is present at PR head,
        #    at the protected base tip and at the merge commit.
        self._approved_blob_at(head, "PR head")
        tip = _obj(_obj(_gh_get(self._runner, f"{self._repo}/branches/{base_ref}")).get("commit")).get("sha")
        _require(_is_sha(tip), "protected base branch tip is unreadable")
        _require(tip == run_base, "protected base tip moved since the run (stale base)")
        self._approved_blob_at(tip, "protected base tip")
        self._approved_blob_at(merge_sha, "PR merge commit")

        # 3b. The merge commit is exactly the run's base (first parent) and head (second parent).
        merge = _obj(_gh_get(self._runner, f"{self._repo}/git/commits/{merge_sha}"))
        parents = [_obj(p).get("sha") for p in _items(merge.get("parents"))]
        _require(merge.get("sha") == merge_sha and parents == [run_base, head],
                 "merge commit parents are not the run base and head")

        # 4. The assertion base commit and tree are the pinned ones; read the assertion set from its tree.
        # This base is independent of the approved workflow, so the workflow file is not required here.
        commit = _obj(_gh_get(self._runner, f"{self._repo}/git/commits/{self._base.base_sha}"))
        _require(commit.get("sha") == self._base.base_sha and _obj(commit.get("tree")).get("sha") == self._tree,
                 "assertion base commit or tree is not the pinned one")
        tree = _obj(_gh_get(self._runner, f"{self._repo}/git/trees/{self._tree}?recursive=1"))
        _require(tree.get("truncated") is False and isinstance(tree.get("tree"), list), "base tree listing incomplete")
        entries = [_obj(e) for e in tree["tree"]]
        blobs = {_text(e, "path"): _text(e, "sha") for e in entries if e.get("type") == "blob"}
        paths = sorted(p for p in blobs if _ASSERTION_PATH.match(p))
        _require(bool(paths), "no trusted assertions at pinned base")
        manifest = hashlib.sha256()
        for path in paths:
            data = self._blob(blobs[path])
            manifest.update(f"{path} {hashlib.sha256(data).hexdigest()}\n".encode("utf-8"))
        _require(manifest.hexdigest() == self._base.assertions_digest, "assertion digest does not match the pin")

        # 5. The exact run's trusted assertion step succeeded, from the jobs status object (not logs).
        jobs = _obj(_gh_get(self._runner, f"{self._repo}/actions/runs/{run_id}/jobs?per_page={PAGE_SIZE}"))
        job_list = jobs.get("jobs")
        _require(isinstance(job_list, list) and _is_int(jobs.get("total_count"))
                 and jobs["total_count"] == len(job_list), "job list is incomplete")
        gate_jobs = [_obj(j) for j in job_list if _obj(j).get("name") == GATE_JOB_NAME]
        _require(len(gate_jobs) == 1, "exactly one workflow-gate job is required")
        job = gate_jobs[0]
        _require(job.get("head_sha") == head and job.get("run_id") == run_id, "job is not bound to this run and head")
        _require(_is_int(job.get("run_attempt")) and job["run_attempt"] == attempt,
                 "job is not bound to this run attempt")
        steps = [_obj(s) for s in _items(job.get("steps")) if _obj(s).get("name") == TRUSTED_ASSERTION_STEP]
        _require(len(steps) == 1 and steps[0].get("status") == "completed" and steps[0].get("conclusion") == "success",
                 "trusted assertion step did not succeed in this run")

        return WorkflowProvenance(repo_id=repo_id, run_id=run_id, head_sha=head, workflow_path=self._path,
                                  blob_sha=self._approved.blob_sha, assertions_digest=self._base.assertions_digest,
                                  base_sha=self._base.base_sha, approved=True, pr_number=self._pr,
                                  run_attempt=attempt, run_base_sha=run_base)
