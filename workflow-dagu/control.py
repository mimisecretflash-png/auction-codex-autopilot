"""Deterministic control logic for WF08, WF09, WF10 and WF14.

Offline by design: no network, no credentials, no scheduler. Every remote or Slack
effect goes through a port object injected by the trusted controller (GitHubPort,
SlackPort). Gate inputs come only from port reads; model-written text is never evidence.

Persistence: SQLite table `writes` keeps one durable intent per idempotency key
(repo | task | state_version | action | head). Each key is sent at most once. A send
that was interrupted or whose outcome is unknown is read back before anything is sent
again. SENDING and UNKNOWN never resend on their own: they proceed only if the readback
shows the merge or the trusted port proves no effect; otherwise they stay held.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

TARGET_BRANCH = "dev"  # the only legal auto-merge target (WORKFLOW section 7.6)
HANDOFF_CHANNEL = "#angel-fund-handoff"
LEGACY_TRIGGER = "PA_HANDOFF_V1"  # old-repo trigger; must never appear in a new handoff
REVIEW_ROLES = ("security", "acceptance")
HANDOFF_STATUSES = ("进行中", "受阻", "待复验", "已闭环")
NEXT_OWNERS = ("@ChatGPT", "@Claude")  # @Owner only with a circuit breaker
RATE_LIMIT_MAX_ATTEMPTS = 5
SECONDARY_LIMIT_MIN_WAIT = 60.0  # seconds; GitHub secondary-limit minimum

# Persisted write states.
PENDING, SENDING, UNKNOWN, RATE_LIMITED = "PENDING", "SENDING", "UNKNOWN", "RATE_LIMITED"
DONE, BLOCKED, FORBIDDEN = "DONE", "BLOCKED", "FORBIDDEN"
POSTED = "POSTED"  # handoff post confirmed by Slack; only readback may follow, never a resend
# Step statuses returned to the caller. HOLD and WAIT never touch the remote.
HOLD, WAIT, RETRY = "HOLD", "WAIT", "RETRY"
HANDOFF_PENDING, RELEASED = "HANDOFF_PENDING", "RELEASED"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
_ALLOWED_FIELDS = frozenset({"attempts", "rl_attempts", "not_before", "detail"})


@dataclass(frozen=True)
class RepoPolicy:
    full_name: str
    repo_id: int
    reviewers: Mapping[str, str]  # fixed independent identity per review role
    trusted_ci_app_id: int  # 0 never matches a real app, so CI fails closed by default
    required_checks: Tuple[str, ...] = ("workflow-gate",)  # job name in .github/workflows/workflow-gate.yml
    min_approvals: int = 1  # assumed floor; the repo records no protection count


@dataclass(frozen=True)
class MergeRequest:
    task_id: str
    state_version: int
    number: int
    head: str


@dataclass(frozen=True)
class PullState:
    repo_full_name: str
    repo_id: int
    number: int
    task_id: str
    base: str
    head: str
    author: str
    state: str  # "open" or "closed"
    merged: bool
    mergeable: Optional[bool]
    merge_commit: Optional[str]
    approvals: Tuple[Tuple[str, str], ...] = ()  # (approver login, approved commit SHA)


@dataclass(frozen=True)
class ReviewRecord:
    role: str
    reviewer: str
    head: str
    verdict: str


@dataclass(frozen=True)
class CheckRun:
    name: str
    head: str
    status: str
    conclusion: Optional[str]
    app_id: int


@dataclass(frozen=True)
class Protection:
    branch: str
    required_checks: Tuple[str, ...]
    required_approvals: int
    enforce_admins: bool
    allow_force_push: bool


@dataclass(frozen=True)
class HttpResult:
    status: int
    headers: Mapping[str, str]
    server_time: float  # epoch seconds from the response Date header
    message: str = ""  # optional response body message, used only to recognise secondary limits


@dataclass(frozen=True)
class SlackPost:
    ok: bool
    error: str = ""


@dataclass(frozen=True)
class Step:
    status: str
    detail: str = ""
    not_before: Optional[float] = None


class GitHubPort:
    """Implemented by the trusted controller. Raise on a lost or unparseable response.

    merge() must send the expected head so the platform rejects a moved head itself.
    """

    def read_pull(self, number: int) -> PullState:
        raise NotImplementedError

    def read_reviews(self, task_id: str, head: str) -> List[ReviewRecord]:
        raise NotImplementedError

    def read_checks(self, head: str) -> List[CheckRun]:
        raise NotImplementedError

    def read_protection(self, branch: str) -> Protection:
        raise NotImplementedError

    def is_ancestor(self, sha: str, branch: str) -> bool:
        raise NotImplementedError

    def merge(self, number: int, head: str) -> HttpResult:
        raise NotImplementedError

    def no_effect_proven(self, number: int, head: str) -> bool:
        """True only if the controller can prove the merge request for this head never reached the remote.
        The default is False, so an unreadable or unmerged state is never treated as "not sent"."""
        return False


class SlackPort:
    """Implemented by the trusted controller."""

    def post(self, channel: str, text: str) -> SlackPost:
        raise NotImplementedError

    def read(self, channel: str, limit: int) -> List[str]:
        raise NotImplementedError


class IntentStore:
    """SQLite-backed durable intents. The status column is the compare-and-set guard."""

    def __init__(self, path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), timeout=15)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS writes(idem_key TEXT PRIMARY KEY, repo TEXT NOT NULL,"
                " task TEXT NOT NULL, state_version INTEGER NOT NULL, action TEXT NOT NULL,"
                " head TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,"
                " rl_attempts INTEGER NOT NULL DEFAULT 0, not_before REAL,"
                " detail TEXT NOT NULL DEFAULT '')")

    def close(self) -> None:
        self.db.close()

    def ensure(self, key: str, repo: str, task: str, state_version: int, action: str, head: str) -> dict:
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO writes(idem_key,repo,task,state_version,action,head,status)"
                " VALUES(?,?,?,?,?,?,?)", (key, repo, task, state_version, action, head, PENDING))
        return self.get(key)

    def get(self, key: str) -> Optional[dict]:
        row = self.db.execute(
            "SELECT status,attempts,rl_attempts,not_before,detail FROM writes WHERE idem_key=?", (key,)).fetchone()
        if row is None:
            return None
        return dict(zip(("status", "attempts", "rl_attempts", "not_before", "detail"), row))

    def update(self, key: str, status: str, expected: Optional[str] = None, **fields) -> bool:
        """Set status (and fields). With `expected`, succeeds only if the current status matches."""
        if not set(fields) <= _ALLOWED_FIELDS:
            raise ValueError("unknown intent field")
        sets = "".join(f", {name}=?" for name in fields)
        if expected is None:
            where, where_args = "idem_key=?", [key]
        else:
            where, where_args = "idem_key=? AND status=?", [key, expected]
        with self.db:
            cur = self.db.execute(f"UPDATE writes SET status=?{sets} WHERE {where}",
                                  [status, *fields.values(), *where_args])
        return cur.rowcount == 1


def op_key(policy: RepoPolicy, task_id: str, state_version: int, action: str, head: str) -> str:
    return "|".join((str(policy.repo_id), policy.full_name, task_id, str(state_version), action, head))


def evaluate_merge(policy: RepoPolicy, req: MergeRequest, pull: PullState,
                   reviews: Sequence[ReviewRecord], checks: Sequence[CheckRun],
                   protection: Protection) -> List[str]:
    """Pure gate. Returns denial reasons; an empty list means the merge may be authorized."""
    why: List[str] = []
    if pull.repo_full_name != policy.full_name or pull.repo_id != policy.repo_id:
        why.append("wrong repository")
    if pull.task_id != req.task_id:
        why.append("PR not bound to this task")
    if not HEX40.match(req.head):
        why.append("head is not a full 40-hex SHA")
    if pull.base != TARGET_BRANCH or protection.branch != TARGET_BRANCH:
        why.append("illegal target branch")
    if pull.state != "open" or pull.merged:
        why.append("PR not open")
    if pull.head != req.head:
        why.append(f"remote head {pull.head} differs from authorized head {req.head}")
    if pull.mergeable is not True:
        why.append("PR not mergeable")

    for role in REVIEW_ROLES:
        fixed = policy.reviewers.get(role, "")
        if not fixed or fixed == pull.author:
            why.append(f"{role} reviewer identity missing or not independent of author")
        same_head = [r for r in reviews if r.role == role and r.head == req.head]
        if len(same_head) != 1:
            why.append(f"need exactly one {role} review on head")
            continue
        review = same_head[0]
        if review.reviewer != fixed:
            why.append(f"{role} review not from its fixed identity")
        if review.verdict != "PASS":
            why.append(f"{role} verdict {review.verdict}")
    if len({policy.reviewers.get(role) for role in REVIEW_ROLES}) != len(REVIEW_ROLES):
        why.append("security and acceptance reviewers must be distinct")

    approvers = {login for login, sha in pull.approvals if sha == req.head and login != pull.author}
    if len(approvers) < max(policy.min_approvals, protection.required_approvals, 1):
        why.append("insufficient independent approvals on head")
    if protection.required_approvals < policy.min_approvals:
        why.append("branch protection weaker than policy")
    if not protection.enforce_admins:
        why.append("branch protection does not enforce admins")
    if protection.allow_force_push:
        why.append("branch protection allows force push")
    missing = set(policy.required_checks) - set(protection.required_checks)
    if missing:
        why.append("branch protection lacks required checks: " + ",".join(sorted(missing)))

    for name in policy.required_checks:
        runs = [c for c in checks if c.name == name]
        if not runs:
            why.append(f"missing CI check {name}")
        for run in runs:
            if run.head != req.head:
                why.append(f"CI {name} is for another head")
            elif run.app_id != policy.trusted_ci_app_id:
                why.append(f"CI {name} from untrusted source")
            elif run.status != "completed":
                why.append(f"CI {name} not completed")
            elif run.conclusion != "success":
                why.append(f"CI {name} concluded {run.conclusion}")
    return why


def _is_secondary_limit_403(status: int, message: str) -> bool:
    """Only an explicit GitHub secondary-limit message counts; a bare 403 is permission denial."""
    return status == 403 and "secondary rate limit" in message.lower()


def _rate_limited(status: int, headers: Mapping[str, str], message: str = "") -> bool:
    return (status == 429
            or (status == 403 and ("retry-after" in headers or headers.get("x-ratelimit-remaining") == "0"))
            or _is_secondary_limit_403(status, message))


def _rate_limit_not_before(headers: Mapping[str, str], server_time: float, attempts: int,
                           status: int = 0, message: str = "") -> float:
    if "retry-after" in headers:
        return server_time + float(headers["retry-after"])
    # Primary reset applies only when quota is exhausted; a secondary limit with quota left must not use it.
    secondary = _is_secondary_limit_403(status, message) and headers.get("x-ratelimit-remaining") != "0"
    if "x-ratelimit-reset" in headers and not secondary:
        return float(headers["x-ratelimit-reset"])
    # Secondary limit with no explicit time: wait at least a minute, then back off exponentially.
    return server_time + SECONDARY_LIMIT_MIN_WAIT * 2 ** (attempts - 1)


def _lower(headers: Mapping[str, str]) -> Dict[str, str]:
    return {k.lower(): v for k, v in headers.items()}


class _Conflict(Exception):
    """Readback shows a state that contradicts the intent. Never resolved automatically."""


def _block(store: IntentStore, key: str, detail: str) -> Step:
    store.update(key, BLOCKED, detail=detail)
    return Step(BLOCKED, detail)


def _gate(policy: RepoPolicy, port: GitHubPort, req: MergeRequest) -> Optional[Step]:
    try:
        pull = port.read_pull(req.number)
        reviews = list(port.read_reviews(req.task_id, req.head))
        checks = list(port.read_checks(req.head))
        protection = port.read_protection(TARGET_BRANCH)
    except Exception as exc:  # a failed read authorizes nothing and writes nothing
        return Step(HOLD, f"gate read failed: {exc}")
    reasons = evaluate_merge(policy, req, pull, reviews, checks, protection)
    return Step(HOLD, "; ".join(reasons)) if reasons else None


def _merge_applied(port: GitHubPort, req: MergeRequest) -> bool:
    pull = port.read_pull(req.number)
    if not pull.merged:
        return False
    if pull.head != req.head:
        raise _Conflict(f"PR merged at head {pull.head}, not {req.head}")
    return True


def _finish_merge(store: IntentStore, port: GitHubPort, req: MergeRequest, key: str) -> Step:
    try:
        pull = port.read_pull(req.number)
        commit = pull.merge_commit or ""
        ok = (pull.merged and pull.base == TARGET_BRANCH and pull.head == req.head
              and bool(HEX40.match(commit)) and port.is_ancestor(commit, TARGET_BRANCH))
    except Exception as exc:  # merge happened or may have happened; keep the write state and retry readback
        return Step(HOLD, f"post-merge readback unavailable: {exc}")
    if not ok:
        return _block(store, key, "post-merge check failed: actual dev state does not match")
    detail = json.dumps({"head": req.head, "merge_commit": commit, "target": TARGET_BRANCH}, sort_keys=True)
    store.update(key, DONE, detail=detail)
    return Step(DONE, detail)


def _resolve_unknown_merge(store: IntentStore, port: GitHubPort, req: MergeRequest, key: str,
                           expected: str) -> Step:
    """For SENDING/UNKNOWN: only a confirmed merge or a trusted no-effect proof may lead to a retry.
    An unmerged readback alone is not proof, because a lost request may still land later."""
    try:
        applied = _merge_applied(port, req)
    except _Conflict as exc:
        return _block(store, key, str(exc))
    except Exception as exc:  # cannot confirm; keep the current state, do not resend
        return Step(HOLD, f"readback unavailable, outcome unknown: {exc}")
    if applied:
        return _finish_merge(store, port, req, key)
    try:
        proven = port.no_effect_proven(req.number, req.head)
    except Exception as exc:
        return Step(HOLD, f"no-effect proof unavailable, outcome unknown: {exc}")
    if not proven:
        return Step(HOLD, "outcome unknown: not merged on readback and no trusted no-effect proof; not resent")
    if not store.update(key, PENDING, expected=expected, detail="trusted proof: no effect; retry allowed"):
        return Step(HOLD, "concurrent update; re-run to re-read")
    return Step(RETRY, "trusted proof of no effect; re-run to retry through the gate")


def run_merge(store: IntentStore, port: GitHubPort, policy: RepoPolicy, req: MergeRequest,
              now: Callable[[], float] = time.time) -> Step:
    if not HEX40.match(req.head):
        raise ValueError("head must be a full 40-hex SHA")
    key = op_key(policy, req.task_id, req.state_version, "merge", req.head)
    row = store.ensure(key, policy.full_name, req.task_id, req.state_version, "merge", req.head)
    status = row["status"]
    if status == DONE:
        return Step(DONE, row["detail"])
    if status in (BLOCKED, FORBIDDEN):
        return Step(status, row["detail"])
    if status == RATE_LIMITED and now() < row["not_before"]:
        return Step(WAIT, row["detail"], row["not_before"])
    if status in (SENDING, UNKNOWN):
        # Another worker may be mid-send, or a lost response may still land. Never resend from here.
        return _resolve_unknown_merge(store, port, req, key, status)
    if status == RATE_LIMITED:
        # A previous attempt may have landed. Read back before any new write.
        try:
            applied = _merge_applied(port, req)
        except _Conflict as exc:
            return _block(store, key, str(exc))
        except Exception as exc:
            return Step(HOLD, f"readback unavailable: {exc}")
        if applied:
            return _finish_merge(store, port, req, key)

    held = _gate(policy, port, req)
    if held is not None:
        return held
    if not store.update(key, SENDING, expected=status, attempts=row["attempts"] + 1):
        return Step(HOLD, "concurrent update; re-run to re-read")
    try:
        result = port.merge(req.number, req.head)
    except Exception as exc:  # response lost; the write may or may not have landed
        store.update(key, UNKNOWN, detail=f"response lost: {exc}")
        return _resolve_unknown_merge(store, port, req, key, UNKNOWN)

    headers = _lower(result.headers)
    if 200 <= result.status < 300:
        return _finish_merge(store, port, req, key)
    if _rate_limited(result.status, headers, result.message):
        attempts = row["rl_attempts"] + 1
        if attempts > RATE_LIMIT_MAX_ATTEMPTS:
            return _block(store, key, "rate-limit attempts exhausted")
        wait_until = _rate_limit_not_before(headers, result.server_time, attempts,
                                            result.status, result.message)
        store.update(key, RATE_LIMITED, rl_attempts=attempts, not_before=wait_until,
                     detail=f"HTTP {result.status} rate limited; server-time wait")
        return Step(WAIT, f"HTTP {result.status} rate limited", wait_until)
    if result.status == 403:
        store.update(key, FORBIDDEN, detail="HTTP 403 permission denied; stopped")
        return Step(FORBIDDEN, "HTTP 403 permission denied; stopped")
    if result.status >= 500:
        store.update(key, UNKNOWN, detail=f"HTTP {result.status}")
        return _resolve_unknown_merge(store, port, req, key, UNKNOWN)
    return _block(store, key, f"HTTP {result.status} rejected; not retried automatically")


def build_handoff(policy: RepoPolicy, *, status: str, pr_number: int, head: str,
                  evidence: Sequence[str], next_task: str, next_action: str, next_owner: str,
                  circuit_breaker: bool = False) -> str:
    """Exactly four lines in the WORKFLOW section 11 format."""
    if status not in HANDOFF_STATUSES:
        raise ValueError("invalid handoff status")
    if not HEX40.match(head):
        raise ValueError("handoff needs the full 40-hex HEAD")
    if next_owner not in NEXT_OWNERS and not (next_owner == "@Owner" and circuit_breaker):
        raise ValueError("next owner must be a single baton role")
    values = [policy.full_name, next_task, next_action, next_owner, *evidence]
    if any("\n" in v or "\r" in v for v in values) or not next_action or not next_task:
        raise ValueError("handoff values must be single-line and non-empty")
    lines = [
        f"当前状态：{status}｜{policy.full_name}｜PR #{pr_number}｜HEAD {head}",
        f"已验证证据：{'；'.join(evidence) or '无，仅文档'}",
        f"下一步动作：{next_task}｜{next_action}",
        f"实际责任人：{next_owner}",
    ]
    text = "\n".join(lines)
    if LEGACY_TRIGGER in text:
        raise ValueError("legacy trigger must not appear in a new handoff")
    return text


def _same_text(message: str, text: str) -> bool:
    return message.replace("\r\n", "\n").strip() == text.strip()


def _extends_text(message: str, text: str) -> bool:
    """Visible message starts with the exact intended text and has extra text appended."""
    norm = message.replace("\r\n", "\n").strip()
    return norm != text.strip() and norm.startswith(text.strip())


def _settle_handoff(store: IntentStore, slack: SlackPort, key: str, text: str, next_task: str,
                    *, lag_ok: bool, reject_extended: bool = False) -> Step:
    try:
        messages = slack.read(HANDOFF_CHANNEL, 100)
    except Exception as exc:  # cannot read back; keep the write state, do not resend
        return Step(HANDOFF_PENDING, f"readback unavailable: {exc}")
    if any(_same_text(m, text) for m in messages):
        detail = json.dumps({"released_next": next_task}, sort_keys=True)
        store.update(key, DONE, detail=detail)
        return Step(RELEASED, detail)
    if lag_ok and reject_extended and any(_extends_text(m, text) for m in messages):
        return _block(store, key, "posted handoff has extra text appended; not released")
    if lag_ok:  # posted successfully but not indexed yet; the next run reads back again
        store.update(key, POSTED, detail="posted; not yet visible on readback")
        return Step(HANDOFF_PENDING, "posted; not yet visible on readback")
    return _block(store, key, "send outcome unknown and handoff not found on readback")


def run_handoff(store: IntentStore, slack: SlackPort, policy: RepoPolicy, req: MergeRequest, *,
                next_task: str, next_action: str, next_owner: str,
                circuit_breaker: bool = False) -> Step:
    """Post the handoff only after the merge is confirmed. Release the next card only on readback match."""
    merge = store.get(op_key(policy, req.task_id, req.state_version, "merge", req.head))
    if merge is None or merge["status"] != DONE:
        return Step(HOLD, "merge not confirmed by readback; handoff not sent")
    key = op_key(policy, req.task_id, req.state_version, "handoff", req.head)
    text = build_handoff(
        policy, status="已闭环", pr_number=req.number, head=req.head,
        evidence=[f"合并读回 {merge['detail']}", "门禁：同版 security/acceptance PASS、可信 CI success，合并前读回"],
        next_task=next_task, next_action=next_action, next_owner=next_owner,
        circuit_breaker=circuit_breaker)
    row = store.ensure(key, policy.full_name, req.task_id, req.state_version, "handoff", req.head)
    status = row["status"]
    if status == DONE:
        return Step(RELEASED, row["detail"])
    if status == BLOCKED:
        return Step(BLOCKED, row["detail"])
    if status == POSTED:  # already posted; readback only, never a resend
        return _settle_handoff(store, slack, key, text, next_task, lag_ok=True, reject_extended=True)
    if status in (SENDING, UNKNOWN):
        return _settle_handoff(store, slack, key, text, next_task, lag_ok=False)
    if not store.update(key, SENDING, expected=status, attempts=row["attempts"] + 1):
        return Step(HOLD, "concurrent update; re-run to re-read")
    try:
        post = slack.post(HANDOFF_CHANNEL, text)
    except Exception as exc:  # outcome unknown: read history before anything else
        store.update(key, UNKNOWN, detail=f"post outcome unknown: {exc}")
        return _settle_handoff(store, slack, key, text, next_task, lag_ok=False)
    if not post.ok:  # definitively not posted; a later run may retry
        store.update(key, PENDING, detail=f"slack rejected: {post.error}")
        return Step(HANDOFF_PENDING, f"slack rejected: {post.error}")
    store.update(key, POSTED, detail="posted; awaiting readback")
    return _settle_handoff(store, slack, key, text, next_task, lag_ok=True)
