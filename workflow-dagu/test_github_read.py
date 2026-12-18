"""Offline tests for github_read.py. gh is replaced by a fake runner; no process or network is used."""
import base64
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("control", Path(__file__).with_name("control.py"))
control = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = control  # registered before exec: dataclasses resolves modules via sys.modules
spec.loader.exec_module(control)

spec = importlib.util.spec_from_file_location("github_read", Path(__file__).with_name("github_read.py"))
github_read = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = github_read
spec.loader.exec_module(github_read)

HEAD_A, HEAD_B, MERGE_SHA = "a" * 40, "b" * 40, "c" * 40
WF_PATH = ".github/workflows/workflow-gate.yml"
REPO = "repos/owner/repo"
POLICY = control.RepoPolicy(full_name="owner/repo", repo_id=42,
                            reviewers={"security": "sec-bot", "acceptance": "acc-bot"}, trusted_ci_app_id=7001)
BLOB_OK, BLOB_PR = "d" * 40, "f" * 40  # approved workflow blob; a PR-modified blob at the same path
DIGEST_OK, DIGEST_PR = "e" * 64, "9" * 64  # controller-pinned assertions; PR-supplied assertions
BASE_OK, BASE_PR = "1" * 40, "2" * 40  # pinned trusted base revision; a PR-controlled revision
TIP_SHA = "6" * 40  # protected base branch tip; the PR base the run was built against by default
APPROVED = github_read.ApprovedWorkflow(blob_sha=BLOB_OK)
ASSERTION_BASE = github_read.AssertionBase(base_sha=BASE_OK, assertions_digest=DIGEST_OK)
REQ = control.MergeRequest(task_id="T-1", state_version=3, number=7, head=HEAD_A)
REVIEW_RECORDS = [control.ReviewRecord("security", "sec-bot", HEAD_A, "PASS"),
                  control.ReviewRecord("acceptance", "acc-bot", HEAD_A, "PASS")]

CLASSIC_OK = {"required_status_checks": {"strict": True, "contexts": ["workflow-gate"], "checks": []},
              "required_pull_request_reviews": {"required_approving_review_count": 1},
              "enforce_admins": {"enabled": True}, "allow_force_pushes": {"enabled": False}}
RULES_OK = [{"type": "non_fast_forward"}]


def pull_json(head_sha=HEAD_A, head_ref="task/T-1", head_repo=42, merge_commit=None, base_sha=TIP_SHA):
    return {"number": 7, "state": "open", "merged": False, "mergeable": True, "merge_commit_sha": merge_commit,
            "user": {"login": "impl-03"}, "base": {"ref": "dev", "sha": base_sha},
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"id": head_repo}}}


def reviews_json(*entries):
    return [{"user": {"login": login}, "state": state, "commit_id": sha} for login, state, sha in entries]


def check_runs_json(head=HEAD_A, app_id=7001, status="completed", conclusion="success", suite=555):
    run = {"name": "workflow-gate", "head_sha": head, "status": status, "conclusion": conclusion,
           "app": {"id": app_id}, "check_suite": {"id": suite}}
    return {"total_count": 1, "check_runs": [run]}


def workflow_runs_json(path=WF_PATH, event="pull_request", head=HEAD_A, suite=555, repo=42, run_id=9, attempt=1):
    run = {"id": run_id, "check_suite_id": suite, "head_sha": head, "path": path, "event": event,
           "repository": {"id": repo}, "head_repository": {"id": repo}, "run_attempt": attempt}
    return {"total_count": 1, "workflow_runs": [run]}


def provenance(**overrides):
    fields = dict(repo_id=42, run_id=9, head_sha=HEAD_A, workflow_path=WF_PATH, blob_sha=BLOB_OK,
                  assertions_digest=DIGEST_OK, base_sha=BASE_OK, approved=True,
                  pr_number=7, run_attempt=1, run_base_sha=TIP_SHA)
    fields.update(overrides)
    return github_read.WorkflowProvenance(**fields)


def ok(payload):
    return (0, json.dumps(payload), "")


def fail(status, text="request failed"):
    return (1, "", f"gh: {text} (HTTP {status})")


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def assertion_digest(files) -> str:
    manifest = hashlib.sha256()
    for path in sorted(files):
        manifest.update(f"{path} {hashlib.sha256(files[path]).hexdigest()}\n".encode("utf-8"))
    return manifest.hexdigest()


# Fixture for the provenance reader: its own workflow bytes, assertion files and trees. Digests are computed here,
# so these tests are self-consistent; the real bootstrap pins are checked as literal constants below.
# The approved workflow identity and the assertion base identity are separate pins. The assertion base is OLDER
# and holds the previous workflow (OLD_WF_BLOB); the protected base tip and the merge commit hold the approved one.
TRUSTED_STEP = "Run trusted-base assertions against PR code"
TREE_OK = "3" * 40
WF_BYTES = b"name: workflow-gate\n"  # approved workflow bytes
WF_BLOB = git_blob_sha(WF_BYTES)
OLD_WF_BYTES = b"name: workflow-gate (older bootstrap)\n"
OLD_WF_BLOB = git_blob_sha(OLD_WF_BYTES)
MERGE_OK = "5" * 40  # the PR merge commit
TEST_FILES = {"workflow-dagu/test_bridge.py": b"assert True\n", "workflow-dagu/test_dagu.py": b"assert 1\n"}
APPROVED_PROV = github_read.ApprovedWorkflow(blob_sha=WF_BLOB)
ASSERT_PROV = github_read.AssertionBase(base_sha=BASE_OK, assertions_digest=assertion_digest(TEST_FILES))


def run_pr(number=7, head=HEAD_A, base=TIP_SHA, repo=42):
    """One entry of a workflow run's pull_requests metadata."""
    return {"number": number, "head": {"sha": head, "repo": {"id": repo}}, "base": {"sha": base, "repo": {"id": repo}}}


def run_json(**overrides):
    run = {"id": 9, "event": "pull_request", "path": WF_PATH, "head_sha": HEAD_A, "run_attempt": 1,
           "repository": {"id": 42}, "head_repository": {"id": 42}, "pull_requests": [run_pr()]}
    run.update(overrides)
    return run


def tree_entries(wf=WF_BYTES, files=TEST_FILES):
    entries = [{"path": WF_PATH, "type": "blob", "sha": git_blob_sha(wf), "mode": "100644"}]
    entries += [{"path": p, "type": "blob", "sha": git_blob_sha(d), "mode": "100644"} for p, d in files.items()]
    entries.append({"path": "README.md", "type": "blob", "sha": "7" * 40, "mode": "100644"})
    return entries


def blob_json(data: bytes):
    b64 = base64.b64encode(data).decode("ascii")
    wrapped = "".join(b64[i:i + 60] + "\n" for i in range(0, len(b64), 60))  # GitHub wraps at 60 columns
    return {"sha": git_blob_sha(data), "size": len(data), "encoding": "base64", "content": wrapped}


def gate_job(step=TRUSTED_STEP, status="completed", conclusion="success", head=HEAD_A, name="workflow-gate", attempt=1):
    return {"id": 1, "run_id": 9, "run_attempt": attempt, "name": name, "head_sha": head, "conclusion": conclusion,
            "steps": [{"name": step, "status": status, "conclusion": conclusion}]}


def reader_routes():
    routes = {
        f"{REPO}/actions/runs/9": ok(run_json()),
        f"{REPO}/pulls/7": ok(pull_json(merge_commit=MERGE_OK)),
        f"{REPO}/contents/{WF_PATH}?ref={HEAD_A}": ok({"type": "file", "sha": WF_BLOB}),
        f"{REPO}/branches/dev": ok({"name": "dev", "commit": {"sha": TIP_SHA}}),
        f"{REPO}/contents/{WF_PATH}?ref={TIP_SHA}": ok({"type": "file", "sha": WF_BLOB}),
        f"{REPO}/contents/{WF_PATH}?ref={MERGE_OK}": ok({"type": "file", "sha": WF_BLOB}),
        f"{REPO}/git/commits/{BASE_OK}": ok({"sha": BASE_OK, "tree": {"sha": TREE_OK}}),
        f"{REPO}/git/commits/{MERGE_OK}": ok({"sha": MERGE_OK, "parents": [{"sha": TIP_SHA}, {"sha": HEAD_A}]}),
        # The older assertion base still holds the previous workflow: that must be accepted.
        f"{REPO}/git/trees/{TREE_OK}?recursive=1": ok({"sha": TREE_OK, "truncated": False,
                                                       "tree": tree_entries(wf=OLD_WF_BYTES)}),
        f"{REPO}/actions/runs/9/jobs": ok({"total_count": 1, "jobs": [gate_job()]}),
    }
    for data in TEST_FILES.values():
        routes[f"{REPO}/git/blobs/{git_blob_sha(data)}"] = ok(blob_json(data))
    return routes


def read_provenance(routes, approved=APPROVED_PROV, base=ASSERT_PROV, base_tree=TREE_OK, run_id=9, head=HEAD_A):
    reader = github_read.WorkflowProvenanceReader(
        POLICY, pr_number=7, workflow_path=WF_PATH, approved=approved, assertion_base=base,
        base_tree_sha=base_tree, runner=FakeGh(routes))
    return reader.read(run_id, head)


class UnexpectedCall(BaseException):
    """BaseException so control._gate's `except Exception` cannot hide a test mistake."""


class FakeGh:
    """Answers `gh api --method GET <path>` from a route table and records every argv."""

    def __init__(self, routes):
        self.routes = dict(routes)
        self.calls = []

    def __call__(self, argv):
        self.calls.append(list(argv))
        if len(argv) != 5 or argv[:4] != ["gh", "api", "--method", "GET"]:
            raise UnexpectedCall(f"non-GET or unexpected argv: {argv}")
        # A route may be keyed with its query (e.g. `contents/...?ref=<sha>`); otherwise match the bare path.
        key = argv[4] if argv[4] in self.routes else argv[4].split("?", 1)[0]
        if key not in self.routes:
            raise UnexpectedCall(f"unexpected endpoint: {key}")
        reply = self.routes[key]
        if isinstance(reply, BaseException):
            raise reply
        return reply


def good_routes():
    return {
        REPO: ok({"id": 42, "full_name": "owner/repo"}),
        f"{REPO}/pulls/7": ok(pull_json()),
        f"{REPO}/pulls/7/reviews": ok(reviews_json(("sec-bot", "APPROVED", HEAD_A))),
        f"{REPO}/commits/{HEAD_A}/check-runs": ok(check_runs_json()),
        f"{REPO}/actions/runs": ok(workflow_runs_json()),
        f"{REPO}/branches/dev/protection": ok(CLASSIC_OK),
        f"{REPO}/rules/branches/dev": ok(RULES_OK),
        f"{REPO}/rulesets": ok([]),
        f"{REPO}/compare/{MERGE_SHA}...dev": ok({"status": "ahead"}),
    }


class Reader:
    """Stands in for the trusted controller's review evidence reader."""

    def __init__(self, records=None, error=None):
        self.records = REVIEW_RECORDS if records is None else records
        self.error = error

    def read(self, task_id, head):
        if self.error is not None:
            raise self.error
        return list(self.records)


class ProvenanceReader:
    """Stands in for the trusted controller's workflow provenance reader."""

    def __init__(self, record=None, error=None):
        self.record = provenance() if record is None else record
        self.error = error
        self.calls = []

    def read(self, run_id, head):
        self.calls.append((run_id, head))
        if self.error is not None:
            raise self.error
        return self.record


def make_adapter(gh, reader=None, prov=None, approved=APPROVED, base=ASSERTION_BASE):
    return github_read.GitHubReadAdapter(
        POLICY, pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH,
        review_reader=reader if reader is not None else Reader(), runner=gh,
        provenance_reader=prov if prov is not None else ProvenanceReader(),
        approved_workflow=approved, assertion_base=base)


class GitHubReadTests(unittest.TestCase):
    def gate_reasons(self, adapter, head=HEAD_A):
        return control.evaluate_merge(POLICY, REQ, adapter.read_pull(7), adapter.read_reviews("T-1", head),
                                      adapter.read_checks(head), adapter.read_protection("dev"))

    def test_clean_reads_pass_the_gate_and_bind_to_api_data(self):
        adapter = make_adapter(FakeGh(good_routes()))
        pull = adapter.read_pull(7)
        self.assertEqual((pull.repo_full_name, pull.repo_id, pull.number, pull.task_id, pull.base, pull.head),
                         ("owner/repo", 42, 7, "T-1", "dev", HEAD_A))
        self.assertEqual(pull.approvals, (("sec-bot", HEAD_A),))
        self.assertEqual(self.gate_reasons(adapter), [])

    def test_constructor_requires_trusted_reader(self):
        kwargs = dict(pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH)
        with self.assertRaises(TypeError):
            github_read.GitHubReadAdapter(POLICY, review_reader=None, **kwargs)
        with self.assertRaises(TypeError):
            github_read.GitHubReadAdapter(POLICY, review_reader=object(), **kwargs)

    def test_constructor_rejects_bad_repo_name(self):
        bad = replace(POLICY, full_name="owner")
        with self.assertRaises(ValueError):
            github_read.GitHubReadAdapter(bad, pr_number=7, task_id="T-1", task_branch="task/T-1",
                                          workflow_path=WF_PATH, review_reader=Reader())

    def test_repo_id_mismatch_fails_closed(self):
        routes = good_routes()
        routes[REPO] = ok({"id": 99, "full_name": "owner/repo"})
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_pull(7)

    def test_repo_name_mismatch_fails_closed(self):
        routes = good_routes()
        routes[REPO] = ok({"id": 42, "full_name": "owner/other"})
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_pull(7)

    def test_other_pr_number_is_refused(self):
        with self.assertRaises(ValueError):
            make_adapter(FakeGh(good_routes())).read_pull(8)

    def test_pr_on_other_branch_is_not_bound_to_task(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7"] = ok(pull_json(head_ref="feature/x"))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("PR not bound to this task", reasons)

    def test_stale_head_is_denied_by_gate_and_refused_for_reviews(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7"] = ok(pull_json(head_sha=HEAD_B))
        adapter = make_adapter(FakeGh(routes))
        reasons = control.evaluate_merge(POLICY, REQ, adapter.read_pull(7), REVIEW_RECORDS, [], adapter.read_protection("dev"))
        self.assertTrue(any("differs from authorized head" in r for r in reasons))
        with self.assertRaises(github_read.GhReadError):
            adapter.read_reviews("T-1", HEAD_A)

    def test_fork_or_deleted_head_repo_is_refused(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7"] = ok(pull_json(head_repo=99))
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_pull(7)

    def test_forbidden_read_fails_closed_with_status(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7"] = fail(403, "Resource not accessible")
        with self.assertRaises(github_read.GhReadError) as ctx:
            make_adapter(FakeGh(routes)).read_pull(7)
        self.assertEqual(ctx.exception.status, 403)

    def test_rate_limit_read_fails_closed(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7"] = fail(429, "rate limit")
        with self.assertRaises(github_read.GhReadError) as ctx:
            make_adapter(FakeGh(routes)).read_pull(7)
        self.assertEqual(ctx.exception.status, 429)

    def test_unparseable_output_fails_closed(self):
        routes = good_routes()
        routes[REPO] = (0, "<html>not json</html>", "")
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_pull(7)

    def test_nonzero_exit_without_status_fails_closed(self):
        routes = good_routes()
        routes[REPO] = (1, "", "gh: unknown failure")
        with self.assertRaises(github_read.GhReadError) as ctx:
            make_adapter(FakeGh(routes)).read_pull(7)
        self.assertIsNone(ctx.exception.status)

    def test_missing_gh_cli_and_timeout_fail_closed(self):
        def missing(argv):
            raise FileNotFoundError("gh")

        def slow(argv):
            raise subprocess.TimeoutExpired(cmd=argv, timeout=60)

        for runner in (missing, slow):
            adapter = github_read.GitHubReadAdapter(
                POLICY, pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH,
                review_reader=Reader(), runner=runner)
            with self.assertRaises(github_read.GhReadError):
                adapter.read_pull(7)

    def test_review_pagination_incomplete_fails_closed(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7/reviews"] = ok(reviews_json(*[("u%d" % i, "COMMENTED", HEAD_A) for i in range(100)]))
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_pull(7)

    def test_changes_requested_after_approval_is_not_an_approval(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7/reviews"] = ok(reviews_json(
            ("sec-bot", "APPROVED", HEAD_A), ("sec-bot", "CHANGES_REQUESTED", HEAD_A)))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("insufficient independent approvals on head", reasons)

    def test_approval_on_older_commit_does_not_count(self):
        routes = good_routes()
        routes[f"{REPO}/pulls/7/reviews"] = ok(reviews_json(("sec-bot", "APPROVED", HEAD_B)))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("insufficient independent approvals on head", reasons)

    def test_review_reads_only_for_bound_task_and_current_head(self):
        adapter = make_adapter(FakeGh(good_routes()))
        with self.assertRaises(ValueError):
            adapter.read_reviews("T-2", HEAD_A)
        with self.assertRaises(github_read.GhReadError):
            adapter.read_reviews("T-1", HEAD_B)

    def test_review_evidence_comes_only_from_injected_reader(self):
        reader = Reader(records=[{"role": "security", "reviewer": "sec-bot", "head": HEAD_A, "verdict": "PASS"}])
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(good_routes()), reader=reader).read_reviews("T-1", HEAD_A)

    def test_review_record_for_other_head_is_rejected(self):
        reader = Reader(records=[control.ReviewRecord("security", "sec-bot", HEAD_B, "PASS")])
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(good_routes()), reader=reader).read_reviews("T-1", HEAD_A)

    def test_reader_error_propagates(self):
        reader = Reader(error=RuntimeError("evidence store down"))
        with self.assertRaises(RuntimeError):
            make_adapter(FakeGh(good_routes()), reader=reader).read_reviews("T-1", HEAD_A)

    def test_check_from_untrusted_app_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/commits/{HEAD_A}/check-runs"] = ok(check_runs_json(app_id=1))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_trusted_app_but_wrong_workflow_path_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/actions/runs"] = ok(workflow_runs_json(path=".github/workflows/other.yml"))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_trusted_app_but_push_event_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/actions/runs"] = ok(workflow_runs_json(event="push"))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_trusted_app_with_unlinked_suite_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/actions/runs"] = ok(workflow_runs_json(suite=999))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_same_path_pr_modified_workflow_is_denied(self):
        # Path, event, app and suite all match, but the run executed the PR's own workflow blob.
        prov = ProvenanceReader(record=provenance(blob_sha=BLOB_PR))
        reasons = self.gate_reasons(make_adapter(FakeGh(good_routes()), prov=prov))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_pr_supplied_assertions_are_denied(self):
        # The run executed PR-supplied tests instead of the controller-pinned assertion set.
        prov = ProvenanceReader(record=provenance(assertions_digest=DIGEST_PR))
        reasons = self.gate_reasons(make_adapter(FakeGh(good_routes()), prov=prov))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_default_deny_without_provenance_reader(self):
        bare = github_read.GitHubReadAdapter(
            POLICY, pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH,
            review_reader=Reader(), runner=FakeGh(good_routes()),
            approved_workflow=APPROVED, assertion_base=ASSERTION_BASE)
        self.assertIn("CI workflow-gate from untrusted source", self.gate_reasons(bare))

    def test_default_deny_without_approved_workflow_or_assertion_base(self):
        for pins in ({"approved": None}, {"base": None}):
            with self.subTest(pins=pins):
                adapter = make_adapter(FakeGh(good_routes()), **pins)
                self.assertIn("CI workflow-gate from untrusted source", self.gate_reasons(adapter))

    def test_provenance_must_bind_to_this_run_head_repo_path_and_approval(self):
        mismatches = [
            dict(run_id=10), dict(head_sha=HEAD_B), dict(repo_id=99),
            dict(workflow_path=".github/workflows/other.yml"), dict(approved=False),
            dict(approved="yes"), dict(base_sha=BASE_PR), dict(pr_number=8), dict(run_attempt=2),
        ]
        for overrides in mismatches:
            with self.subTest(overrides=overrides):
                prov = ProvenanceReader(record=provenance(**overrides))
                reasons = self.gate_reasons(make_adapter(FakeGh(good_routes()), prov=prov))
                self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_provenance_is_requested_for_the_exact_run_and_head(self):
        prov = ProvenanceReader()
        self.assertEqual(self.gate_reasons(make_adapter(FakeGh(good_routes()), prov=prov)), [])
        self.assertEqual(prov.calls, [(9, HEAD_A)])

    def test_provenance_reader_error_propagates(self):
        prov = ProvenanceReader(error=RuntimeError("provenance store down"))
        with self.assertRaises(RuntimeError):
            make_adapter(FakeGh(good_routes()), prov=prov).read_checks(HEAD_A)

    def test_non_provenance_object_is_untrusted(self):
        prov = ProvenanceReader(record={"run_id": 9, "approved": True})
        reasons = self.gate_reasons(make_adapter(FakeGh(good_routes()), prov=prov))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_trusted_app_but_run_attempt_differs_from_provenance_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/actions/runs"] = ok(workflow_runs_json(attempt=2))  # provenance proves attempt 1
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_ambiguous_suite_with_two_runs_is_untrusted(self):
        routes = good_routes()
        two = workflow_runs_json()
        two["workflow_runs"].append(dict(two["workflow_runs"][0], id=10))
        two["total_count"] = 2
        routes[f"{REPO}/actions/runs"] = ok(two)
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate from untrusted source", reasons)

    def test_approved_workflow_and_assertion_base_validate_their_identities(self):
        with self.assertRaises(ValueError):
            github_read.ApprovedWorkflow(blob_sha="D" * 40)
        with self.assertRaises(ValueError):
            github_read.AssertionBase(base_sha=BASE_OK, assertions_digest="e" * 63)
        with self.assertRaises(ValueError):
            github_read.AssertionBase(base_sha="1" * 39, assertions_digest=DIGEST_OK)
        with self.assertRaises(TypeError):
            github_read.GitHubReadAdapter(
                POLICY, pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH,
                review_reader=Reader(), approved_workflow={"blob_sha": BLOB_OK})
        with self.assertRaises(TypeError):
            github_read.GitHubReadAdapter(
                POLICY, pr_number=7, task_id="T-1", task_branch="task/T-1", workflow_path=WF_PATH,
                review_reader=Reader(), assertion_base=APPROVED)  # a workflow pin is not an assertion base

    def test_check_for_another_head_is_reported_with_its_own_head(self):
        routes = good_routes()
        routes[f"{REPO}/commits/{HEAD_A}/check-runs"] = ok(check_runs_json(head=HEAD_B))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate is for another head", reasons)

    def test_incomplete_check_or_workflow_lists_fail_closed(self):
        routes = good_routes()
        partial = check_runs_json()
        partial["total_count"] = 2
        routes[f"{REPO}/commits/{HEAD_A}/check-runs"] = ok(partial)
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_checks(HEAD_A)

        routes = good_routes()
        partial_runs = workflow_runs_json()
        partial_runs["total_count"] = 3
        routes[f"{REPO}/actions/runs"] = ok(partial_runs)
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_checks(HEAD_A)

    def test_running_check_is_not_completed(self):
        routes = good_routes()
        routes[f"{REPO}/commits/{HEAD_A}/check-runs"] = ok(check_runs_json(status="in_progress", conclusion=None))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("CI workflow-gate not completed", reasons)

    def test_classic_protection_403_is_not_treated_as_unprotected(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = fail(403, "Resource not accessible")
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_protection("dev")

    def test_no_protection_and_no_rules_fails_closed(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = fail(404, "Branch not protected")
        routes[f"{REPO}/rules/branches/dev"] = ok([])
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_protection("dev")

    def test_ruleset_only_branch_does_not_claim_admin_enforcement(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = fail(404, "Branch not protected")
        routes[f"{REPO}/rules/branches/dev"] = ok([
            {"type": "non_fast_forward"},
            {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
            {"type": "required_status_checks",
             "parameters": {"required_status_checks": [{"context": "workflow-gate"}]}}])
        routes[f"{REPO}/rulesets"] = ok([{"id": 5, "target": "branch", "enforcement": "active"}])
        routes[f"{REPO}/rulesets/5"] = ok({"bypass_actors": []})
        protection = make_adapter(FakeGh(routes)).read_protection("dev")
        self.assertEqual(protection.required_checks, ("workflow-gate",))
        self.assertEqual(protection.required_approvals, 1)
        self.assertFalse(protection.enforce_admins)
        self.assertFalse(protection.allow_force_push)
        self.assertIn("branch protection does not enforce admins",
                      self.gate_reasons(make_adapter(FakeGh(routes))))

    def test_ruleset_bypass_actor_disables_admin_enforcement(self):
        routes = good_routes()
        routes[f"{REPO}/rulesets"] = ok([{"id": 5, "target": "branch", "enforcement": "active"}])
        routes[f"{REPO}/rulesets/5"] = ok({"bypass_actors": [{"actor_id": 1}]})
        self.assertFalse(make_adapter(FakeGh(routes)).read_protection("dev").enforce_admins)

    def test_ruleset_without_readable_bypass_fails_closed(self):
        routes = good_routes()
        routes[f"{REPO}/rulesets"] = ok([{"id": 5, "target": "branch", "enforcement": "active"}])
        routes[f"{REPO}/rulesets/5"] = ok({})
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_protection("dev")

    def test_incomplete_classic_protection_fails_closed(self):
        routes = good_routes()
        partial = dict(CLASSIC_OK)
        del partial["enforce_admins"]
        routes[f"{REPO}/branches/dev/protection"] = ok(partial)
        with self.assertRaises(github_read.GhReadError):
            make_adapter(FakeGh(routes)).read_protection("dev")

    def test_force_push_allowed_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = ok(
            dict(CLASSIC_OK, allow_force_pushes={"enabled": True}))
        routes[f"{REPO}/rules/branches/dev"] = ok([])
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("branch protection allows force push", reasons)

    def test_weaker_approval_count_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = ok(
            dict(CLASSIC_OK, required_pull_request_reviews={"required_approving_review_count": 0}))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertIn("branch protection weaker than policy", reasons)

    def test_missing_required_check_in_protection_is_denied(self):
        routes = good_routes()
        routes[f"{REPO}/branches/dev/protection"] = ok(
            dict(CLASSIC_OK, required_status_checks={"strict": True, "contexts": [], "checks": []}))
        reasons = self.gate_reasons(make_adapter(FakeGh(routes)))
        self.assertTrue(any(r.startswith("branch protection lacks required checks") for r in reasons))

    def test_is_ancestor_reads_compare_status(self):
        routes = good_routes()
        self.assertTrue(make_adapter(FakeGh(routes)).is_ancestor(MERGE_SHA, "dev"))
        routes[f"{REPO}/compare/{MERGE_SHA}...dev"] = ok({"status": "diverged"})
        self.assertFalse(make_adapter(FakeGh(routes)).is_ancestor(MERGE_SHA, "dev"))

    def test_merge_is_refused_and_sends_nothing(self):
        gh = FakeGh(good_routes())
        with self.assertRaises(github_read.RemoteWriteRefused):
            make_adapter(gh).merge(7, HEAD_A)
        self.assertEqual(gh.calls, [])

    def test_run_merge_with_real_gate_ends_held_and_never_merges(self):
        gh = FakeGh(good_routes())
        adapter = make_adapter(gh)
        with tempfile.TemporaryDirectory() as tmp:
            store = control.IntentStore(Path(tmp) / "intents.db")
            try:
                step = control.run_merge(store, adapter, POLICY, REQ, now=lambda: 0.0)
                key = control.op_key(POLICY, "T-1", 3, "merge", HEAD_A)
                state = store.get(key)["status"]
            finally:
                store.close()
        self.assertEqual(step.status, control.HOLD)
        self.assertIn("not resent", step.detail)
        self.assertEqual(state, control.UNKNOWN)
        self.assertTrue(gh.calls)  # the gate did read the remote
        self.assertFalse(any("/merge" in call[4] for call in gh.calls))  # no merge endpoint was ever called

    def test_default_runner_is_get_only_and_disables_prompts(self):
        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="{}", stderr="")
        argv = ["gh", "api", "--method", "GET", "repos/owner/repo"]
        with mock.patch.object(github_read.subprocess, "run", return_value=completed) as run:
            rc, out, err = github_read._default_runner(argv)
        self.assertEqual((rc, out, err), (0, "{}", ""))
        self.assertEqual(run.call_args.args[0], argv)
        kwargs = run.call_args.kwargs
        self.assertFalse(kwargs.get("shell", False))
        self.assertEqual(kwargs["env"]["GH_PROMPT_DISABLED"], "1")


class WorkflowProvenanceReaderTests(unittest.TestCase):
    """Provenance reader: GET-only, fail-closed evidence checks. Fixture pins come from reader_routes()."""

    def assertDenied(self, routes, **kwargs):
        with self.assertRaises(github_read.GhReadError):
            read_provenance(routes, **kwargs)

    def test_clean_run_yields_approved_provenance_for_exact_run_head_and_pins(self):
        prov = read_provenance(reader_routes())
        self.assertEqual(prov, github_read.WorkflowProvenance(
            repo_id=42, run_id=9, head_sha=HEAD_A, workflow_path=WF_PATH, blob_sha=WF_BLOB,
            assertions_digest=ASSERT_PROV.assertions_digest, base_sha=BASE_OK, approved=True,
            pr_number=7, run_attempt=1, run_base_sha=TIP_SHA))

    def test_run_must_match_repo_event_path_and_head(self):
        for change in ({"id": 10}, {"repository": {"id": 99}}, {"head_repository": {"id": 99}},
                       {"event": "push"}, {"path": ".github/workflows/other.yml"}, {"head_sha": HEAD_B}):
            with self.subTest(change=change):
                routes = reader_routes()
                routes[f"{REPO}/actions/runs/9"] = ok(run_json(**change))
                self.assertDenied(routes)

    def test_pr_head_must_still_be_this_head_in_target_repo(self):
        for pull in (pull_json(head_sha=HEAD_B), pull_json(head_repo=99)):
            with self.subTest(pull=pull["head"]):
                routes = reader_routes()
                routes[f"{REPO}/pulls/7"] = ok(pull)
                self.assertDenied(routes)

    def test_workflow_blob_at_pr_head_must_be_the_pinned_blob(self):
        routes = reader_routes()
        routes[f"{REPO}/contents/{WF_PATH}?ref={HEAD_A}"] = ok({"type": "file", "sha": git_blob_sha(b"PR edit\n")})
        self.assertDenied(routes)
        routes[f"{REPO}/contents/{WF_PATH}?ref={HEAD_A}"] = fail(404, "Not Found")
        self.assertDenied(routes)

    def test_approved_workflow_must_be_at_the_protected_base_tip(self):
        routes = reader_routes()
        routes[f"{REPO}/contents/{WF_PATH}?ref={TIP_SHA}"] = ok({"type": "file", "sha": git_blob_sha(b"PR edit\n")})
        self.assertDenied(routes)
        routes[f"{REPO}/contents/{WF_PATH}?ref={TIP_SHA}"] = fail(404, "Not Found")
        self.assertDenied(routes)
        routes = reader_routes()
        routes[f"{REPO}/branches/dev"] = fail(404, "Branch not found")
        self.assertDenied(routes)
        routes = reader_routes()
        routes[f"{REPO}/branches/dev"] = ok({"name": "dev", "commit": {}})
        self.assertDenied(routes)

    def test_approved_workflow_must_be_at_the_merge_commit(self):
        routes = reader_routes()
        routes[f"{REPO}/contents/{WF_PATH}?ref={MERGE_OK}"] = ok({"type": "file", "sha": git_blob_sha(b"PR edit\n")})
        self.assertDenied(routes)
        routes[f"{REPO}/contents/{WF_PATH}?ref={MERGE_OK}"] = fail(404, "Not Found")
        self.assertDenied(routes)

    def test_missing_or_malformed_merge_provenance_fails_closed(self):
        for merge in (None, "", "not-a-sha", "5" * 39):
            with self.subTest(merge=merge):
                routes = reader_routes()
                routes[f"{REPO}/pulls/7"] = ok(pull_json(merge_commit=merge))
                self.assertDenied(routes)

    def test_stale_base_is_denied(self):
        stale = "7" * 40
        routes = reader_routes()
        routes[f"{REPO}/actions/runs/9"] = ok(run_json(pull_requests=[run_pr(base=stale)]))
        self.assertDenied(routes)  # the run was built on a base the PR no longer has
        routes = reader_routes()
        routes[f"{REPO}/pulls/7"] = ok(pull_json(merge_commit=MERGE_OK, base_sha=stale))
        self.assertDenied(routes)  # the PR base moved after the run
        routes = reader_routes()
        routes[f"{REPO}/branches/dev"] = ok({"name": "dev", "commit": {"sha": stale}})
        self.assertDenied(routes)  # the protected base tip moved after the run

    def test_run_with_unrelated_pr_entries_binds_to_the_one_bound_entry(self):
        # Real run 49905723659 shape: pull_requests [2, 1] for the same head. PR 2 is unrelated and ignored.
        for prs in ([run_pr(number=2), run_pr()], [run_pr(), run_pr(number=2)]):
            with self.subTest(numbers=[p["number"] for p in prs]):
                routes = reader_routes()
                routes[f"{REPO}/actions/runs/9"] = ok(run_json(pull_requests=prs))
                prov = read_provenance(routes)
                self.assertEqual((prov.pr_number, prov.run_base_sha), (7, TIP_SHA))

    def test_run_bound_to_another_pr_or_repo_is_denied(self):
        cases = {
            "run names another PR": [run_pr(number=8)],
            "run names bound PR twice": [run_pr(), run_pr()],
            "bound PR entry in another repo beside an unrelated PR": [run_pr(number=2), run_pr(repo=99)],
            "run names no PR": [],
            "pull_requests missing": None,
            "run PR head differs": [run_pr(head=HEAD_B)],
            "run PR head repo is another repo": [dict(run_pr(), head={"sha": HEAD_A, "repo": {"id": 99}})],
            "run PR base repo is another repo": [run_pr(repo=99)],
            "run PR base SHA missing": [dict(run_pr(), base={"repo": {"id": 42}})],
        }
        for label, prs in cases.items():
            with self.subTest(label):
                routes = reader_routes()
                routes[f"{REPO}/actions/runs/9"] = ok(run_json(pull_requests=prs))
                self.assertDenied(routes)

    def test_merge_commit_parents_must_be_run_base_then_head(self):
        cases = {
            "parents swapped": [{"sha": HEAD_A}, {"sha": TIP_SHA}],
            "base parent only": [{"sha": TIP_SHA}],
            "extra parent": [{"sha": TIP_SHA}, {"sha": HEAD_A}, {"sha": "7" * 40}],
            "other base parent": [{"sha": "7" * 40}, {"sha": HEAD_A}],
            "parents missing": None,
        }
        for label, parents in cases.items():
            with self.subTest(label):
                routes = reader_routes()
                commit = {"sha": MERGE_OK} if parents is None else {"sha": MERGE_OK, "parents": parents}
                routes[f"{REPO}/git/commits/{MERGE_OK}"] = ok(commit)
                self.assertDenied(routes)
        routes = reader_routes()
        routes[f"{REPO}/git/commits/{MERGE_OK}"] = ok({"sha": "4" * 40, "parents": [{"sha": TIP_SHA}, {"sha": HEAD_A}]})
        self.assertDenied(routes)  # the object returned is not the merge commit that was asked for

    def test_run_attempt_must_be_present_and_bound_to_the_job(self):
        cases = {
            "run attempt missing": (run_json(run_attempt=None), None),
            "run attempt zero": (run_json(run_attempt=0), None),
            "run attempt is a bool": (run_json(run_attempt=True), None),
            "run re-run to attempt 2 after job read as 1": (run_json(run_attempt=2), None),
            "job from another attempt": (None, gate_job(attempt=2)),
            "job attempt missing": (None, dict(gate_job(), run_attempt=None)),
        }
        for label, (run, job) in cases.items():
            with self.subTest(label):
                routes = reader_routes()
                if run is not None:
                    routes[f"{REPO}/actions/runs/9"] = ok(run)
                if job is not None:
                    routes[f"{REPO}/actions/runs/9/jobs"] = ok({"total_count": 1, "jobs": [job]})
                self.assertDenied(routes)

    def test_matching_attempt_on_run_and_job_is_accepted(self):
        routes = reader_routes()
        routes[f"{REPO}/actions/runs/9"] = ok(run_json(run_attempt=2))
        routes[f"{REPO}/actions/runs/9/jobs"] = ok({"total_count": 1, "jobs": [gate_job(attempt=2)]})
        prov = read_provenance(routes)
        self.assertEqual((prov.run_attempt, prov.pr_number, prov.run_base_sha), (2, 7, TIP_SHA))

    def test_valid_separate_bases_accept_an_older_assertion_base(self):
        # Default fixture: assertion base tree holds OLD_WF_BLOB, protected tip and merge commit hold WF_BLOB.
        prov = read_provenance(reader_routes())
        self.assertEqual((prov.blob_sha, prov.base_sha), (WF_BLOB, BASE_OK))
        self.assertNotEqual(git_blob_sha(OLD_WF_BYTES), WF_BLOB)
        # The assertion base need not contain the approved workflow file at all.
        routes = reader_routes()
        no_workflow = [e for e in tree_entries() if e["path"] != WF_PATH]
        routes[f"{REPO}/git/trees/{TREE_OK}?recursive=1"] = ok({"sha": TREE_OK, "truncated": False, "tree": no_workflow})
        self.assertTrue(read_provenance(routes).approved)

    def test_trusted_base_commit_and_tree_must_match_the_pins(self):
        routes = reader_routes()
        routes[f"{REPO}/git/commits/{BASE_OK}"] = ok({"sha": BASE_OK, "tree": {"sha": "4" * 40}})
        self.assertDenied(routes)
        routes = reader_routes()
        routes[f"{REPO}/git/commits/{BASE_OK}"] = ok({"sha": BASE_PR, "tree": {"sha": TREE_OK}})
        self.assertDenied(routes)
        self.assertDenied(reader_routes(), base_tree="4" * 40)  # reader's tree pin differs from the base tree

    def test_truncated_or_unflagged_base_tree_fails_closed(self):
        for tree in ({"sha": TREE_OK, "truncated": True, "tree": tree_entries()},
                     {"sha": TREE_OK, "tree": tree_entries()}):
            with self.subTest(truncated=tree.get("truncated")):
                routes = reader_routes()
                routes[f"{REPO}/git/trees/{TREE_OK}?recursive=1"] = ok(tree)
                self.assertDenied(routes)

    def test_assertion_digest_must_match_the_pin(self):
        self.assertDenied(reader_routes(), base=replace(ASSERT_PROV, assertions_digest="9" * 64))

    def test_assertion_bytes_must_hash_to_their_tree_entry(self):
        routes = reader_routes()
        # Same length as the committed bytes, so only the git blob hash can catch the tampering.
        routes[f"{REPO}/git/blobs/{git_blob_sha(TEST_FILES['workflow-dagu/test_dagu.py'])}"] = ok(
            blob_json(b"assert 2\n"))
        self.assertDenied(routes)

    def test_missing_assertions_at_trusted_base_fail_closed(self):
        routes = reader_routes()
        routes[f"{REPO}/git/trees/{TREE_OK}?recursive=1"] = ok(
            {"sha": TREE_OK, "truncated": False, "tree": tree_entries(files={})})
        self.assertDenied(routes)

    def test_missing_run_or_unreadable_run_fails_closed(self):
        routes = reader_routes()
        routes[f"{REPO}/actions/runs/9"] = fail(403, "Resource not accessible")
        self.assertDenied(routes)
        routes = reader_routes()
        routes[f"{REPO}/actions/runs/9"] = (0, "<html></html>", "")
        self.assertDenied(routes)

    def test_job_evidence_must_exist_and_be_bound_to_this_run_and_head(self):
        cases = {
            "incomplete job list": {"total_count": 2, "jobs": [gate_job()]},
            "no gate job": {"total_count": 1, "jobs": [gate_job(name="other")]},
            "two gate jobs": {"total_count": 2, "jobs": [gate_job(), gate_job()]},
            "job for other head": {"total_count": 1, "jobs": [gate_job(head=HEAD_B)]},
            "trusted step failed": {"total_count": 1, "jobs": [gate_job(conclusion="failure")]},
            "trusted step still running": {"total_count": 1, "jobs": [gate_job(status="in_progress", conclusion=None)]},
            "trusted step missing": {"total_count": 1, "jobs": [gate_job(step="Run PR-supplied supplemental checks")]},
        }
        for label, jobs in cases.items():
            with self.subTest(label):
                routes = reader_routes()
                routes[f"{REPO}/actions/runs/9/jobs"] = ok(jobs)
                self.assertDenied(routes)

    def test_unreadable_job_evidence_fails_closed(self):
        routes = reader_routes()
        routes[f"{REPO}/actions/runs/9/jobs"] = fail(403, "Resource not accessible")
        self.assertDenied(routes)

    def test_non_base64_or_wrong_size_blob_fails_closed(self):
        test_path = "workflow-dagu/test_bridge.py"
        bad_size = dict(blob_json(TEST_FILES[test_path]), size=999)
        bad_encoding = dict(blob_json(TEST_FILES[test_path]), encoding="utf-8")
        bad_b64 = dict(blob_json(TEST_FILES[test_path]), content="!!!not base64!!!")
        for blob in (bad_size, bad_encoding, bad_b64):
            with self.subTest(blob=blob):
                routes = reader_routes()
                routes[f"{REPO}/git/blobs/{git_blob_sha(TEST_FILES[test_path])}"] = ok(blob)
                self.assertDenied(routes)

    def test_constructor_validates_inputs_and_pins(self):
        base = dict(pr_number=7, workflow_path=WF_PATH, runner=FakeGh({}))
        pins = dict(approved=APPROVED_PROV, assertion_base=ASSERT_PROV)
        with self.assertRaises(ValueError):
            github_read.WorkflowProvenanceReader(POLICY, base_tree_sha="D" * 40, **pins, **base)
        with self.assertRaises(ValueError):
            github_read.WorkflowProvenanceReader(POLICY, base_tree_sha=TREE_OK, **pins, **dict(base, pr_number=0))
        with self.assertRaises(TypeError):
            github_read.WorkflowProvenanceReader(POLICY, base_tree_sha=TREE_OK,
                                                 **dict(pins, approved={"blob_sha": WF_BLOB}), **base)
        with self.assertRaises(TypeError):  # the approved workflow pin cannot stand in for the assertion base
            github_read.WorkflowProvenanceReader(POLICY, base_tree_sha=TREE_OK,
                                                 **dict(pins, assertion_base=APPROVED_PROV), **base)

    def test_reader_rejects_malformed_run_or_head_before_any_read(self):
        gh = FakeGh(reader_routes())
        reader = github_read.WorkflowProvenanceReader(POLICY, pr_number=7, workflow_path=WF_PATH,
                                                      approved=APPROVED_PROV, assertion_base=ASSERT_PROV,
                                                      base_tree_sha=TREE_OK, runner=gh)
        with self.assertRaises(ValueError):
            reader.read(9, "A" * 40)
        with self.assertRaises(ValueError):
            reader.read(0, HEAD_A)
        self.assertEqual(gh.calls, [])

    def test_gate_passes_through_the_adapter_only_with_real_provenance(self):
        routes = {**good_routes(), **reader_routes()}
        reader = github_read.WorkflowProvenanceReader(POLICY, pr_number=7, workflow_path=WF_PATH,
                                                      approved=APPROVED_PROV, assertion_base=ASSERT_PROV,
                                                      base_tree_sha=TREE_OK, runner=FakeGh(routes))
        adapter = make_adapter(FakeGh(routes), prov=reader, approved=APPROVED_PROV, base=ASSERT_PROV)
        reasons = control.evaluate_merge(POLICY, REQ, adapter.read_pull(7), adapter.read_reviews("T-1", HEAD_A),
                                         adapter.read_checks(HEAD_A), adapter.read_protection("dev"))
        self.assertEqual(reasons, [])

        # A PR-edited workflow blob at head: the reader raises, so the adapter propagates and the gate holds.
        routes[f"{REPO}/contents/{WF_PATH}?ref={HEAD_A}"] = ok({"type": "file", "sha": git_blob_sha(b"PR edit\n")})
        reader = github_read.WorkflowProvenanceReader(POLICY, pr_number=7, workflow_path=WF_PATH,
                                                      approved=APPROVED_PROV, assertion_base=ASSERT_PROV,
                                                      base_tree_sha=TREE_OK, runner=FakeGh(routes))
        adapter = make_adapter(FakeGh(routes), prov=reader, approved=APPROVED_PROV, base=ASSERT_PROV)
        with self.assertRaises(github_read.GhReadError):
            adapter.read_checks(HEAD_A)


class GateWorkflowFileTests(unittest.TestCase):
    """Static guards on the candidate gate: no secrets, no PR-controlled trigger, read-only token."""

    def test_gate_workflow_is_secret_free_and_keeps_trigger_and_permissions(self):
        text = (Path(__file__).resolve().parents[1] / ".github/workflows/workflow-gate.yml").read_text(encoding="utf-8")
        self.assertNotIn("secrets.", text)
        self.assertNotIn("pull_request_target", text)
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertIn("\n  workflow-gate:\n", text)
        self.assertEqual(text.count("github.token"), 1)  # token is used only by the source fetch step

    def test_bootstrap_pins_are_the_approved_baseline_literals(self):
        self.assertEqual(github_read.BOOTSTRAP_BASE_SHA, "5d9a0577e28274c29d6c241989d72effe5884170")
        self.assertEqual(github_read.BOOTSTRAP_TREE_SHA, "dbc43b9e62ee967cb30059d4379c4b2fe936b018")
        self.assertEqual(github_read.BOOTSTRAP_ASSERTIONS_DIGEST,
                         "55f4d8e031e9ac9267cc43491d89b72f66398dbb629f967f8f068313092e941b")
        text = (Path(__file__).resolve().parents[1] / ".github/workflows/workflow-gate.yml").read_text(encoding="utf-8")
        self.assertIn(f'TRUSTED_BASE_SHA: "{github_read.BOOTSTRAP_BASE_SHA}"', text)
        self.assertIn(f'TRUSTED_ASSERTIONS_DIGEST: "{github_read.BOOTSTRAP_ASSERTIONS_DIGEST}"', text)


if __name__ == "__main__":
    unittest.main()
