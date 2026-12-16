# PA-TASK-002 / PR #31 一次性独立审核角色决策（b4bd0c15 候选）

状态：候选 / 未生效。依据 David 本轮明确批准“为新确切 HEAD 重走独立审核角色决策”。本文件只重新核定 PA-TASK-002 S01 / PR #31 的一次性独立审核候选，不代表实现审核通过、合并许可或 S02 放行。只有本文件完成非作者同版审核、纯文档门禁并归档，且随后 Codex 对重新打开的 #31 完成真实独立审核，候选资格才可用于本次 HEAD。

## 1. 固定适用范围与事实

- 仓库：GitHub `mimisecretflash-png/auction-site`，repo ID `1489671123`。
- 唯一适用任务：PA-TASK-002 / S01 / PR #31。
- 固定实现分支：`feat/PA-TASK-002`。
- 固定实现 HEAD：`b4bd0c15bc1f5c2ffc775ec15708062c5d574399`（父提交 `d096cc0fc0b17be09f7f9996f4f5da0d7e3eab3d`）。HEAD 改变，本例外立即失效，必须重新决策。
- 本轮归档前基线：dev `cd4241b86aa7c1a46d3d08185be9006410b6526a`；main `711d1a253caaa1e513192c04e88decd15c550d8c`。归档后须读回实际新 dev SHA；不得把本轮归档前 SHA 当作归档后有效基线。
- PR #31 归档前真实状态：OPEN；base=dev；HEAD 如上；22 个提交；仅两文件：`docs/R1-UI-S01.html`、`docs/evidence/PA-TASK-002/S01-DESIGN-COVERAGE.md`。PR 提交列表中 21 个作者为 `claude`、1 个作者为 `mimisecretflash-png`（该所有者身份包含 GPT 的提交），无 Codex 作者提交。仅“没有 Codex 提交”不足以单独证明独立性。
- 旧 `docs/tasks/PA-TASK-002-REVIEW-EXCEPTION.md` / PR #32 已归档，但其适用实现 HEAD 固定为 `4eba158148a3306409a206e1b9d503c341333a62`。它不覆盖当前 `b4bd0c15...`，不得沿用其旧 HEAD 的审核许可。
- PR #31 当前 7 条非 outdated、未解决的 Codex review threads，均绑定当前 HEAD：
  - `PRRT_kwDOWMqT087DDzL6`：F05 SCHEDULED / SETTLED / UNSOLD / CANCELLED 状态专属结果。
  - `PRRT_kwDOWMqT087DD5mn`：F05 定时 / 定额 / 定次自动出价授权窗口与成本上限。
  - `PRRT_kwDOWMqT087DD9_P`：深色后台导航对比度。
  - `PRRT_kwDOWMqT087DEDwC`：深色手机固定操作栏对比度。
  - `PRRT_kwDOWMqT087DFtQy`：F21 本单应付与已消耗券成本分离。
  - `PRRT_kwDOWMqT087DNH8y`：F05 / A12 本地交互后的键盘焦点恢复。
  - `PRRT_kwDOWMqT087DNH8z`：A12 独立 Khmer 预览行高。
- 同头 PA Boot Gate run `49042051364` 已 completed/success，boot-gate 8 个步骤全部 success。它不是浏览器完整验收或独立审核批准。
- 精确 HEAD HTML 本机 Git blob：`d002fb095c26d09ff019d94059e9f6fc42f5054c`。
- GPT 本机独立证据（均在授权设备，不是 Codex 证据）：作者 F18 脚本 144/144、exit 0；GPT 扩展 F18 324/324、exit 0；7 条开放评审意见的定向回归 279/279、exit 0、0 pageerror、0 unexpected external request。定向回归对比度：后台导航 9.853:1、手机固定栏价格 17.063:1、倒计时 9.900:1；Khmer 预览行高比 1.75。证据目录：`AI-Workbench\auction-site-evidence\PA-TASK-002\language-review\gpt-independent-f18-b4bd0c15-20261213`，SHA256SUMS 13/13 已读回匹配。上述证据可供 Codex 阅读，但不得冒充 Codex 本人复跑或正式 thread resolution。
- S01 原设计覆盖报告声明 F01–F24 / A01–A16 共 40 个视图，40×3 语言×6 宽度=720 组，状态矩阵 5760 组；所有业务 AC01–AC18 仍 NOT_RUN。高棉语母语审校、Noto Sans Khmer 实际字形/断行目视仍 PENDING。不得将本次静态设计验收等同业务或发布验收。

## 2. 一次性 Codex 独立审核候选

- 本机现有 Windows Codex 应用已包含可执行 CLI：`C:\Program Files\WindowsApps\OpenAI.Codex_26.1201.5006.0_x64__2p2nqsd0c76g0\app\resources\codex.exe`；只读版本检查返回 `codex-cli 0.174.0-alpha.17`，`codex login status` 返回 `Logged in using ChatGPT`。GitHub CLI 2.106.1 当前已授权仓库所有者账号；不在本文件中记录或暴露任何 token。
- Codex CLI 目前只执行过版本、登录状态和帮助信息检查；尚未对本次 HEAD 执行代码审核或修改代码。PR #31 的 22 个提交作者列表没有 Codex；既有 GitHub Codex review bot 的 COMMENTED 评论也不等于本次 CLI 独立审核。
- 独立性按实际审核执行主体判定，而非仅按共享登录名、GitHub App 身份或提交邮箱判定。Codex 必须以一个全新、独立、只读的 Codex CLI 审核会话执行；不得复用 GPT / Claude 的评审结论作为自己的发现，不得参与实现、供稿、修补、提交或推送。
- 本候选不自动赋予新账号、服务、凭据、GitHub 权限、仓库写权限或合并权限。若 CLI 无法在现有授权环境中访问精确代码与证据，若需要新增权限/凭据，或若执行需要将私有源码发送到现有授权范围之外，立即 BLOCKED，不绕过、不扩权。
- 只有实际运行记录能证明执行主体、Codex CLI 版本、全新会话/会话标识、完整 HEAD、有效 base、只读环境、命令、起止时间、退出码、原始输出和前后工作区状态，才可确认本次候选资格。仅登录状态或“无 Codex commit”不构成充分证明。

## 3. Codex 必须完成的独立审核

在本文件归档、#31 重新打开并读回新 dev 基线后，Codex 必须在独立干净检出中绑定完整实现 HEAD `b4bd0c15bc1f5c2ffc775ec15708062c5d574399` 与归档后的实际 dev SHA：

1. 审查 PR #31 相对有效 dev 的完整精确 diff、两文件 100644 白名单、22 个提交、原始 R1、PA-TASK-002 任务卡、S01 设计覆盖报告及所有历史修订；确认原 `docs/R1-UI.html`、需求/验收资料和四个冻结门禁文件无变更。
2. 独立核验 40 个视图、三语、六宽度、页面/房间状态、触区、键盘焦点、深色主题对比度、Khmer 行高与独立预览、F05 授权边界、F21 金额口径。检查原始矩阵、截图、日志、哈希和报告是否相互绑定；作者报告只能作为来源证据，不能替代 Codex 自己的适用断言。
3. 对上列 7 条当前未解决 review threads 逐条给出 disposition：确认修复、指出仍存在的问题，或解释为何不适用。不得只凭 GPT 279/279 结果批量关闭线程；不得未经正式审核直接 resolve threads。
4. 在既有本机 Node.js 22.22.1 / Chrome 157.0.8103.81 / Playwright 1.60.0-alpha 环境内，对影响项独立执行真实浏览器断言；按 PA-TASK-002 原卡复核 40×3×6=720 矩阵及适用状态/无障碍断言。记录实际运行，不得用静态源码检查、作者日志或测试脚本正常退出代替浏览器断言。
5. 审核固定 Node / boot gate、同头 CI、`git diff --check`、文件模式与白名单。Codex 不得修改工作树；执行前后 `git status --porcelain --untracked-files=all` 必须为空。推荐在独立干净检出中使用 Codex 的只读 review 模式与 ephemeral/worktree 隔离；不调用 apply，不写回仓库。
6. 仅当所有当前适用断言真实满足、7 条意见逐条有结论、同头 CI 成功、证据完整时，才可通过既有可信通道对完整 HEAD + 有效 base 明确出具无条件 `approved`。否则明确 `changes requested` 或 `BLOCKED`，给出精确文件/行号、失败命令和证据。不得将 C1 母语审校、字体目视、AC01–AC18 或 S02 伪装为当前已通过。

Codex 的 review 输出、会话标识、日志、哈希与退出码须由 GPT 只读读回并绑定本次 HEAD/base；GPT 的后续核归档不替代 Codex 审核。任何 HEAD 或有效 base 变化，须重新确认绑定；实现 HEAD 变化则本次角色例外失效。

## 4. 合并与发布边界

- 本例外只允许 Codex 对固定 HEAD 承担一次性独立审核角色，不授权 Codex 或 GPT/Claude 合并 PR #31。
- 若 Codex 不具备既有合并能力，沿用旧 #32 已审核的执行主体规则：只有 David 本人可在 GitHub 网页端以既有权限人工执行实现 PR 合并，并由本人明确声明是本人独立决定；必须读回合并事件 actor、`performed_via_github_app` 无 App 归属及合并 SHA，并核实实际执行主体未参与实现。无 App 归属本身不充分；GPT/Claude 的 App 或 CLI 写入不得冒充 David。
- 即使 Codex 无条件批准，仍必须重新核对唯一任务 PR、有效 base/main、完整 HEAD、同头 CI、mergeable 与全部原门禁。未获 David 本人单独的合并执行，不得合并。
- C1–C3、高棉语母语审校、字体实渲染、业务 AC01–AC18、S02 G1/G8、业务实现、生产、真实支付与部署均不在本次例外范围内；继续保持 PENDING / NOT_RUN / 未放行。

## 5. 唯一 PR 归档与重开顺序

1. 按旧 #32 已验证流程，先临时关闭 PR #31，保留 `feat/PA-TASK-002` 分支与 HEAD，不删除、不合并、不标完成。本次已在 GitHub 读回 #31 closed、merged=false、HEAD 仍为 `b4bd0c15...`；open PR 列表为 0。
2. 从归档前 dev `cd4241b86aa7c1a46d3d08185be9006410b6526a` 建立纯文档分支，只新增本文件 `docs/tasks/PA-TASK-002-REVIEW-EXCEPTION-b4bd0c15.md`。不得改旧例外文件、实现文件、CI、权限、监听、main 或其他项目。
3. 由非本文件作者 Claude 独立审核该纯文档 PR，明确披露其是 PR #31 实现作者之一；核完整 HEAD、唯一 PR、单文件白名单、base/main、文本内容及同头 CI。只有无条件纯文档 approved + 同头 CI success 后，GPT 才按既有纯文档规则 expected-head squash 合并此文档 PR 并读回父/树/文件 SHA。
4. 合并后读回实际新 dev SHA；确认旧 dev 为新 dev 祖先、相对旧 dev 仅新增本文件、main 不变、实现分支及 HEAD 不变。若基线异常即停。
5. 重新打开原 PR #31，读回新 base SHA、固定 HEAD、两文件差异、mergeable 与新同头 CI。不得沿用旧 base 的 CI 或任何旧 HEAD 审核。
6. 只有以上归档/重开读回全部通过，Codex 才可启动本次一次性只读独立审核。每段正式工作均按 Slack `#angel-fund-handoff` 四行交接并读回。

若纯文档审核失败、CI 不成功、Codex 独立性/只读环境/真实运行不可核验、或出现范围漂移，则本候选不生效，PR #31 保持关闭/受阻；不新增权限、不强推、不绕过门禁、不放行 S02。
