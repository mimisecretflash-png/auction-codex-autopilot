"""Offline tests for control.py. Fakes simulate GitHub and Slack; no network is used."""
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("control", Path(__file__).with_name("control.py"))
control = importlib.util.module_from_spec(spec)
# Register before executing: dataclasses resolves the module via sys.modules (required on Python 3.14).
sys.modules[spec.name] = control
spec.loader.exec_module(control)

HEAD_A, HEAD_B, MERGE_SHA = "a" * 40, "b" * 40, "c" * 40
SECONDARY_MSG = "You have exceeded a secondary rate limit. Please wait a few minutes before you try again."
POLICY = control.RepoPolicy(full_name="owner/repo", repo_id=42,
                            reviewers={"security": "sec-bot", "acceptance": "acc-bot"},
                            trusted_ci_app_id=7001)
REQ = control.MergeRequest(task_id="T-1", state_version=3, number=7, head=HEAD_A)
PULL = control.PullState(repo_full_name="owner/repo", repo_id=42, number=7, task_id="T-1",
                         base="dev", head=HEAD_A, author="impl-03", state="open", merged=False,
                         mergeable=True, merge_commit=None, approvals=(("sec-bot", HEAD_A),))
REVIEWS = (control.ReviewRecord("security", "sec-bot", HEAD_A, "PASS"),
           control.ReviewRecord("acceptance", "acc-bot", HEAD_A, "PASS"))
CHECKS = (control.CheckRun("workflow-gate", HEAD_A, "completed", "success", 7001),)
PROTECTION = control.Protection(branch="dev", required_checks=("workflow-gate",),
                                required_approvals=1, enforce_admins=True, allow_force_push=False)


class SimulatedCrash(BaseException):
    """Process death. Not an Exception, so control code cannot swallow it."""


class FakeGitHub(control.GitHubPort):
    def __init__(self):
        self.clock = 1_000_000.0
        self.pull = PULL
        self.reviews = list(REVIEWS)
        self.checks = list(CHECKS)
        self.protection = PROTECTION
        self.ancestor = True
        self.script = []  # queued behaviours for merge() calls
        self.merge_calls = 0
        self.applied = 0  # how many merges actually landed on the fake remote
        self.read_fail = False
        self.unsent_proof = False  # set only when the controller knows a request never left
        self.on_merge = None  # hook run inside merge(), simulating another worker acting mid-send

    def now(self):
        return self.clock

    def no_effect_proven(self, number, head):
        return self.unsent_proof and self.applied == 0

    def _check_reads(self):
        if self.read_fail:
            raise ConnectionError("remote unreadable")

    def read_pull(self, number):
        self._check_reads()
        return self.pull

    def read_reviews(self, task_id, head):
        self._check_reads()
        return list(self.reviews)

    def read_checks(self, head):
        self._check_reads()
        return list(self.checks)

    def read_protection(self, branch):
        self._check_reads()
        return self.protection

    def is_ancestor(self, sha, branch):
        self._check_reads()
        return self.ancestor

    def _apply(self, head=HEAD_A):
        self.applied += 1
        self.pull = replace(self.pull, merged=True, state="closed", merge_commit=MERGE_SHA, head=head)

    def merge(self, number, head):
        if self.on_merge is not None:
            self.on_merge()
        self.merge_calls += 1
        behaviour = self.script.pop(0) if self.script else ("ok",)
        kind = behaviour[0]
        if kind == "ok":
            self._apply()
            return control.HttpResult(200, {}, self.clock)
        if kind == "http":
            message = behaviour[3] if len(behaviour) > 3 else ""
            return control.HttpResult(behaviour[1], behaviour[2], self.clock, message)
        if kind == "http_after":  # applied, then a 502
            self._apply()
            return control.HttpResult(502, {}, self.clock)
        if kind == "lost_before":  # never reached the remote; the controller saw it leave nothing
            self.unsent_proof = True
            raise ConnectionError("reset before send")
        if kind == "lost_pending":  # response lost, not applied yet, no proof: may still land later
            raise ConnectionError("reset, outcome unknown")
        if kind == "lost_after":  # applied, response lost
            self._apply()
            raise ConnectionError("reset after apply")
        if kind == "lost_after_unreadable":  # applied, response lost, remote unreadable
            self._apply()
            self.read_fail = True
            raise ConnectionError("reset after apply")
        if kind == "lost_after_other_head":  # applied at a different head than requested
            self._apply(head=HEAD_B)
            raise ConnectionError("reset after apply")
        if kind == "crash_before":
            self.unsent_proof = True
            raise SimulatedCrash("killed before send")
        if kind == "crash_after":
            self._apply()
            raise SimulatedCrash("killed after apply")
        raise AssertionError(kind)


class FakeSlack(control.SlackPort):
    def __init__(self):
        self.visible = []  # what readback returns
        self.hidden = []  # posted but not yet indexed
        self.script = []  # queued behaviours for post() calls
        self.post_calls = 0
        self.read_fail = False

    def post(self, channel, text):
        assert channel == control.HANDOFF_CHANNEL
        self.post_calls += 1
        action = self.script.pop(0) if self.script else "ok"
        if action == "ok":
            self.visible.append(text)
            return control.SlackPost(True)
        if action == "reject":
            return control.SlackPost(False, "invalid_auth")
        if action == "lost_before":
            raise ConnectionError("reset before send")
        if action == "lost_after":
            self.visible.append(text)
            raise ConnectionError("reset after post")
        if action == "ok_lag":
            self.hidden.append(text)
            return control.SlackPost(True)
        if action == "mangle":  # posted text differs from what was intended
            self.visible.append(text + "\n附加")
            return control.SlackPost(True)
        raise AssertionError(action)

    def read(self, channel, limit):
        if self.read_fail:
            raise ConnectionError("slack unreadable")
        return list(self.visible[-limit:])

    def flush(self):
        self.visible.extend(self.hidden)
        self.hidden.clear()


class GateTests(unittest.TestCase):
    def reasons(self, pull=PULL, reviews=REVIEWS, checks=CHECKS, protection=PROTECTION, req=REQ):
        return control.evaluate_merge(POLICY, req, pull, list(reviews), list(checks), protection)

    def test_fully_verified_head_is_allowed(self):
        self.assertEqual(self.reasons(), [])

    def test_denials(self):
        cases = {
            "other repository": (dict(pull=replace(PULL, repo_id=99)), "wrong repository"),
            "main is not a legal target": (dict(pull=replace(PULL, base="main")), "illegal target branch"),
            "remote head moved": (dict(pull=replace(PULL, head=HEAD_B)), "differs"),
            "reviews only for old head": (dict(reviews=[replace(r, head=HEAD_B) for r in REVIEWS]),
                                          "need exactly one security review"),
            "review not PASS": (dict(reviews=[REVIEWS[0], replace(REVIEWS[1], verdict="CHANGES_REQUESTED")]),
                                "verdict CHANGES_REQUESTED"),
            "reviewer is author": (dict(pull=replace(PULL, author="sec-bot")), "not independent"),
            "review from unfixed identity": (dict(reviews=[replace(REVIEWS[0], reviewer="someone"), REVIEWS[1]]),
                                             "fixed identity"),
            "only self approval": (dict(pull=replace(PULL, approvals=(("impl-03", HEAD_A),))),
                                   "insufficient independent approvals"),
            "approval on old head only": (dict(pull=replace(PULL, approvals=(("sec-bot", HEAD_B),))),
                                          "insufficient independent approvals"),
            "not mergeable": (dict(pull=replace(PULL, mergeable=None)), "not mergeable"),
            "CI missing": (dict(checks=[]), "missing CI check workflow-gate"),
            "CI cancelled": (dict(checks=[replace(CHECKS[0], conclusion="cancelled")]), "concluded cancelled"),
            "CI for another head": (dict(checks=[replace(CHECKS[0], head=HEAD_B)]), "another head"),
            "CI from untrusted app": (dict(checks=[replace(CHECKS[0], app_id=1)]), "untrusted source"),
            "CI still running": (dict(checks=[replace(CHECKS[0], status="in_progress", conclusion=None)]),
                                 "not completed"),
            "admins not enforced": (dict(protection=replace(PROTECTION, enforce_admins=False)),
                                    "enforce admins"),
            "protection lacks check": (dict(protection=replace(PROTECTION, required_checks=())),
                                       "lacks required checks"),
            "force push allowed": (dict(protection=replace(PROTECTION, allow_force_push=True)), "force push"),
        }
        for name, (kwargs, expected) in cases.items():
            with self.subTest(case=name):
                found = self.reasons(**kwargs)
                self.assertTrue(any(expected in reason for reason in found), found)


class MergeEngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "control.sqlite"
        self.store = control.IntentStore(self.db_path)
        self.gh = FakeGitHub()

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def reopen(self):
        self.store.close()
        self.store = control.IntentStore(self.db_path)

    def merge(self, req=REQ):
        return control.run_merge(self.store, self.gh, POLICY, req, now=self.gh.now)

    def test_success_merges_once_and_is_idempotent(self):
        first = self.merge()
        self.assertEqual(first.status, control.DONE)
        self.assertIn(MERGE_SHA, first.detail)
        second = self.merge()
        self.assertEqual(second.status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_stale_head_holds_without_any_write(self):
        self.gh.pull = replace(PULL, head=HEAD_B)
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.gh.merge_calls, 0)

    def test_failed_gate_read_holds_then_proceeds_when_readable(self):
        self.gh.read_fail = True
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.gh.merge_calls, 0)
        self.gh.read_fail = False
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual(self.gh.applied, 1)

    def test_403_permission_denial_stops_permanently(self):
        self.gh.script = [("http", 403, {})]
        self.assertEqual(self.merge().status, control.FORBIDDEN)
        self.gh.clock += 100000
        self.assertEqual(self.merge().status, control.FORBIDDEN)
        self.assertEqual(self.gh.merge_calls, 1)

    def test_429_retry_after_waits_for_server_time_and_does_not_call_early(self):
        self.gh.script = [("http", 429, {"Retry-After": "120"})]
        waited = self.merge()
        self.assertEqual(waited.status, control.WAIT)
        self.assertEqual(waited.not_before, self.gh.clock + 120)
        self.gh.clock += 119
        self.assertEqual(self.merge().status, control.WAIT)
        self.assertEqual(self.gh.merge_calls, 1)
        self.gh.clock += 1
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (2, 1))

    def test_403_with_exhausted_quota_is_rate_limit_not_permission(self):
        reset = self.gh.clock + 300
        self.gh.script = [("http", 403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(int(reset))})]
        result = self.merge()
        self.assertEqual(result.status, control.WAIT)
        self.assertEqual(result.not_before, float(int(reset)))

    def test_secondary_limit_without_headers_backs_off_exponentially(self):
        self.gh.script = [("http", 429, {}), ("http", 429, {})]
        first = self.merge()
        self.assertEqual(first.not_before - self.gh.clock, 60)
        self.gh.clock = first.not_before
        second = self.merge()
        self.assertEqual(second.status, control.WAIT)
        self.assertEqual(second.not_before - self.gh.clock, 120)

    def test_secondary_limit_403_without_retry_after_is_rate_limited_not_forbidden(self):
        # Quota remains, so the primary reset header must be ignored for this secondary limit.
        headers = {"X-RateLimit-Remaining": "4990", "X-RateLimit-Reset": str(int(self.gh.clock + 3600))}
        self.gh.script = [("http", 403, headers, SECONDARY_MSG)]
        result = self.merge()
        self.assertEqual(result.status, control.WAIT)
        self.assertEqual(result.not_before - self.gh.clock, 60)
        self.gh.clock += 60
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (2, 1))

    def test_secondary_limit_403_backs_off_exponentially_with_minimum_60s(self):
        headers = {"X-RateLimit-Remaining": "4990"}
        self.gh.script = [("http", 403, headers, SECONDARY_MSG), ("http", 403, headers, SECONDARY_MSG)]
        first = self.merge()
        self.assertEqual(first.not_before - self.gh.clock, 60)
        self.gh.clock = first.not_before
        second = self.merge()
        self.assertEqual(second.status, control.WAIT)
        self.assertEqual(second.not_before - self.gh.clock, 120)

    def test_403_with_quota_left_and_no_secondary_message_stays_permission_denial(self):
        self.gh.script = [("http", 403, {"X-RateLimit-Remaining": "4990"}, "Resource not accessible")]
        self.assertEqual(self.merge().status, control.FORBIDDEN)
        self.gh.clock += 100000
        self.assertEqual(self.merge().status, control.FORBIDDEN)
        self.assertEqual(self.gh.merge_calls, 1)

    def test_generic_rate_limit_message_without_secondary_wording_is_not_classified(self):
        self.gh.script = [("http", 403, {"X-RateLimit-Remaining": "4990"}, "API rate limit exceeded")]
        self.assertEqual(self.merge().status, control.FORBIDDEN)
        self.assertEqual(self.gh.merge_calls, 1)

    def test_rate_limit_attempts_are_bounded(self):
        self.gh.script = [("http", 429, {"Retry-After": "1"})] * 6
        statuses = []
        for _ in range(6):
            self.gh.clock += 10
            statuses.append(self.merge().status)
        self.assertEqual(statuses, [control.WAIT] * 5 + [control.BLOCKED])
        self.assertEqual(self.gh.merge_calls, 6)

    def test_lost_before_apply_is_retried_once_landed(self):
        self.gh.script = [("lost_before",)]
        self.assertEqual(self.merge().status, control.RETRY)
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (2, 1))

    def test_lost_after_apply_is_confirmed_by_readback_without_second_write(self):
        self.gh.script = [("lost_after",)]
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_5xx_after_apply_is_confirmed_by_readback(self):
        self.gh.script = [("http_after",)]
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_unknown_outcome_with_unreadable_remote_holds_then_confirms(self):
        self.gh.script = [("lost_after_unreadable",)]
        self.assertEqual(self.merge().status, control.HOLD)
        key = control.op_key(POLICY, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.assertEqual(self.store.get(key)["status"], control.UNKNOWN)
        self.gh.read_fail = False
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_readback_showing_other_head_blocks_and_stays_blocked(self):
        self.gh.script = [("lost_after_other_head",)]
        self.assertEqual(self.merge().status, control.BLOCKED)
        self.assertEqual(self.merge().status, control.BLOCKED)
        self.assertEqual(self.gh.merge_calls, 1)

    def test_crash_after_apply_recovers_by_readback_after_restart(self):
        self.gh.script = [("crash_after",)]
        with self.assertRaises(SimulatedCrash):
            self.merge()
        self.reopen()
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_crash_before_apply_sends_exactly_once_after_restart(self):
        self.gh.script = [("crash_before",)]
        with self.assertRaises(SimulatedCrash):
            self.merge()
        self.reopen()
        # Left in SENDING; the trusted port proves nothing was sent, so one retry is allowed.
        self.assertEqual(self.merge().status, control.RETRY)
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (2, 1))

    def test_concurrent_worker_during_send_never_resends(self):
        other = control.IntentStore(self.db_path)
        seen = []

        def concurrent_worker():
            self.gh.on_merge = None  # the inner worker must not reach merge() even if the guard regresses
            seen.append(control.run_merge(other, self.gh, POLICY, REQ, now=self.gh.now))

        self.gh.on_merge = concurrent_worker
        try:
            self.assertEqual(self.merge().status, control.DONE)
        finally:
            other.close()
        self.assertEqual(seen[0].status, control.HOLD)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_sending_without_readback_or_proof_holds_and_never_resends(self):
        key = control.op_key(POLICY, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.store.ensure(key, POLICY.full_name, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.assertTrue(self.store.update(key, control.SENDING, attempts=1))
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.store.get(key)["status"], control.SENDING)
        self.assertEqual(self.gh.merge_calls, 0)
        # Once readback shows the merge landed, the held key is confirmed without a write.
        self.gh._apply()
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (0, 1))

    def test_sending_with_trusted_no_effect_proof_allows_one_retry(self):
        key = control.op_key(POLICY, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.store.ensure(key, POLICY.full_name, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.assertTrue(self.store.update(key, control.SENDING, attempts=1))
        self.gh.unsent_proof = True
        self.assertEqual(self.merge().status, control.RETRY)
        self.assertEqual(self.store.get(key)["status"], control.PENDING)
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_unknown_unmerged_without_proof_holds_then_confirms_late_landing(self):
        self.gh.script = [("lost_pending",)]
        key = control.op_key(POLICY, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.store.get(key)["status"], control.UNKNOWN)
        self.assertEqual(self.merge().status, control.HOLD)
        self.assertEqual(self.gh.merge_calls, 1)
        self.gh._apply()  # the lost request lands later
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (1, 1))

    def test_unknown_unmerged_with_proof_allows_one_retry(self):
        self.gh.script = [("lost_pending",)]
        self.assertEqual(self.merge().status, control.HOLD)
        self.gh.unsent_proof = True
        self.assertEqual(self.merge().status, control.RETRY)
        self.assertEqual(self.merge().status, control.DONE)
        self.assertEqual((self.gh.merge_calls, self.gh.applied), (2, 1))

    def test_post_merge_check_failure_blocks(self):
        self.gh.ancestor = False
        self.assertEqual(self.merge().status, control.BLOCKED)
        self.assertEqual(self.merge().status, control.BLOCKED)
        self.assertEqual(self.gh.merge_calls, 1)

    def test_compare_and_set_rejects_stale_expected_status(self):
        key = control.op_key(POLICY, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.store.ensure(key, POLICY.full_name, REQ.task_id, REQ.state_version, "merge", REQ.head)
        self.assertFalse(self.store.update(key, control.SENDING, expected=control.UNKNOWN))
        self.assertTrue(self.store.update(key, control.SENDING, expected=control.PENDING))

    def test_head_must_be_full_sha(self):
        with self.assertRaises(ValueError):
            self.merge(replace(REQ, head="abc"))


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = control.IntentStore(Path(self.tmp.name) / "control.sqlite")
        self.gh = FakeGitHub()
        self.slack = FakeSlack()

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def merged(self):
        self.assertEqual(control.run_merge(self.store, self.gh, POLICY, REQ, now=self.gh.now).status,
                         control.DONE)

    def handoff(self):
        return control.run_handoff(self.store, self.slack, POLICY, REQ, next_task="T-2",
                                   next_action="按 T-2 任务卡验收", next_owner="@ChatGPT")

    def test_handoff_needs_confirmed_merge(self):
        self.assertEqual(self.handoff().status, control.HOLD)
        self.assertEqual(self.slack.post_calls, 0)

    def test_build_handoff_is_exactly_four_lines_and_guarded(self):
        text = control.build_handoff(POLICY, status="已闭环", pr_number=7, head=HEAD_A,
                                     evidence=["merged"], next_task="T-2", next_action="验收",
                                     next_owner="@ChatGPT")
        lines = text.split("\n")
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("当前状态：已闭环"))
        self.assertIn(HEAD_A, lines[0])
        self.assertIn("owner/repo", lines[0])
        self.assertEqual(lines[3], "实际责任人：@ChatGPT")
        base = dict(policy=POLICY, pr_number=7, head=HEAD_A, evidence=["merged"], next_task="T-2",
                    next_action="验收", next_owner="@ChatGPT")
        with self.assertRaises(ValueError):
            control.build_handoff(**{**base, "status": "完成"})
        with self.assertRaises(ValueError):
            control.build_handoff(**{**base, "status": "已闭环", "head": "abc"})
        with self.assertRaises(ValueError):
            control.build_handoff(**{**base, "status": "已闭环", "next_owner": "@Owner"})
        self.assertIn("@Owner", control.build_handoff(**{**base, "status": "已闭环", "next_owner": "@Owner",
                                                          "circuit_breaker": True}))
        with self.assertRaises(ValueError):
            control.build_handoff(**{**base, "status": "已闭环", "evidence": ["a\nb"]})
        with self.assertRaises(ValueError):
            control.build_handoff(**{**base, "status": "已闭环", "next_action": "PA_HANDOFF_V1 触发"})

    def test_visible_readback_releases_next_card_once(self):
        self.merged()
        result = self.handoff()
        self.assertEqual(result.status, control.RELEASED)
        self.assertEqual(json.loads(result.detail)["released_next"], "T-2")
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_slack_rejection_does_not_release_and_retries_later(self):
        self.merged()
        self.slack.script = ["reject"]
        result = self.handoff()
        self.assertEqual(result.status, control.HANDOFF_PENDING)
        self.assertNotEqual(result.status, control.RELEASED)
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 2)

    def test_lost_post_that_is_visible_is_not_reposted(self):
        self.merged()
        self.slack.script = ["lost_after"]
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_lost_post_not_visible_blocks_without_resend(self):
        self.merged()
        self.slack.script = ["lost_before"]
        self.assertEqual(self.handoff().status, control.BLOCKED)
        self.assertEqual(self.handoff().status, control.BLOCKED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_posted_but_not_yet_indexed_is_released_only_after_readback(self):
        self.merged()
        self.slack.script = ["ok_lag"]
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.slack.flush()
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_repeated_delayed_reads_stay_pending_without_repost(self):
        self.merged()
        self.slack.script = ["ok_lag"]
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.assertEqual(self.slack.post_calls, 1)
        self.slack.flush()
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_readback_failure_keeps_next_card_held(self):
        self.merged()
        self.slack.read_fail = True
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.slack.read_fail = False
        self.assertEqual(self.handoff().status, control.RELEASED)
        self.assertEqual(self.slack.post_calls, 1)

    def test_different_posted_text_is_never_released(self):
        self.merged()
        self.slack.script = ["mangle"]
        self.assertEqual(self.handoff().status, control.HANDOFF_PENDING)
        self.assertEqual(self.handoff().status, control.BLOCKED)
        self.assertEqual(self.slack.post_calls, 1)


if __name__ == "__main__":
    unittest.main()
