# Auction Codex Autopilot｜竞拍平台独立工程

独立私有项目。产品冻结基线为 Penny Auction Lab V1.0-R1；采用 Codex 全权负责技术工作、Dagu 确定性编排、Dot 辅助监督的 V1.5 迁移候选体系：1 个按需主控 + 10 个专业角色，常态 3–5 个模型会话、建议全局最多 7 个（待实测）。规划师拆卡，执行负责人集成及唯一远端写入，正常流程不调用主控。本次只建立方案仓库，未部署调度器、未启动业务、未放行生产。

## 唯一阅读入口

| 文件 | 用途 |
|---|---|
| [产品方案入口](docs/product/PLAN-V1.0-R1.md) | 原始 R1 总纲索引，20章全文、原始 Word、HTML UI |
| [三语 S01 UI 定稿](docs/product/R1-UI-S01.html) | 已归档的完整前后台页面原型；原始 UI 仍保留 |
| [需求追踪](docs/product/REQUIREMENTS.md) / [验收标准](docs/product/ACCEPTANCE.md) | PA-R01～13、AC01～18 的原有要求 |
| [WORKFLOW.md](WORKFLOW.md) | 唯一工作流迁移方案 V1.5；四层闭环、角色、并发、门禁、恢复、风控及正式交接 |
| [任务卡模板](docs/TASK-CARD.md) | 五要素、基线、责任及证据 |
| [工作流验收](docs/WORKFLOW-ACCEPTANCE.md) | 工作流自身的可验证放行条件 |
| [来源与状态](docs/SOURCE-STATUS.md) / [原件清单](docs/SOURCE-MANIFEST.tsv) | 迁移范围、源 SHA、校验值、历史状态隔离 |

## 边界

- 产品原文和 UI 为冻结基线，不重写原文以免遗漏；DOCX、四段文本、原型是同一规格的不同载体，不是重复生效的多套规范。
- 历史任务和旧协作角色存放在 docs/reference，仅用于追溯技术门禁、路线及原证据；旧仓库链接、状态、身份、审批及执行授权不继承为新仓库事实。
- WORKFLOW.md 是新仓库唯一运行规范。产品需求及验收以 R1 原文和已批准的技术门禁为准；冲突时停止并核对源记录，不能降低门禁。
- 原仓库 auction-site、PR #42、监听、权限、生产及真实资金完全独立。本仓包含隔离调度契约样例。样例不访问远端，正式调度入口尚未切换，完整工作流仍须独立验收。
