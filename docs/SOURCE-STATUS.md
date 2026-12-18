# 来源、迁移范围与初始状态

源仓库：https://github.com/mimisecretflash-png/auction-site （私有）
读取的源 main：711d1a253caaa1e513192c04e88decd15c550d8c。
实际只读克隆源 dev：1f4b9ffda18182f9800ea9bfd2c99efe005583f7。
新仓：mimisecretflash-png/auction-codex-autopilot（私有、独立 Git 历史）。

- docs/product 保留源 dev 的 R1 20章 1077行全文四段、Word原件、原始 HTML 和 S01 UI 定稿、需求追踪及验收表，原件不改。文本/Word/HTML 同源是为可追溯和机器读取，不是重复业务需求。
- docs/reference/TASKS.md 与 tasks/ 为源 dev 原有路线、任务卡、工程及技术门禁的历史参考。文件内旧仓 PR、账号、角色和路径仅作为源记录。未复制旧监听代码、工作流脚本、Actions、执行证据包或旧凭证；历史证据与未复制路径请在原仓对应 SHA 查阅。原文件字节校验见 SOURCE-MANIFEST.tsv。
- 旧协作规范的正式来源：[源 WORKFLOW.md](https://github.com/mimisecretflash-png/auction-site/blob/1f4b9ffda18182f9800ea9bfd2c99efe005583f7/WORKFLOW.md)、[源 AGENTS.md](https://github.com/mimisecretflash-png/auction-site/blob/1f4b9ffda18182f9800ea9bfd2c99efe005583f7/AGENTS.md)、[源 HANDOFF.md](https://github.com/mimisecretflash-png/auction-site/blob/1f4b9ffda18182f9800ea9bfd2c99efe005583f7/docs/HANDOFF.md)。不复制为另一套执行规范；技术门禁、安全边界和产品验收保留，角色及路由由新根 WORKFLOW.md 统一。
- 源 PR #42 最新已知可信检查点：HEAD 8dc6f4641ad29f8f2f259df9abc70eb512158a00；[独立对账](https://github.com/mimisecretflash-png/auction-site/pull/42#issuecomment-7758074634) 表明浏览器启动及页面渲染通过、原沙箱断言失败，E5 未通过，不能认定误判。此为历史引用，不在新仓执行旧卡、不重发、不得将未合并候选当作已验收基线。旧仓现行任务及权限不因建立新仓发生变化。
- 源 R1 原 Word、全文和 UI 已归档；原历史 ZIP 未取得，原方案已记录受控收口。本次不伪造历史 ZIP，不声称复现源仓运行证据。
- 新仓初始仅文档。现有 Dagu 隔离契约样例，不含真实业务调度入口；CI、保护、权限及真实运行仍按 WF01–17 验收。现有旧仓 GPT/Claude 交叉复核规则不因新仓创建而被解除。新仓采用用户要求的 Codex 全权 V1.5 迁移候选 角色方案：1 个按需主控、10 个专业角色，Dagu 唯一计划调度，工程执行负责人唯一受控远端写入。实际放行须满足 WORKFLOW.md 和平台规则。2026-12-16 本次仅更新分工与责任闭环；产品后续补充需求全量对账不在本次变更范围内，原产品文件与历史参考不改。
- Dagu 2.30.1 CI 固定发行包来源为官方 [v2.30.1 Release API](https://api.github.com/repos/dagucloud/dagu/releases/tags/v2.30.1)，资产 dagu_2.30.1_linux_amd64.tar.gz 的 digest 为 sha256:c50565efcde0bb29f322046315f4b8bb4fc36c6e1685f581e5fb9e307de8664e。CI 在解包前校验该值，仅运行隔离契约样例。
