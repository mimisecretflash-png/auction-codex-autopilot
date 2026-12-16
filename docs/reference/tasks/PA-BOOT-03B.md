# PA-BOOT-03B — 竞拍正式评论专属监听与双向唤醒

状态：draft；仅提交启动卡候选，未经 Claude 非作者审核、GPT 合并及本卡前置条件满足，不得实施。仅基础设施，业务开发仍禁止。目标唯一：复用 GitEventListenerMAX，独立接入 auction-site 正式评论，并在合法会话绑定后真实验证 GPT↔Claude 传达；不新建服务器、账号、令牌或第三审核者。

## G1 依据、范围与责任
- 基线：经审核 main `f7511605230df613aec4a2ce011e8d696ae8c88a`；领取时记录本卡实际合并 SHA，若 main 出现无关变化先核验。依据 WORKFLOW.md、HANDOFF.md、PA-BOOT-03A、[预检报告](../evidence/PA-BOOT-03A-preflight.md)、[Claude 独立复核](https://github.com/mimisecretflash-png/auction-site/pull/4#issuecomment-7572204593)。使用 BOOT 专用 main 例外，不创建 dev 或业务分支。
- GPT 在已授权本机执行；Claude 独立审查实际差异、可见证据和接收侧回执，不声称自己复跑本机命令。GPT 不给自身实现签发独立审核结论。无可信独立复验能力的适用门禁记 BLOCKED，不能全绿放行。
- 本卡分段执行：B1 隔离候选及测试；B2 被动真实评论源接入；B3 独立会话绑定及双向唤醒。B1 通过且独立审查后才可准备 B2；B2 经实际只读结果及其他路由回归确认后才可准备 B3。未经对应批准及实机前置，不启用后续段。不开放业务执行、权限修改、保护规则、真实资金、生产、CI/dev 创建或第三审核者。

## 本机白名单与基线
现有目录：`%USERPROFILE%\AI-Workbench\slack-agent-bridge-max\git-listener`，Node v22.22.1、package 0.1.0，既有计划任务 GitEventListenerMAX Running。2026-12-10 本机只读 SHA-256（领取时核对，不匹配先停止确认，不覆盖并行更新）：
| 现有文件 | SHA-256 |
|---|---|
| listener.mjs | 1EBB69BDE24B2224F11DE8A6E1ABF341DB3058351B4864BB573DED539953B3B0 |
| config.json | 508F34EB5682B75BD212ED6DA164F66912D14B60DA66F1D529F742304C36D586 |
| chat-wake.mjs | 7933C306777E6A4A53D2DDF061D5DAADC7D453C940FFC08B90A8D88F38D2CB1B |
| claude-notice.mjs | B469F308877A3D6B00F86E55C5EB0329D88B6BAC0607ED0F7498E4A44DFE8600 |
| formal-handoff-preflight.mjs | CF0A9986CDFEE4119C6F467C0799A74FDCE79B7B9DD43EDE1656723A5899DD1C |
- B1 允许新增四个候选文件：`auction-handoff-source.mjs`、`auction-handoff-routing.mjs`、`auction-handoff-source.test.mjs`、`auction-handoff-routing.test.mjs`。上述文件本次实查均不存在。允许在隔离临时目录创建测试数据库、测试输出及备份；不接触现有 git-inbox.sqlite 写入、不发送实际消息、不改现有模块。
- B2/B3 候选允许最小修改 `listener.mjs` 接入独立调用点及 `config.json` 新增独立竞拍配置段；新增文件/模块若需扩展白名单，先走变更审核。独立持久化文件 `auction-handoff.sqlite` 仅用于竞拍，保持原 source、原配置值、原任务参数、原 shared inbox、旧唤醒白名单及其他项目状态不变。实际启用前留备份及哈希，先审差异；不得将竞拍加入通用共享来源或降低现有旧项目安全校验。不得修改原测试、chat-wake.mjs、claude-notice.mjs 或其已有审批条件；若无合法可复用的会话传达入口则阻塞 B3，而不是绕开限制。必要的独立竞拍目标绑定由用户授权的正常客户端操作完成。
- 原有测试为受信回归来源，不改写以制造通过。实际存在的测试文件：listener.test.mjs、claude-notice.test.mjs、github-webhook-ingress.test.mjs、github-webhook-recovery.test.mjs、formal-handoff-preflight.test.mjs。验收脚本固定于本卡断言及经独立核对的候选测试版本。报告仅提交脱敏证据，禁止提交 token、cookie、授权头、原配置、隐私聊天正文。

## B1：独立来源及路由候选
- 固定 repo ID 1489671123/全名 mimisecretflash-png/auction-site、授权 GitHub user ID 345637417。以 GitHub API 服务端 performed_via_github_app 核验发送角色：GPT 1144995/chatgpt-codex-connector/openai；Claude 1236702/claude/anthropics。缺失、不符、角色与首行矛盾均拒绝；同登录本身不授权。只接受创建且未编辑的 PR Conversation 顶层正式评论，首行严格按 HANDOFF.md；再次核当前 PR、完整 HEAD、任务（含 BOOT 编号）、当前受信状态版本、允许转换及目标角色。历史已合并 PR 仅用于身份证据，禁止重放；正文不得成为未经核验的命令。
- 使用现有合法 gh CLI 的 GET 认证入口，串行、受限响应、明确超时、ETag/分页/持久化水位。按 WORKFLOW 处理 304（CLI 可能退出 1）、403/429、Retry-After、X-RateLimit-Reset、X-Poll-Interval，失败不得丢失水位或重试风暴。默认沿用现有 300s 周期，不能称实时推送；没有已核验 webhook 路径时不启用或另建服务。现有支持路径如后续可合法复用，须独立审核签名与 delivery ID 后才可接入。
- 去重键至少绑定 repo、comment ID、PR、task、HEAD、状态版本及目标角色；持久化基线、领取/发送/回执状态与单写者锁。初次启动建立基线不发送旧评论，重复及乱序不领取。发送结果不明确时暂停、读回目标及状态，不盲目重试。普通评论、ACK、编辑/删除、push、审核摘要、跨仓、错误 App、过期/已关闭 PR、无任务卡、非授权或不合法转换全部拒绝。
- 隔离测试命令：`node --test auction-handoff-source.test.mjs auction-handoff-routing.test.mjs`，预期退出 0，逐项覆盖上述拒绝矩阵、两种角色正例、无目标禁用、304、分页/断点失败不丢事件、限流退避、重复事件、重启不重复发送及不确定发送结果停止。夹具仅测试逻辑，不连接实际会话或制造远端评论。
- 既有回归：`node --test listener.test.mjs claude-notice.test.mjs github-webhook-ingress.test.mjs github-webhook-recovery.test.mjs formal-handoff-preflight.test.mjs`。先确认其为隔离测试且不发送真实消息；存在真实发送或外部写入的测试不直接运行，先独立核验安全入口。记录实际数量、退出码与限制；原配置及文件哈希不变，不能以模拟测试冒充 E2E。

## B2：被动接入
- 在 B1 证据经独立复核且允许后，最小接入原调度器，独立竞拍队列仅接收经核实的新正式事件，dispatch 默认 false。实际 GitHub 认证读取并记录 HTTP 状态、条件缓存、基线水位；已知旧评论不得入唤醒队列。验证已有共享调度器和水滴筹路由不退化；启动/恢复需确保无未决发送或重复执行，必要时保持禁用。只读 API 不另发测试评论。
- 预期：原任务仍正常运行；竞拍 source 状态真实可见；历史事件未唤醒；重启恢复不重复；原队列及配置值保留。失败回退本轮批准修改及配置、隔离数据库保留审计，不覆盖其他项目状态。不改变任务权限或认证。

## B3：双向唤醒实机门禁
- 在 B2 通过且 GPT/Claude 的独立竞拍会话分别以真实客户端 URL/稳定身份锚点/项目范围/可操作性/空闲状态完成授权绑定后，才可启用对应目标；禁止复用旧 Chat wake test、Repository notification transport test - Claude 或 Angel Fund 窗口。会话不明、策略拒绝、平台强制本人操作时停，禁止直接注入、替点审批或借另一工具绕过限制。
- 使用最少量真实、已授权且同版的正式交接（例如后续开放的证据审核 PR 中 GPT→Claude 审核请求、Claude→GPT 独立审核回执），不创作无意义活动或重放历史评论。监听只将已验证的评论链接转给目标，目标读取 GitHub 当前状态、任务锁与授权后接续。逐条保存真实 comment ID、服务端 App ID、HEAD、唯一队列 ID、目标会话身份、发送与接收确认时间及实际接收侧回执；两方向各一次，重复交付为零，其他项目误唤醒为零。接收侧确实收到并按授权处理才算通过，不以队列入库、输入草稿或发送按钮代替实际回执。
- 严格区分：B1 测试通过、B2 实际被动接入、B3 两向真实接收。按实际延迟报告，轮询不可称实时 webhook；当前无 webhook，不新增服务器。不在本卡放行其他 BOOT-03 门禁或任何业务；保护/CI/dev 等仍另行按原规范处理。

## 交付与停点
提交脱敏证据及最小 diff（在允许的后续审核入口），记录基线、实际命令/退出码、文件哈希、独立审核结论、回滚点、未验证项、真实事件水位及 Slack 四行读回。初次本卡审核仅审核范围，不领取实施。GPT 执行本机、Claude 独立复核；不允许自审自批。未满足任一门禁记 BLOCKED，不派后续业务任务。
