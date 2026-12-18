# DAGU-AUTH-01 ? isolated approval adapter
Repository: mimisecretflash-png/auction-codex-autopilot (1498760238)
Base: 24fc344fe3b281ccf3627df967949be85bfe7ea8
Target: workflow/dagu-init-base-20261218
## 1. Goal
Implement an isolated role-03 approval adapter, using the existing reviewer OAuth identity only inside the trusted controller. Preserve distinct security and acceptance evidence, exact HEAD, CI provenance and protection gates. No live queue or production deployment. Planning: GPT; implementation: Claude; independent acceptance: clean Codex session; next: role 03.
## 2. Whitelist
Implementation may add workflow-dagu/approval.py and workflow-dagu/test_approval.py only. Do not alter existing assertions, pipeline, protection, credentials or product files.
## 3. Preconditions
Windows isolated worktree, Dagu 2.30.1, existing gh OAuth directory, Python, existing CI budget. Models receive no write credentials. Use injected fake transport in tests; no remote write in implementation. Fixed role identities must be verified before any real approval. Unknown results fail closed.
## 4. Acceptance
From repo root: python -m unittest discover -s workflow-dagu -p test_approval.py -v; python -m unittest discover -s workflow-dagu -v. Both exit 0. Tests must assert wrong repo/identity, author equality, stale HEAD, missing or duplicate role evidence, untrusted CI, absent protection, duplicate intent and unknown response deny writes; valid isolated fixture sends exactly one exact-head approval and verifies readback. Preserve existing tests. No live approval until separate same-head independent review and existing gates authorize it.
## 5. Completion
Exact whitelist diff, independent security and acceptance evidence, tests and CI on same HEAD, formal Slack readback. This card does not authorize deployment. First failure targeted repair; second consecutive independent failure stops under existing rules.
