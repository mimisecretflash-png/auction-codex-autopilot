# PA-BOOT-03C — dev、CI 与启动门禁的最小准备卡

状态：draft。仅文档候选；由 Claude 独立复核、GPT 按原工作流审核合并文档后仍须满足下列前置，不得直接实施。业务 S02–S12 均未发布。本卡不改变 R1 或原门禁，不替代 PA-BOOT-03B 的实际双向唤醒验收。

## 1. 当前基线和证据
- 仓库唯一 ID 1489671123、mimisecretflash-png/auction-site；候选基线 main `a20f52c665d23ba3739739f360cab1e16dc94558`。实际领取时重新锁定届时经审核的 main 及本卡合并 SHA；任何基线变化须先审影响。
- BOOT-01、02 及 03A 依据既有已合并规范和证据。B2 的真实双向被动入队及非作者远端复核见 [PR16 回执](https://github.com/mimisecretflash-png/auction-site/pull/16#issuecomment-7577454303)。PR16 保持开放用于既有 Claude 订阅；不重复运行 B2。
- 2026-12-10 本地 DC PID3944，实际 gh GET：branches exit0，main protected=false，无 dev；actions/workflows exit0，total_count=0；rulesets HTTP403（Upgrade to GitHub Pro or make this repository public to enable this feature），PowerShell 因 native error 停止。不是已通过保护/CI。仅使用既有认证，未读取 token 或改权限。[四行读回](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796888160916949)。
- 用户决定仅普通 GPT 聊天，Claude 自主接收已订阅 PR；既有 Dot 只在有 GPT 工作时送固定唤醒语，其他不管。GitHub 仍是唯一业务权威；收到提示不等于授权。新 PR 需先核实 Claude 已订阅，首次订阅通知为协调而非正式交接。B3 正式两向接收仍待真实证据，不能以用户决定或 B2 入队代替。本卡不更改 Dot、监听、接收器、会话权限或 B3 原门禁。

## 2. 前置门禁和冻结顺序
C0（本卡审核）：只审核新增文件、基线、边界、保护缺口、最小后续任务；不合并本卡之外任何修改。R1 文本、HTML、Word、已有任务及证据保持原 blob。
C1（受信保护方案）：先只读确定账户当前实际可用的私有仓库保护能力、保护 main/dev 与必需 CI 的最小设置、是否有其他合法已有组织规则。不把本地 hook、标签、机器人自报或 CI 通过替代服务器保护。若仍 403，记录 BLOCKED；私有仓库不改公开、不升级套餐、不修改成员权限或规则、不变更认证。需要用户本人明确决策及平台允许后另立精确设置卡；不能通过本卡自动放行。
C2（dev/CI 实施准备）：C1 有真实可执行受审方案、B3 实际接收通过、PR16 证据完成应有审查和合并且启动基线已锁定，方可冻结后续实施卡。该卡精确列出仅 dev 初始 ref、必要 workflow 及无业务风险的启动验收脚本/夹具的路径、版本/许可证、触发器、权限、运行命令和回滚；不直接在 main 提交、不强推、不新增服务器/账号/令牌。CI 采用最小只读权限和固定版本的受信动作；禁止 pull_request_target 执行不受信分支、明文凭据、自动发布或自动权限扩大。新增 workflow 或分支必须按独立审核及实际授权执行；C0 本身无这些写权限。
C3（真实启动门禁验收）：经审核的后续卡执行后，实读 dev SHA/保护生效状态/CI 配置与完整提交绑定的必需检查；实际无业务风险的单卡生命周期须覆盖领取→实现→CI→非作者干净检出复跑→合并 dev→关联回归→下一卡。检查失败、缺失、取消、跳过、错误 HEAD、跨仓/角色、重复领取、越界、过期事件、两次修复失败和不确定回执必须阻止释放。平台强制本人确认不代点。原 BOOT-03 验收全部保留。

## 3. 责任、验收和停止
- GPT 负责冻结卡、核真实基线和受信权限/CI 证据；Claude 独立审文档，后续依原分工实现；不得自审自批。只有现有正式协议的合法状态转换可领任务，Dot 的固定提示不是工作授权。
- 本候选白名单仅新增 `docs/tasks/PA-BOOT-03C.md`；不修改 WORKFLOW/HANDOFF/TASKS/R1、不改现有34个 main 文件、不修改 PR16 HEAD 或关闭其订阅。无 dev 或 CI 创建、实际配置、部署、生产、真实资金、其他仓库/共享权限修改。Issue #14/#15 对应业务需求补充保留，等 S02 等正式任务冻结前核对，不在本卡释放。
- 验收：远端 PR diff 仅一个新增 Markdown；逐 blob 对照 base 原文件未变；实际审核绑定完整 HEAD；Slack 四行发出并读回；记录 PASS/BLOCKED/NOT_RUN，不冒称业务或启动门禁已通过。
- 任何保护能力缺失、B3 未通过、未审授权或必需检查不可信均 BLOCKED，不释放 dev/CI 实施或 S02。C0 文档候选回退仅撤回未合并的单文件 PR；不操作运行任务、数据库或其他项目。
