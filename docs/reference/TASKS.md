# 任务总表与启动门禁
状态：纯文档准备。以下是工作包，不是已释放的实施卡。R1 原 Word、全文及 HTML 已在 main 5eb8842f51ebc0096e6f8b4032440e8e4279df6f 归档；不得把设计或此表当作实测。
| 工作包 | 范围与当前证据 | 状态 |
|---|---|---|
| PA-BOOT-01 | 原 PR #1 双智能体规范；本轮同步 R1 需求与验收索引 | 已合并（96a2559e11299a12896a39e9fcc62af5b7188284）；GPT 独立复核 #6267848474、Claude 正式回执 #7563439899、main 15 个 blob 与审核 HEAD 一致；Slack 读回 1796845650.838139 |
| PA-BOOT-02 | R1 20章文本1077行、HTML字节校验已通过；原 Word 文件二进制已归档（Git blob 31f5034bb5e5246cafb3fe802b473c643f5de8cd）；原工作流 ZIP 未在 main 归档 | D-PA-001 已批准并随 PR #2 合并；原 ZIP 的参考用途替代决策已收口（原件仍缺失），不代表原件已恢复 |
| PA-BOOT-03 | dev/feat、CI、独立身份、事件路由、去重、失败门禁与断点恢复实测 | 前置决策已批准；启动预检卡 PA-BOOT-03A 候选待独立审核/合并，不得直接领取工作包；仅限基础设施 |
| PA-PHASE-01 / S02 | 工程骨架、精确版本/许可/SBOM、五服务 Compose、CI、健康检查 | G1 PR #34 已合并，dev 471900f3a9b2f7f51e7ca621648bc10e60712a1a；G2-A 环境与供应链前置卡待独立复核，G2 未放行 |
| PA-PHASE-02 / S03 | 用户、权限、虚拟券、账本、商品库存 | 未发布 |
| PA-PHASE-03 / S04 | 状态机、出价、结算、WS | 未发布 |
| PA-PHASE-04 / S05 | 24个核心前台页面与三语移动布局 | 未发布 |
| PA-PHASE-05 / S06 | 16个后台模块、动态装修、RBAC | 未发布 |
| PA-PHASE-06 / S07 | 用户授权出价助手及隔离保底实验 Worker | 未发布 |
| PA-PHASE-07 / S08 | 模拟订单、地址、支付、物流、售后与回收 | 未发布 |
| PA-PHASE-08 / S09 | 14玩法、成长、排行、私人房间与练习 | 未发布 |
| PA-PHASE-09 / S10 | 虚拟时钟、批量实验、回放与经营自动化 | 未发布 |
| PA-PHASE-10 / S11 | 压测、安全、三语、24h、恢复与全局回归 | 未发布 |
| PA-PHASE-11 / S12 | 一键启停、文档、证据包与实机复验 | 未发布 |

S01 对应 R1 设计、页面原型与需求矩阵。PR #31 已将 F01–F24/A01–A16 静态原型与覆盖报告合并到 dev，merge SHA ae1b1cf238da8c78c5c1e2f62922c6eeaa48d956；合并后 86/86 单测、720/720 浏览器矩阵、F21 272/272、PA Boot Gate 8/8 通过。Owner 已明确将 C1 高棉语母语审校延期至整个界面完成后，C1 保持 PENDING；C1 不阻塞 S02 G1 工程前置，但仍是 AC13/完整三语 UI 验收门禁。原工作流 ZIP 未取得，其参考用途按 D-PA-001 由现行协作规范替代，不声称恢复原 ZIP。PA-TASK-003 S02 G1 已经 #34 独立复核及归档，PR/dev CI 均8/8；G2-A 工程环境与供应链前置证据卡为待独立复核的候选，G2 实施和生产均未放行。
各阶段严格按 R1 第18章及冻结任务卡依赖执行；有独立依赖才并行，禁止随意改业务范围。GPT 按 docs/templates/TASK.md 拆 PA-TASK-xxx，逐卡固定需求编号、原文、允许路径、禁止项、实际命令、回归、证据及恢复方式。工作包不得直接领取。
## 历史基线事实（PR #1 提交前，2026-12-10）
- main 基线 5eb8842f51ebc0096e6f8b4032440e8e4279df6f；仅文档，无业务实现。main 未保护，未见 dev 分支；CI、独立身份及路由没有真实运行证据。
- main 的恢复版 WORKFLOW.md 已由提交 4c530e76cb16a9e151156a3342b01a6c8d95acda 明确按 owner request 移除。本 PR 既有规则仍是独立候选，不恢复 main 删除内容、不自行合并。
- 原 DOCX 61675字节，SHA-256 63c22a72b94577b58315f80711a5b9a8e6bd3ac4e0396ff62e7287cf6628fdc9；原 Word 已在 main 归档；原 ZIP 未在 main 归档，不能声称已经核对原字节。不得伪造原档。
- 当前仅修订 PR #1 文档，不部署监听、不改权限、不合并、不释放业务卡。
- 只允许规范补证；不触碰真实资金、权限、生产、其他仓库；不启动业务任务或下一棒。

## 合并后事实与 BOOT-02 决策记录（2026-12-10）
- PR #1 已真实合并，main 96a2559e11299a12896a39e9fcc62af5b7188284；[GPT 同版审查](https://github.com/mimisecretflash-png/auction-site/pull/1#pullrequestreview-6267848474)、[Claude 正式交接](https://github.com/mimisecretflash-png/auction-site/pull/1#issuecomment-7563439899)、[GPT 合并后 Slack 读回](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796845650838139)。未声称 Claude 本人 Slack 发送已核实。
- 用户明确仅 GPT 与 Claude 参与执行/审核，Codex 非本项目审核门禁；GitHub 平台强制检查及已冻结测试门禁仍遵守。复用已有监听插件，正式仓库交接评论为唯一业务唤醒源。
- D-PA-001（已获用户批准，参考用途替代）：原 penny-auction-workflow.zip 的历史生成记录存在，但当前未取得实际字节，无法做原档 SHA 或差异核对；不再假设可从历史 sandbox 恢复。决定以已合并的 AGENTS.md、WORKFLOW.md、docs/HANDOFF.md、docs/ACCEPTANCE.md、docs/REQUIREMENTS.md、docs/templates/TASK.md 及任务表作为现行协作规范，取代缺失 ZIP 的工作流参考用途，而非冒充原 ZIP、原配置或已部署自动化。R1 Word、文本、HTML 及产品冻结范围不变。
- 受控收口：Claude 独立核验通过（评论 7571674257）；用户本人于 2026-12-10 01:28:49Z 批准，Claude 正式回执 7571723563；GPT 依原审核 HEAD 94ee9cdbaca636ed5933b4e219e283dfb5fcb78f 合并 PR #2，main 9adb4f1ea9a8214cee9071698a420c7b219c3cef，15 个 blob 与审核 HEAD 一致；Slack 1796866214.364169 已读回。BOOT-02 的替代决策收口；BOOT-03 只允许按经独立审核且合并的启动卡准备基础设施。将来取得原 ZIP 仅归档和差异核对，不直接执行其中脚本。
- 监听预检：既有 GitEventListenerMAX 运行，但竞拍源未配置、GitHub webhook disabled、当前本地进程无可见 API 授权来源；不复制连接器凭据、不新增服务器、不改变其他项目、权限或生产。BOOT-03 实机验证之前不宣称双向实时唤醒通过。

- 批准证据：[Claude 独立审核](https://github.com/mimisecretflash-png/auction-site/pull/2#issuecomment-7571674257)、[用户批准正式回执](https://github.com/mimisecretflash-png/auction-site/pull/2#issuecomment-7571723563)、[合并提交](https://github.com/mimisecretflash-png/auction-site/commit/9adb4f1ea9a8214cee9071698a420c7b219c3cef)、[Slack 读回](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796866214364169)。原 ZIP 仍未取得，不宣称恢复或等价校验。
- 启动预检卡：[PA-BOOT-03A](tasks/PA-BOOT-03A.md)，待非作者独立审核及合并；仅只读核验及授权内隔离证据收集，不启动业务、不改变共享监听或权限。
