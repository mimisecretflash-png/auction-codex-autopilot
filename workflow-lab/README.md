# V1.4 local workflow pilot — candidate, not production

Scope: isolated synthetic CrewAI Flow and authenticated Codex CLI proof. No auction business code, production, real money, permission changes, scheduled jobs or remote merge execution. This does not release business tasks or replace WORKFLOW.md.

## Reproduction
- Python 3.12.13, CrewAI 1.15.51, local Codex CLI 0.177.3 (existing ChatGPT login). Install requirements in an isolated venv using the official package index. Do not install globally or extract credentials.
- Use a new absolute lab state directory and unique UUID per new test. Set CREWAI_STORAGE_DIR to that isolated directory, disable telemetry, and provide the explicit authenticated Codex executable. Examples (PowerShell variables point only to the isolated lab):
  - python -u pilot_flow.py --root <state-dir> --mode fixture --run-id <UUID>
  - python -u pilot_flow.py --root <state-dir> --mode live --codex <codex-exe> --run-id <UUID>
  - python -u verify_faults.py <absolute-directory-containing-these-scripts>
- Resume the same completed run with the same UUID; do not reissue unresolved intents. The format-only recovery option is narrowly bound to the original synthetic mismatch and is not a general gate override.
- pilot_fault_fixture.py is an exact fault-injection variant, not a second scheduler; only fixture mode supports its deliberate faults. verify_faults.py produces deterministic negative-test evidence, not live remote evidence. The first fixture evidence was produced before the later intent/lock and format-parser hardening; the live evidence used the format-only recovery path after detecting the whitespace mismatch. No claim of independent source-code review of this pilot yet.

## Observed evidence
- WF01: Codex noninteractive read-only synthetic response, exit 0, actual thread and completed turn. First attempt blocked on stdin; explicit DEVNULL resolved it without disabling sandbox.
- WF02/WF03 partial: actual CrewAI Flow dispatch, three distinct live model threads, overlapping 8.9743 seconds, SQLite state. No main controller model invoked.
- WF05 partial: intentional synthetic corruption; actual independent Codex review identified backend; format whitespace initially blocked, narrow parser normalization recovered without reissuing the successful candidates; one targeted repair, second distinct review PASS; final assertion passed.
- WF06 fixture: two consecutive failures BLOCKED, exit 2, no artifact released.
- WF10 fixture partial: injected process exit 73 after durable intent; resume exit 1, unknown intent preserved, no repeated backend result. This demonstrates fail-closed handling, not automatic recovery of unknown outcomes.
- WF02 fixture partial: concurrent instance rejected, exit 1, no task results.
- Completed live run was reopened with same UUID; result records had the original six thread IDs and original timestamps; LOCAL_PILOT_PASS preserved.
- Raw evidence: four JSON files in evidence/. They contain synthetic responses/thread identifiers only; no credential, private product source or personal information. Real model and fixture results are explicitly separate.

## Remaining V1.4 gates
This is a synthetic marker pilot, not the complete 10-role implementation. The project planner, integration, UI, testing, security and infrastructure role chain, actual file permission isolation, deterministic GitHub/CI gate and API reconciliation, Slack workflow-generated handoff, Dot integration, boot/network recovery, resource limits, full multi-task flow and 72h test are not verified. A real unknown-outcome incident must remain blocked until independently reconciled; exceptions in this prototype may exit nonzero rather than produce a durable BLOCKED state. No approval bypass, no real merge, no production activation. The next task is to generalize the isolated pilot into an actual role/DAG executor against the frozen V1.4 acceptance matrix.
## Review repair (first independent review of 227d36b63d8e674dbfb206b6ce658d12bd112d99)
- A separate read-only Codex review returned CHANGES_REQUESTED. The four findings and three actual Windows sandbox canary tests are summarized in evidence/review-and-permission.json; raw review/permission files remain local and their SHA-256 values are recorded.
- Strict one-turn JSONL parsing and recorded-result validation are shared by both pilot variants. Completed-run re-entry now revalidates original role records, raw live events, review results, thread uniqueness, overlap and artifact digest; recovered historical reason is not a current failure reason. Fixture second-failure corruption is explicitly recorded separately.
- evidence/review-repair-regression.json binds 14 passing regression checks to exact repaired source SHA-256 values: six existing live streams replayed; four malformed/failed streams rejected; resumed old state verified without calling Codex; tamper rejection; new fixture; negative suite. No new live model run is claimed. verify_review_repair.py reproduces the local regression using the original isolated lab containing raw events and SQLite state; it creates a new review-fix-tests directory and never changes original state.
- The historical evidence files are retained unchanged. A new same-HEAD independent review and remaining full V1.4 checks are still required. Canary tests show read-only and sibling-directory writes denied and in-workspace write allowed; this is only partial WF04, not proof of complete role/credential isolation.