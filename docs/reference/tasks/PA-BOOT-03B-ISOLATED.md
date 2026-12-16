# PA-BOOT-03B — B2 独立常驻 GitHub 被动监听（受控修订候选）

状态：draft，仅规范变更，不授权本机实施。经 Claude 非作者同版审核、用户确认新增本机计划任务及部署窗口、规范 PR 合并后才生效；未满足均 BLOCKED。不代替 PR #10 独立审核/合并批准，不放行 B3 或业务。原 PA-BOOT-03B 共享接入路径保留、仍受原全部门禁约束；两条路径互斥，不同时启用。

## 1. 决策与已有事实
用户 2026-12-10 指示“gitea先不管，先把github监听跑通”，优先本地 DC，远程仅按需。旧 Gitea MCP 间歇超时阻塞原共享 B2，不能删掉旧源健康门禁来修改共享程序。改用一项独立本机计划任务候选，不新增服务器、网络端口、账号、令牌、第三智能体或跨仓业务路由。
- 基线 main `ca923d20e776f609effbe286475e431aee2c7435`；原任务卡 blob `1392bb9789071166ec224e0a3195d8ce6ff93dfc`。
- [PR #9](https://github.com/mimisecretflash-png/auction-site/pull/9) 已归档候选与回归；[PR #10](https://github.com/mimisecretflash-png/auction-site/pull/10) HEAD `067bc55a7b0439a97f46bcf924f0137c8c076c82` 已静态独立审核、仍开放。[原批准](https://github.com/mimisecretflash-png/auction-site/pull/10#issuecomment-7574250610) 和[进场345秒修订](https://github.com/mimisecretflash-png/auction-site/pull/10#issuecomment-7574328534) 仅适用于原两文件共享接入、2026-12-10 18:00 ICT 前，**不得继承为新增任务批准**；367s/30s 原硬回滚条件不变。
- [独立实测](https://github.com/mimisecretflash-png/auction-site/pull/10#issuecomment-7574793495)：11:00:28 首轮真实 HTTP200，原第二轮因旧 GitHub fetch failed 暂停，恢复后同 URL/ETag 实际 HTTP304，水位 04:00:27.023Z→04:13:53.738Z，baseline 不变，0 入队/失败/blocked，PID 29244 exit 0。已通过项不重跑，不等于常驻部署、收到新事件或双向唤醒。
- 2026-12-10 11:16 ICT 本地 DC：原 GitEventListenerMAX Running、正式竞拍 DB 不存在、旧 Gitea error、旧 GitHub ok，最近两完整周期非双源正常；Claude Pro 登录正常但真实竞拍 session ID 未绑定。

## 2. 最小白名单与边界
唯一新增计划任务候选 `AuctionGitListenerPassive`（实查不存在），当前 Windows 用户普通权限、IgnoreNew、单 action、不得提权或改原任务。一个独立运行目录 `%USERPROFILE%\AI-Workbench\slack-agent-bridge-max\git-listener\.auction-passive-runtime`（实查不存在）。不改变原任务、原目录文件/配置/DB、Gitea/其他项目、登录或客户端信任设置。只读旧 GitHub health/日志用于安全协调。
- 只新增运行目录内 `auction-passive-runner.mjs`、`auction-passive-runner.test.mjs`、竞拍专用 `auction-handoff.sqlite`（及 SQLite WAL/SHM）、脱敏运行日志和只用于验收/回滚的备份/证据；允许复制下列已核实的模块，禁止改其内容。实际 runner/测试/安装及停用命令在后续独立实施证据 PR 固定精确 SHA256/参数后审核、再经用户批准部署。
- 使用已实测的隔离候选副本 `.pa-boot-03b-b2-candidate-20261210\candidate\github-only-live-20261210-040003`，保留其证据及原 DB 不写。经确认无写者，用 SQLite 一致性备份导入新目录；读回 baseline/cursor/cache/事件状态，原测试 baseline/cursor 不重置、不清队列。出现未决发送/不明事件状态或不同历史时阻塞，不将 pending 当任务授权。
- 固定 repo= `mimisecretflash-png/auction-site`，repoId=1489671123，mode=passive，dispatch=false。只导入已核实 `tickAuctionPassive`；禁止调用 `listener.mjs` 的 main()、--watch、其他仓库采集、发送/领取/ACK、浏览器/Claude CLI、webhook、自动审批。调用真实默认 open，竞拍 DB 在独立运行目录。不得复制原 config.json、git-inbox.sqlite、凭据。
- 候选模块 SHA256（本地 DC 读取；复制后逐个核对，发现变化停止）：

| 模块 | SHA256 |
|---|---|
| listener.mjs | B226DCDBE04C30C00A68013D4C17D5DB66681B0B37476A46F755F6F4C5008468 |
| auction-handoff-source.mjs | 3A1FFB98A04EFB6ABBF798CF6285FEBFA069EB1AC685637A34AECAF7CF5D42C1 |
| auction-handoff-routing.mjs | 54F764EC232683B20A3B27D8490B262BB0F0A91E435D764DF4A470C286EAEA79 |
| browser-tab-conflict.mjs | 411DFC110BE1E8C91B3B8DEFE4B866FF7F56929FA4FED81C8D7BA6C37DC2F07F |
| chat-wake.mjs | 7933C306777E6A4A53D2DDF061D5DAADC7D453C940FFC08B90A8D88F38D2CB1B |
| claude-notice.mjs | B469F308877A3D6B00F86E55C5EB0329D88B6BAC0607ED0F7498E4A44DFE8600 |
| confirmation-card-watch.mjs | 117E4C9E3B90CD820734562AF760CBDDE988E84881D7A127CD3C0F2051CDDFC6 |
| formal-handoff-preflight.mjs | CF0A9986CDFEE4119C6F467C0799A74FDCE79B7B9DD43EDE1656723A5899DD1C |
| gitea-mcp-readonly.mjs | 62494D532C1B43BD43FC7CCA78E4C0967D8343339937DB2FE52A1B30A11708E3 |
| github-snapshot-identity.mjs | F8C602B73B655B1F672AD0B8FD65A981F9D4D597B7A52919C5856FF2B24537A5 |
| github-webhook-ingress.mjs | ED83B10EDF9114172C8D465BAC3ED8716DA3F00EDE265556B4CBCA3993FD2931 |
| github-webhook-recovery.mjs | EECC81E56285A5D43A064452CF6B1FFDDCD515A728BEDB58BC7896B0DBAA93E5 |

原共享文件仍按原卡白名单校验；固定 Node/gh 绝对路径及用户身份，复用现有受信依赖，不安装包、不导出令牌；实际依赖路径及导入无副作用须在实施候选验证。

## 3. 调度与共享配额保护（待独立审核）
- 单项本机任务每分钟只做本地 due/健康/锁检查，网络成功轮询间隔至少300秒，遵守持久 next_at、X-Poll-Interval、Retry-After、X-RateLimit-Reset；错过触发不补发积压网络请求，不自启第二实例。不使用多令牌/账号绕过平台限额。独立运行不等于独立配额。
- 读旧共享 GitHub 健康状态及 next_at；缺失/异常/退避则本轮跳过、保持竞拍游标不变。旧 Gitea health **不作为独立任务的启用条件**，也不读取/修改其队列。仅以既有共享末尾通知日志锚点及原300秒 sleep 作为保守空闲代理；非实际互斥锁，不能声称无并发竞争。仅在末尾锚点后3–230秒且原任务仍单实例正常、可核实 next_at/日志新鲜时开始；每次真实 GET 重新核对原共享 GitHub 健康与日志锚点、剩余时间。若无法证明有安全余量，跳过，不更改原任务或新增锁协议。
- 单次竞拍 sweep 目标上限30秒（包含序列 GET；已核实每个 gh 调用 timeout=20秒）。runner 必须在发起下一 GET 前预留完整20秒及串行延迟余量；预算不足或锚点变化时停止新增请求并 fail closed，禁止推进未完整页的游标；不得通过减短既有网络超时或放宽现有分页/配额保护来假绿。此保守门禁可能延后处理多页/详情；实际验证不可用即 BLOCKED，另行最小修订，不自行增加频率或降低门禁。
- 同一目录、同一任务/单写者、仅任务启动；禁止另一个测试/手工运行同时写同 DB。SQLite 水位与状态为权威；数据库/日志不可读、异常或持续失败时禁用独立任务，保存证据。候选 `SOURCE_BLOCKED` 不自动清除。被动队列无任何发送路径。
- 2026-12-13 Owner 已批准本独立路径的两项规范修订（对应 [Claude 带条件独立复核 #7674088079](https://github.com/mimisecretflash-png/auction-site/pull/34#issuecomment-7674088079)）：仅在本修订经非作者同版复核并按现行门禁归档后生效。§1 旧共享接入历史批准及其 367s/30s 硬回滚条件不变。本独立路径保留 367000ms（严格大于才超限）作为网络请求禁止线、竞拍独立 sweep 30s 硬停；独立 sweep 不再嵌入旧周期，不能将其耗时等同旧 tick 增量。
- 健康延迟：仅当旧 GitHub 最近两个不同完整轮询记录均为成功且无 error、最新 health.status=ok、next_at=0、完整周期时间戳有效且与最新 health.checked_at 相差不超过 2s、非未来时间、周期超过 367000ms 时，记 OLD_ROUTE_HEALTHY_DELAY（WAITING）；暂停本次 sweep，不发任何 GET，不推进游标、不领取/派发、不计为网络失败。首次、第二次符合条件的连续超限周期只暂停；下一次经核实的新完整周期不超过 367000ms 且原全部门禁满足时，才允许按原 due/安全槽/预算恢复。健康状态本身不能授权请求。不能证明健康时不得使用本例外；缺失、未知、退避仍按本节既有跳过规则；已证实旧路由实际退化（OLD_ROUTE_DEGRADED）、配额冲突、误路由、原文件变化、权限错误或 sweep 超限等原硬停条件不变。
- 连续三个**不同**已核实的健康超限周期触发 OLD_ROUTE_HEALTHY_DELAY_LIMIT：第三次即在任何网络请求前禁用独立任务，保存证据，等待受控恢复。用相邻轮询记录时间戳及匹配的 health 检查时间唯一标识周期；每分钟重复检查、同一周期重复读、进程重启均不得重复计数。复用既有隔离 DB 的持久状态（不另建服务、共享锁或 DB）；计数、周期标识与停止状态需原子保存，只有新的合规完整周期才可清零未熔断计数，未知/退避/同周期不清零；第三次已熔断的状态不得自动清除、重启或重放。持久状态不可验证时 fail closed。维护窗口内实际停用路径必须先核实；不宣称存在永久 watchdog。
- 实施/验收增量：已审候选 SHA256 `5055376A22E2858F184BC83CF48C4AB6EE2F8D17E2DB50C6F1B5218F5CA5D1F8` 仅验证健康延迟暂停与合规恢复，Claude 报 15/15（Node 24.23.0），**未实现三周期持久熔断**，不可直接部署。后续隔离候选限既有独立 runner、相关测试与该独立 DB 内必要的持久状态契约；不得修改原共享模块、配置、原 DB、计划任务参数或正式业务队列。原候选/日志保留。复用原命令 `node --check auction-passive-runner.mjs`、`node --test recovery.test.mjs sweep-recovery.test.mjs`，新增可执行测试覆盖 367000/367001ms、第一次/第二次暂停、第三个不同周期停用、同一周期反复检查/重启不重复计数、合规周期清零、未知/退避不清零、错误/权限仍阻断、持久化失败 fail closed、停止/恢复期间 0 越界 GET 与游标不变、dispatch=false；在实际固定 Node 22.22.1 路径复跑并提交真实退出码和完整新 SHA256，由 Claude 非作者独立同版复验。§4 的具体 runner 哈希、部署窗口、任务参数批准及实际部署回归仍是单独门禁；本修订不批准部署、不启动被动任务、B3、G2 或真实业务，不合并关联 #34。

## 4. 验收与停用
实施前：确认本卡审核合并、PR #10 独立证据处理完毕、用户批准具体 runner 哈希/计划任务参数/维护窗口；读回原任务和全部 SHA、旧 GitHub 健康、隔离数据库无写者；旧 Gitea 不作为独立部署门禁，但不改变其任何内容。无真实批准不得注册/启动任务。
候选测试：使用本地 fixture 覆盖 due/单实例/持久备份、未知健康或退避/空闲不足/预算不足/跨仓拒绝、304、失败不推进、dispatch=false、禁止主程序及外部发送、重启不重放。原49项已有真实测试证据保留；只对新 runner 和受影响接口补关联回归，需独立非作者复核，不用模拟替代实机。
部署验收：任务注册后的实际参数及身份/目录/权限读回；真实连续至少两次到期轮询（HTTP200/304 如实记录，不重复已验证的旧隔离304测试），水位前进且 baseline 不变；一次受控重启/下一实际到期轮询、水位/队列去重持久化；原任务保持运行、共享哈希不变、旧 GitHub 健康/周期无退化、Gitea 原配置/路由未改、无发送记录。记录实际延迟、配额、skip/blocked，不要求真实新评论作 B2 被动验收，不伪造事件。没有连续实机证据不得判常驻成功。
停用：只停止/禁用新任务，核验进程结束；保存独立 DB、日志、备份及证据，不覆盖/删除旧目录，不盲 kill 或重发。原 GitEventListenerMAX 不停启。回读原任务与 GitHub 路由；若新任务停不下来或原系统退化，停止释放并报告 BLOCKED。只有实际停用/恢复验收才能称已验证回滚。

## 5. B3 与当前停点
B3 保留原卡全部门禁，不能用独立 B2 规范替代会话授权。Claude CLI 2.1.332 已实际安装并 Pro 登录；真实竞拍云线程的 session ID 尚未核实，`--teleport` 非交互终端退出1并要求信任确认，不自动改变信任或创建新会话。GPT 专属接收绑定亦未实测；仅待合法真实绑定后，走独立审核及最小正式交接各方向一次，保留真实 App ID、评论 ID、HEAD、目标会话和接收回执。Slack 只通知读回。未完成 B2/B3 不放行业务。


## 6. 无人值守维护的限定授权与自动窗口（2026-12-14 修订候选）

Owner 本轮直接指示：“继续完成任务闭环。我们要做全程无人值守全自动工作流不要有任何审核批准确认授权合并这些问题出现。” 本节把重复人工审批改为一次范围授权后自动执行的客观门禁，**不取消非作者独立复核、CI、实际验收、既有熔断、平台强制本人授权或生产禁令**。本修订必须经 Claude 同 HEAD 独立复核及现行纯文档归档门禁后才生效；当前指示是修订工作流的依据，不伪造用户已逐项批准具体部署的回执。

### 6.1 一次限定范围，不再逐步骤询问

- 范围仅限仓库 1489671123 的既有非生产独立 B2 被动监听。具体首个维护包为已归档 [PR #36](https://github.com/mimisecretflash-png/auction-site/pull/36)（dev 6976596f6073cc4660df803cdbe88e2a2049c76e）中的单次迁移、备份、原子 runner 安装、受控启停和真实回归；候选 SHA256 `CF76D37D57C865023387138CCBA744297A4E9C0DE74711B78E511AF276397ACE`，固定 Node 22.22.1、原任务 AuctionGitListenerPassive 参数、目录、模块哈希、白名单及全部验收断言依 #36 原文。原共享任务和其他项目不动，dispatch=false；不放行 #34/B3/G2，不触及生产、资金、权限、账号、密钥、删除数据或平台安全审批。
- 执行依据须有可追溯 Owner 对上述具体维护范围的直接授权或已存在的适用常设授权记录。允许对整包一次授权，不要求逐个命令、重复迁移演练、独立复核、CI、合并、回归或交接再次询问 Owner；不把 GPT/Claude 自己的评论、摘要、标签或泛化的继续指令当作无限授权。若记录尚不明确，只报告真正缺失的范围授权，不循环生成审批 PR。非作者审核结论仍由实际执行者校验来源、HEAD/哈希及证据；失败自动返修，连续两次不通过按 WORKFLOW 熔断。
- 对已获范围授权的维护包，替换 §2/§4 及 #36 中逐次人工确定具体日历窗口的要求：首次实际接手、全项只读预检成功且确认具备在同次受控执行中停用并读回的能力时，自动确定一次最长 45 分钟窗口，记录 offset-aware 起止时间、完整授权来源和哈希。不得追溯启用已过期的 2026-12-13 22:30–23:15 ICT 窗口，不得延长窗口、不启动永久 watchdog、不另建自动执行服务。授权若限定日期则仍受该日期约束；窗口结束前按 #36 停用并核实进程数为0。不能证明能实际停用则不启用。一次维护包只执行一次；结果未知先读回，禁止盲重试。三周期粘性熔断或其他硬停绝不自动清零、恢复或重放。

### 6.2 自动分流及证据

- WAITING：未到 due、健康延迟首二次、未知/退避、安全槽不足，依 §3 原规则暂停，本轮 0 越界 GET，不重复审批、不推进游标；下一合法触发再核。执行失败按既有失败/返修规则；权限失败或平台本人确认是 BLOCKED，不能以自动点击/更换身份规避；需要改变冻结安全规则、不可逆操作或越出授权范围为人工决策，不把正常等待标成卡死。
- 已获授权且非作者同版复核、CI、原基线与白名单、原任务参数及全部实机前置通过后，依 #36 自动完成备份→单次迁移→安装→真实到期轮询→受控停用；按实际证据输出状态。保留 367000ms 禁止请求线、30s sweep、20s 预留、原配额和 due、三周期持久熔断。真实回归不足即 WAITING/BLOCKED，不把 27/27 fixture 或审批卡合并冒充部署验收。
- 研发常规门禁沿用 WORKFLOW.md 及 C2 §8.4：非作者独立审核、同 HEAD CI、expected-head squash、读回父/树/远端、关联回归、正式交接并读回；全部满足后不额外向 Owner 要合并批准。任何权限扩展、生产发布或未放行的业务阶段仍禁止。此节不是新的监听器或自动合并程序，技术端到端无人值守仍须真实验证。
- 本轮只修订本文件，不修改 runner、DB、计划任务、其他仓库、受信门禁代码或业务卡。不重复已通过的 #35/#36 测试。下一棒 Claude 核验该单文件增量、既有授权边界、自动窗口的可执行停用与读回前置、原 §3/§4 安全断言及同 HEAD CI；只出同版回执，不部署。
