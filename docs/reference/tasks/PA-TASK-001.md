# PA-TASK-001 — S01 设计与原型覆盖核对（G1 候选）

状态：draft / NOT_RUN。仅任务卡审核，不释放 S02 或任何业务实现。依据 R1 第18章 S01（本规范、页面原型、需求矩阵；未决范围及合规门禁记录）、docs/TASKS.md、docs/REQUIREMENTS.md、docs/templates/TASK.md。保留现有 R1 冻结要求，不自行修订产品范围。

## 目标和依赖

- 唯一目标：核对已经归档的 R1 原型、页面清单、需求矩阵与原文，出具逐项覆盖及缺口记录，区分已存在的视觉原型、未覆盖设计、后续实施门禁。不把静态原型当运行系统。
- C2 隔离 PASS：PR25、Slack [出口](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1797015107014429)。C3 技术生命周期：PR27 已真实非作者复跑/合并/回归，GitHub [独立通过](https://github.com/mimisecretflash-png/auction-site/pull/27#issuecomment-7631641982)、[合并后 CI](https://github.com/mimisecretflash-png/auction-site/actions/runs/48854882101)、[回归读回](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1797016297296129)，回归证据 SHA256 2e255c02d93cd5523713534efb788f172c803409d35c1f8f82e8843fa0609621。本卡同 HEAD 正式审核交接读回后供 C3 最终出口核定；C3 未全出口及本卡未归档前不得实施。
- 仓库 1489671123 / mimisecretflash-png/auction-site，main 固定受信根 `711d1a253caaa1e513192c04e88decd15c550d8c`，当前 dev `b1ffde178ffed9f65e412db4c57d4954f9172294`。G1 仅新增本卡、目标 dev，审查及同 HEAD CI 通过后按原流程归档；实际合并后的 dev SHA 才是实施基线。唯一任务 PR；不覆盖/强推，不改 main。
- 冻结来源（当前 dev blob）：docs/R1-SPEC-01.txt 1be31bbd4d672788ca1c7ed582c6f2098380861c；02 237d9b2f0d64348f89c9af2c1a0ef464548e1247；03 193a633ca16a9e108b554479359881401de15bc3；04 dcd64dd5d6eab650e46b4149b910ae86339d4ea1；docs/R1-SPEC.docx 31f5034bb5e5246cafb3fe802b473c643f5de8cd；docs/R1-UI.html ea433fa25e01cec4dbfa43808b23cae864693f08；docs/REQUIREMENTS.md 855ca7c615d23245a9b136ff29e32aff2a74a66b；docs/ACCEPTANCE.md 5727f2c35d4e2a00a8cb2db11010b68c1da3675a；docs/TASKS.md 1da3b27f17a11704be9d3c1be68755197b40aa10。原 ZIP 缺失的参考用途已按 D-PA-001 替代，不重新恢复或声称核对原字节。
- 负责人 GPT（冻结、仅覆盖核对与证据归档），Claude 非作者独立审查及合格实施 PR 合并。G1 文档由 Claude 独立审卡，GPT 按现行文档流程归档。此卡不分配或改写实际 UI 设计职责。后续实际设计/实现仍按原分工及另审卡。

## 范围与验收

- 本 G1 PR 仅新增 docs/tasks/PA-TASK-001.md。后续核对实施 PR 仅允许新增 docs/evidence/PA-TASK-001/S01-COVERAGE.md，模式100644；其余所有原文件不变。禁止修改原型、需求、任务总表、R1、门禁四文件、业务代码、依赖、权限、预算、监听或部署。
- 报告逐行列 PA-R01–PA-R13（13项）、F01–F24（24项）、A01–A16（16项）、AC01–AC18（18项）；各编号只出现一次于对应矩阵，注明冻结来源章节、原型具体锚点/可复现操作、覆盖状态（有原型证据 / 部分 / 缺失 / 不适用并说明）、缺项及后续依赖。不得因编号出现在文案或菜单中就判整个页面覆盖，不声称实机业务 AC 通过。
- 核 8分区/12分类/14模板与三语 km-KH、en-US、zh-CN、移动端边界及安全隔离；原型仅静态示例，允许离线浏览器只读验证已有页面，不运行外部未知脚本、不提交真实资金或个人资料；环境不可用则明确记录。高棉语母语审校、完整迁移 DDL/OpenAPI、S02 补丁版本/许可/安全/兼容性/硬件及上线法律/支付物流门禁按原文分别记录未验项，不擅自提前完成或取消。
- 实施和复验命令在独立干净检出运行：node --version（v22.22.1），gh --version（2.106.1），git rev-parse HEAD（实际完整 SHA），git status --porcelain --untracked-files=all（前后空），git diff --name-status <base> <HEAD>（仅 A 指定证据 Markdown），git diff --check <base> <HEAD>（exit0），git ls-tree <HEAD> docs/evidence/PA-TASK-001/S01-COVERAGE.md（100644）。逐字节核以上冻结来源及四受信文件 blob/SHA256；node --check scripts/boot/merge-gate.mjs 和 node --test scripts/boot/merge-gate.test.mjs（exit0、86/86），保存 TAP、46检查索引及逐项覆盖原始证据。以实际 HTML 和 R1 原文对照报告，不以总计掩盖缺项。未执行的浏览器或语言核验标 NOT_RUN，不造证。
- 受信 CI 仍为 workflow450189868 / PA Boot Gate / boot-gate，同完整 HEAD 真实成功与非作者独立真跑缺一不可；计费/额度错误即停，不重试或改预算。G1 仅审文档，文档 CI 不代替实施 CI。

## 流转、失败与出口

G1 本卡独立审核及正常 CI 后按 expected-head squash 合入 dev 并读回；只有 C3 出口与实际 G1 归档都满足才领取。G2 按已核定 C3 的单一正式领取/交接方式，只开一个实际证据 PR，作者实测和 CI 后发一次 PA_HANDOFF_V1 同 HEAD ready-for-review。G3 Claude 独立核报告各项与实际原文/原型、命令及原始证据；如有缺项如实退回或记录范围内的实际缺口；无条件 approved 且 CI、范围、基线、身份和唯一 PR 齐备，才由非作者按 expected-head squash 合并 dev。GPT 合并后核父、树、冻结来源、实际报告与正常 push CI，按同卡回归及 Slack 四行读回，保留实际原始证据。失败不盲重试；两次失败停派；必要时按受审 revert PR 回退，不直接 push。
完成本卡仅代表 S01 覆盖核对完成，并非所有原型/设计已完成；如有缺项，另冻最小 S01 补齐卡并经独立审核，不因本卡通过直接释放 S02。若证据确证 S01 全部依赖已满足，下一棒仍只冻结符合 R1 的 S02 工程前置 G1 卡，不直接实施。所有业务、真实资金、生产、权限、预算与监听继续关闭。

当前下一棒：Claude 仅独立审核 G1 任务卡；不实施覆盖核对、不合并、不放行 S02，等待同版审核/CI及归档。
