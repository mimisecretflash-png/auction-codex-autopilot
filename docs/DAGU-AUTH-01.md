# DAGU-AUTH-01 ? offline approval contract
Repository: mimisecretflash-png/auction-codex-autopilot (1498760238)
Planning base: 24fc344fe3b281ccf3627df967949be85bfe7ea8. Card branch: workflow/dagu-auth-01-card. Target: workflow/dagu-init-base-20261218.
## 1. Goal
Offline contract only: validate a proposed independent approval inside the existing role-03 single controller boundary. No new writer, real transport, credential access, deployment or business dispatch. Role 03 cannot originate independent review verdicts. Roles 10 and 11 provide separate evidence; fixed live mappings remain BLOCKED until verified. Planning GPT; implementation Claude; independent card/implementation acceptance clean separate session; next role 03.
## 2. Whitelist
After card approval and merge, role 03 records exact merged card SHA as implementation base and creates workflow/dagu-auth-01-impl. Only add workflow-dagu/approval.py and workflow-dagu/test_approval.py. No edits to existing tests, pipeline, permissions, product or credential files. No live adapter.
## 3. Preconditions
Isolated Windows worktree, Python, Dagu 2.30.1. Tests use fake identities and fake transport only. Existing OAuth login david2026secret-svg was verified distinct from author mimisecretflash-png; this is context, not authorization to access credentials. Neither model nor candidate code may read OAuth directory or invoke gh. Role 03 alone pushes after local independent review; CI then runs on exact pushed HEAD.
## 4. Acceptance
python -m unittest discover -s workflow-dagu -p test_approval.py -v; python -m unittest discover -s workflow-dagu -v. Both exit 0. Assert wrong repo/identity, author equality, stale HEAD, missing/duplicate role evidence, untrusted CI, absent protection, wrong state/version and duplicate intent deny fake writes. Valid fixture requires REVIEW_PASS plus CI/protection gates; persist unique intent (repo/task/version/action/HEAD), single owner, fake execution, readback and persisted result. Unknown response blocks without retry; changed HEAD invalidates prior evidence. Test rate-limit refusal and minimum one-second write spacing using fake clock. Reuse existing ledger contracts; no second ledger or state machine.
## 5. Completion
Whitelist diff, independent security and acceptance evidence, local regression, same-head CI, formal Slack readback. First failure targeted repair; second consecutive independent failure stops. No live approval, merge adapter or scheduling authorization; actual deployment remains subject to existing gates.
