# DAGU-AUTH-01 - real isolated task release (revision)
Repository: mimisecretflash-png/auction-codex-autopilot (1498760238).
Base: e6ab864d06487e4b8b0f26e53150e7ca52a9851c; target workflow/dagu-init-base-20261218.
## 1. Goal
Replace offline approval adapter objective with real isolated task release and continuation. Owner selected manual formal GitHub approval; all other frozen gates remain. Reuse Dagu, SQLite and existing single role-03 write entry. No business dispatch or production.
## 2. Whitelist
After independent card review and protected merge, role 03 may modify workflow-dagu/control.py, github_read.py, test_control.py, test_github_read.py and add release.py, test_release.py, release.yaml in workflow-dagu only. Existing fixture pipeline untouched. No credentials, protection, CI or product changes. Roles 10 and 11 independently review. No automated formal approval.
## 3. Preconditions
Clean isolated worktree at merged revision, Dagu 2.30.1, Python, existing authorized GitHub and CLI entry. Green unchanged baseline. Trusted handoff receipt binds repo ID, task, exact head, merge SHA, verified Slack message and next actor; verify provenance, reject arbitrary comments or model claims. Missing trusted transport or evidence blocks real dispatch. No new credentials or scheduler.
## 4. Acceptance
python -m unittest discover -s workflow-dagu -v; python -m unittest discover -s workflow-dagu -p test_release.py -v. Preserve existing assertions. Test wrong repo/task/head/actor, untrusted or missing receipt, missing gates, stale state, duplicate delivery, concurrent claim, crash recovery and unknown side effects. Reuse IntentStore and CAS, no second ledger. Actual isolated Dagu run reads genuine GitHub evidence, persists one release and one claim, invokes authorized role CLI and captures real result; restart/replay cannot duplicate claim. Actual protected merge after independent human APPROVED and same-head CI via existing authorized entry, then genuine Slack readback and trusted GitHub receipt trigger next isolated task; next role actually starts. No fixture counts as real evidence. Missing live transport means BLOCKED. Preserve WORKFLOW sections 6-11 including >=5s write spacing and two-failure stop.
## 5. Completion
Independent same-version security and acceptance review, regression, CI, protected isolated merge, real next-task start and formal handoff readback. No main merge, formal scheduler switch, business dispatch or WF17 PASS. Manual approval is not full unattended approval.
