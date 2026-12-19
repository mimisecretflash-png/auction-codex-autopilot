# DAGU-AUTH-01 — real isolated task release
Repository: mimisecretflash-png/auction-codex-autopilot, ID 1498760238 (new workflow repository; distinct from auction-site). Planning base: e6ab864d06487e4b8b0f26e53150e7ca52a9851c. Target: workflow/dagu-init-base-20261218.
Status: card revision pending independent review. Dependencies: PR #8 merged; card review and protected merge precede implementation. Review receipts must bind the actual PR HEAD externally.

## 1. Goal
Release and execute an isolated engineering task from real GitHub evidence using existing Dagu, SQLite and Claude CLI; after protected merge and Slack readback release, claim and actually start the next isolated task. No product R1/PA-R/AC changes or product acceptance claims. Preserve WORKFLOW sections 6–11. Planner 02 GPT; implementation Claude; 03 controlled integration/write entry; 10 security and 11 GPT acceptance in separate clean sessions; next actor 02. No self approval.

## 2. File whitelist
Modify only workflow-dagu/control.py, workflow-dagu/github_read.py, workflow-dagu/test_control.py, workflow-dagu/test_github_read.py. Add only workflow-dagu/release.py, workflow-dagu/test_release.py, workflow-dagu/release.yaml (local Dagu definition, no CI workflow). Preserve workflow-dagu/bridge.py if present, broker.py and pipeline.yaml. No changes to credentials, protection, CI, product or existing assertions. No new ledger, scheduler or permissions.

## 3. Preconditions
Use clean isolated worktree at merged card SHA; Python, Dagu 2.30.1 and existing authorized CLI/GitHub/Slack entry. Verify versions, CLI eligibility, sandbox, quota and approved CI cost cap, protected target and independent approver identity before live writes. Missing evidence or transport means BLOCKED. Bind trusted receipt provenance to repo ID, task, HEAD, merge SHA, Slack channel C0CNQ35N6JF, message readback and next actor; reject arbitrary comments. Budget one implementation and separate review sessions, at most 15 minutes per invocation; no new paid services. Use independent clean technical review sessions under the single jiang account. GitHub-required approvals remain mandatory when enforced by the target branch; no self-approval or bypass.

## 4. Executable acceptance
From repository root: python -m unittest discover -s workflow-dagu -v (baseline and final, exit 0, all existing tests pass). After implementation: python -m unittest discover -s workflow-dagu -p test_release.py -v (exit 0, release tests discovered and pass). Test wrong repo/task/head/actor, missing or untrusted receipt, missing gates, stale state, duplicate events, competing claims, crash recovery and unknown effects. Second consecutive independent failure blocks across sessions. Reuse IntentStore and CAS; keep >=5 s write spacing. Run the isolated Dagu definition with real evidence and record actual CLI result, SQLite claim, protected merge after independent human APPROVED and same-head CI, Slack readback, next task generation/claim and actual start. Replay/restart without duplicate dispatch. No fixture substitutes for live evidence.

## 5. Completion and stop
Bind security, independent acceptance, CI and review receipts to exact HEAD. Merge only to workflow/dagu-init-base-20261218 through existing protected entry after all platform-required approvals; read back merge and formal Slack handoff. Persist DONE only after readback. No main merge, production, business dispatch, formal scheduler switch or WF17 PASS. Stop after acceptance; first failure targeted repair, second consecutive failure fuse.
