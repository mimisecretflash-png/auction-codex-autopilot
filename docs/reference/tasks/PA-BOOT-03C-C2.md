# PA-BOOT-03C — C2 精确实施卡（独立复核候选）

状态：draft / NOT_RUN。此文档 PR 仅冻结实施边界和验收；当前不授权创建 dev、运行 CI、安装工具、领取业务或合并实现。独立复核、合并本卡、实际授权及领取检查后才执行 C2；C3 与 S02–S12 保持关闭。用户现行分工为 GPT 执行，Claude 非作者独立复核，Dot 仅转达，GitHub 正式交接为唯一业务权威。

## 1. 前置、版本与可核事实

- 仓库 1489671123 / mimisecretflash-png/auction-site，private。B2 归档 PR16 已合并：main `c754ca1024d2259998f5fdb706b05aa4fc0081bc`（本卡候选基线）；相对旧 main 10c86a0f77d75158b8979a1799068e2d6265d01b 仅新增证据文档80行。[独立审核](https://github.com/mimisecretflash-png/auction-site/pull/16#issuecomment-7617932260)；[用户授权及合并回执](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796986155256679)。
- B3 R3 经用户本人确认两项保留限制后有条件通过，仅限隔离验收；PR20 已关闭不合并。[最终结论](https://github.com/mimisecretflash-png/auction-site/pull/20#issuecomment-7616951643)。历史首次 Work 失败原因/副作用无原始证据，新机器人平台事件未实测，部分证据仅责任方读回；不重跑，不扩张结论。C1 受控例外 SERVER_PROTECTION=UNAVAILABLE_ACCEPTED_FOR_ISOLATED_DEV；补偿门禁 NOT_RUN，绝非服务器保护。
- 2026-12-11 本机 Desktop Commander PID28056/9024/23060 实际只读：Node v22.22.1、gh 2.106.1、user ID 345637417、repo ID 1489671123、private=true、既有 gh 身份具有读/写/管理权限（本阶段仅只读），main protected=false，main 与候选基线一致，无 dev、workflows=0。首次树查询因 PowerShell 引号导致 jq 失败，后续直接解析 JSON 成功。未改变任何权限、未读取 token。领取时重新核对身份、仓库、权限、Actions 可用性/免费额度、main/dev 与有效任务锁，缺项停。
- 运行时依赖：本机现有 Node 22.22.1（仅私有隔离阶段使用，不宣称生产安全基线）、gh 2.106.1、Git、Node 内置 node:test/assert/crypto/fs/child_process；不引入 npm 依赖、包管理安装、新进程服务或凭据。CI 候选为 GitHub hosted ubuntu-24.04、Node 22.22.1，复用官方开源 action：checkout v7.0.1 @ 3d3c42e5aac5ba805825da76410c181273ba90b1（[固定提交](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1)）、setup-node v7.2.0 @ 8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce（[固定提交](https://github.com/actions/setup-node/commit/8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce)）；上游 MIT，实施前独立复核固定版本的 LICENSE、运行器兼容性及安全公告；无确切证据不得放行或静默更换。Node 许可见 https://github.com/nodejs/node/blob/v22.22.1/LICENSE 。

## 2. 受信输入（实际 Git blob + SHA-256）

以下文件均取自同一固定提交 c754ca1024d2259998f5fdb706b05aa4fc0081bc，PID9024/23060 通过 gh 原始 Git blob 字节计算，不使用可变工作区。复核人可独立下载并核对。行列为 path / blob SHA / SHA-256。

| path | blob | SHA-256 |
|---|---|---|
| WORKFLOW.md | f79a0f924e0095246168d21d929ec39237fd1842 | 9690a192f396e6f412240c0839e6db5c44b1722cbf1c41a2cec438044d67de4c |
| docs/HANDOFF.md | 068a70b587226b8ba4953576cca1d1e0dc7d5090 | 1aa4cbaf82e95a312257ae3afa04abc5999a6b04fa94d1d6cdb72662b2f0ab79 |
| docs/ACCEPTANCE.md | 5727f2c35d4e2a00a8cb2db11010b68c1da3675a | 92a92fd65e84e8b3054512344a548f8c0ff8900d7431d8340ee2233dba8d4075 |
| docs/TASKS.md | 1da3b27f17a11704be9d3c1be68755197b40aa10 | a217f2f20f11067007e7cbfa69303aa861ad0bce29ad5b6dd2c7d767ce592d59 |
| docs/tasks/PA-BOOT-03C.md | 4469637d6e99f57e0827d91058144b0facd5ee6a | 8c607c1877c2d970712c0a0f3b98f2c52ef59326db8cfc4e0274d9a41cf1ea7e |
| docs/tasks/PA-BOOT-03C-FREE.md | 0d8189a05d4bb4cf0b6afa292bbec6fc8ffc08a1 | a285d698b897be3bdcd4c05c7438deb7593f3ee6d1532c8bc3928835a7c342da |
| docs/tasks/PA-BOOT-03C-C2-PREFLIGHT.md | b1247035593390b65bf91aed8923d3e42d50577e | be6fad21b6b0fc1fff2eb9b4c2b715177e5bbbd161df7a3cd9a6ca072faa64a7 |
| docs/evidence/PA-BOOT-03B-ISOLATED/DEPLOYMENT-READBACK.md | 413b0c1b099f52ff4e182dc18b68c83a41ba4e50 | 0f42573bbe5f7e6d6796875c0e65d57b367dd822ce11f7c469a0d6c6bd085acc |

本卡合并后必须锁定其真实合并 SHA、blob、SHA-256，且上表文件逐 blob 不变；不得用候选 HEAD 或可变 main 替代。新门禁文件尚未存在，不能提前制造哈希：下一节规定受控首次建立信任根的顺序，任何尚未取得真实哈希的文件不得被作为受信门禁使用。

## 3. 实施白名单及首次建立信任根

A. 本卡 PR 仅新增 docs/tasks/PA-BOOT-03C-C2.md，不改任何已有文件。Claude 独立复核并确认首次建立信任根的顺序；合并本卡只释放相应启动准备权限，不代表补偿门禁已运行。
B. 经本卡审核、合并、实际授权与领取检查后，GPT 从本卡合并后受信 main 建立唯一启动实现分支 feat/PA-BOOT-03C（若已存在先核对应检查点，不重建）。纯启动例外，PR 目标 main；只允许新增以下四个文件：
- .github/workflows/pa-boot-gate.yml
- scripts/boot/merge-gate.mjs
- scripts/boot/merge-gate.test.mjs
- scripts/boot/merge-gate-fixtures.mjs

C. 这是首次建立信任根，候选 gate/test/workflow 不能给自己签发可信业务合并许可。Claude 非作者在独立干净检出中核逐文件、固定版本、全部正负例、实际命令和退出码，独立复核 HEAD，记录四文件每个 Git blob/SHA-256 及实际 CI run/job 来源。仅在审核通过、平台允许、该次纯启动合并授权及基线/白名单满足时，按 WORKFLOW 纯启动例外执行一次 expected-head 合并；候选 CI 只是启动实现的辅助证据，非已受信 gate 的结论。合并后再次读回父关系、树、真实 SHA 与全部四文件哈希；只有与审核版本一致，才能将该已合并提交固定为后续受信 gate 根，保存于独立执行端的既有项目检查点并由 Claude 读回确认。任一缺失不得将新文件当可信。
D. 仅在 C 完成后，按已审核的受信 main 完整 SHA 创建 refs/heads/dev 初始 ref（若存在则核是否符合既有状态，不能覆盖、删除或强推）。读回 dev==受信 SHA，main 不变、保护例外原样。不得初始化业务目录或开启正式队列。C3 须独立冻结无业务风险的实际任务卡，不在本卡直接实施。

## 4. 可执行门禁及 CI 的固定契约

merge-gate.mjs 是独立执行器的只读判定 CLI，不含合并/发评论/领取任务/凭据修改功能。读取已验证的固定 commit/blob/SHA-256 及本机现有独立检查点；实际 gh/API 读取当前仓库/PR/任务卡/当前状态版本/基线/HEAD、精确 diff（含 rename 两端、删除、新增、模式/符号链接）、服务端授权 App 与 owner、CI run/job/event/完整 head/可信 workflow 及独立复跑回执；不得信候选 PR 自报 JSON。CLI 明确分离 fixture 测试和 live 模式，live 输入不接受伪造 API/fixture 来源。权限未知、无分页全量结果、超时/限流、回执不明、来源不明、缺失或任何不一致全部拒绝；禁止泄露凭据或接受任意命令/路径。仅 stdout 输出结构化 ALLOW/DENY、原因及完整身份/版本/证据摘要，0 仅 ALLOW；门禁拒绝退出 1，输入/取证失败退出 2。外部写入由 GPT 在现有单写者/去重锁下执行，若锁的实际独立性不能证明即 BLOCKED；不得增加服务或假造已存在的锁。

CI：仅 pull_request（opened/synchronize/reopened，base main/dev）与 dev push 的正常启动回归，workflow/job 固定为 PA Boot Gate / boot-gate；permissions contents: read，其他权限 none，GitHub hosted ubuntu-24.04，timeout-minutes: 10；不使用 pull_request_target、secrets、写 token、发布或自动合并。checkout 使用明确的 event PR head SHA（push 时 github.sha），persist-credentials:false；setup-node 固定 Node 22.22.1、关闭 package-manager-cache，不安装依赖。拒绝跨仓/fork PR，拒绝空、跳过、取消或来源不明的检查；对 PR 必须读取事件绑定的真实 head、run/job、workflow ID/path 与可信根的 workflow 字节一致；区分 GitHub 生成的 merge commit SHA 与实际 checkout head，不能凭单一 GITHUB_SHA/绿色状态判定。参考：https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows 。C2 bootstrap 前的候选 workflow 不得作为后续可信 gate。

后续独立合并：真实远端基线和 HEAD 在同一持久任务锁内核对，读取独立审查和 CI/复跑证据，运行已从受信根提取并验哈希的 gate。仅 ALLOW 才允许实际合并器用 expected-head SHA；合并前再次读 base/HEAD，合并后真实读回新 SHA、父关系/树和关联回归。expected-head 不能锁住 base，也不能阻止外部直接 push；任何意外基线/内容、写入结果不明或两个连续修复复验失败，停止释放并按原受控规则修复/回滚，不自动重试。不得将主动程序门禁称为服务器强制保护。

## 5. 真实验收标准

- 环境：node --version 精确 v22.22.1；gh --version 首行 2.106.1；gh api user 与 repos/mimisecretflash-png/auction-site 的原始响应；主/目标 refs、Actions workflow/run/job 原始响应。免费额度不可用停，不升级、不付费。
- 自测/独立复跑：在分别独立干净检出运行 `node --check scripts/boot/merge-gate.mjs`、`node --test scripts/boot/merge-gate.test.mjs`，实际退出0。CI 同命令；用 `git diff --check` 检查无异常空白；核所有白名单、git blob、SHA-256，保存原始日志和退出码。不得用作者自测充当独立复验。
- 至少覆盖独立正例和以下逐项负例，不能以总计 PASS 掩盖缺项：真实输入结构完整允许；缺失/失败/取消/跳过 CI、空检查列表、错误 event/run/job/HEAD、错误 workflow ID/path/hash、错误 repo/PR/base/head/owner/App/角色、无独立审核/复跑、旧版回执、非法状态/重复任务、过期事件、越界新增/删改/重命名/模式、修改受信测试、外部基线变化、两次失败、锁冲突、未知回执、缺失分页结果、403/429/网络失败、伪造 live fixture。隔离夹具须真实执行判定并核预期拒绝码，不制造远端违规 push、无意义评论或虚假 CI。live 只读缺 CI/无合法卡时应拒绝，不向远端发布结果。
- C2 出口：本卡及启动实现独立同版审核合并、完整固定信任根、真实 dev 初始 ref、实际正常 CI 与独立复跑证据、全部隔离正负例通过且四行读回；不能以本卡合并或 fixture 通过代替 C2/C3 实机验收。C3 仍需实际无业务风险单卡全生命周期闭环，之后才允许按原 R1 依赖冻结业务卡。

## 6. 停止与回滚

未合并候选仅保留或关闭隔离 PR，不删除既有分支、不强推；已合并发生异常，停派并按单独同版独立审核的受控 revert PR 恢复至已知基线，不擅自删除 dev 或回滚其他项目。权限/生产/真实资金/平台本人审批/核心规格变化须停止。全程不改共享监听、Dot、既有任务、R1 设计或任何业务代码；不新增账号、服务、凭据。每个步骤实际发送四行 Slack、读回、保存消息链接和明确接手人；同一状态转换最多一次正式 GitHub 评论，不重放历史。若阻塞责任仍归当前 GPT，明确恢复条件，不发实施派发。当前下一棒仅 Claude 审核此文档，复核后 GPT 核合并授权和实际条件；未经审核与合并不实施。


## 7. 2026-12-11 领取阻塞后的受控增量修订（候选）

本段为 PR21 合并后对 §1、§3–§6 的两项解阻条件补充；保留上述历史事实、八项受信输入、四文件白名单、信任根顺序和全部验收要求。仅经本纯文档增量独立同版审核并合并后生效；不表示 C2 已放行，不自行创建 dev、CI、实施 PR、安装/注册执行器或调整权限。原卡基线已合并为 main `759233767bce14de62a71646c6ce6cbe4a636d0d`，原卡 blob `d3226782cd484f10a9c59a5c561fbc2b2ffa3cf1`，SHA256 `fbc9becd3b0ca409a7805affa58d08a68dfe8afec91b60192cf079e1444c772b`。本段吸收本机修订候选（PID22984/27916，SHA256 77423F55053433255D477F56B18E0C65E408EE7B06098D9E0C6B2CAE4513B3AB）及下列原始检查点，不重复执行已通过测试。

### 7.1 CI 费用与执行器

- 已读回 Actions enabled，workflow/run/runner 均为0；账户 billing API 403，不等于额度耗尽，仓库零运行不等于账户零用量。[阻塞及增量取证](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796990436792569)。保留原 hosted ubuntu-24.04 为首选，但仅当既有授权的只读账单视图能够证实可用免费余量及有效零超额支出控制，才可启动正常 CI。不可证实则 BLOCKED；不盲试、不改预算/支付方式、不付费、不以成功 timing 代替费用控制。
- 备选方向：复用 GitHub 官方开源 actions/runner 的 repository-scoped Linux x64 自托管执行器，保留原生 Actions run/job、完整 HEAD、固定 workflow 与非作者独立复跑。GitHub 自托管运行分钟免费不等于硬件、网络、存储等资源免费；禁止付费资源及额外缓存/制品。参考 [计费](https://docs.github.com/en/actions/concepts/billing-and-usage)、[自托管](https://docs.github.com/en/actions/reference/runners/self-hosted-runners)、[安全](https://docs.github.com/en/actions/reference/security/secure-use)。PID26632/2924 下载列表 GET 成功但无可核实条目，公开 release v2.338.1 仅历史候选，不是经验证可用版本。实际仓库支持版本、许可、上游校验和、二进制 SHA256、固定 Action 兼容性、唯一标签、执行身份及清理契约均须冻结并独立复核；缺一不可改变 runs-on 或注册执行器。
- 本机 Windows 11 Home、Ubuntu WSL2（Stopped）、15.3 GiB RAM；既有检查未发现独立 VM 执行器命令。普通 WSL 可访问宿主文件及互操作，不是已验证强隔离。参考 [WSL 互操作](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop)。不得改既有 Ubuntu/宿主共享配置、安装新服务、增加账号/权限/凭据或擅自开启执行器。仅在专用隔离环境可实际证明非管理员身份、无宿主共享/凭据/进程控制/其他项目访问，且执行器费用、安装/注册授权与平台条件满足后，方可另行冻结具体执行器实施参数及独立审查；本段不授权实施或扩大权限。优先一 job 一洁净环境，ephemeral runner 正常注销、记录必要证据并清理。仅允许同仓合法白名单任务，拒绝 fork/未知来源，保持原只读 CI、超时、固定 SHA、无缓存/secret 及所有正负例；真实 runner ID/labels/status、run/job/head/workflow 和注销清理均须读回。act/actionlint 只作辅助，绝不替代原生 CI。
- 当前 hosted 余量及零超额支出证据缺失，自托管版本及隔离执行环境未验；两条路均未获实施放行，不能把本段合并当作其可用证明。

### 7.2 仓库级持久单写者与不明写入恢复

- 既有 routing.mjs SHA256 54F764EC232683B20A3B27D8490B262BB0F0A91E435D764DF4A470C286EAEA79 的事务及 one_active(task)、one_transition(task,version) 仅证明事件级领取/确认约束，不是全仓库合并锁。不得修改共享监听、旧 pending 或将事件 ack 当作业务完成。[真实隔离夹具证据](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1796990727213019)。
- 复用既有独立 SQLite 检查点，不新增服务器/常驻服务/任务队列；唯一主窗必须在正式领取前锁定具体独立数据库路径、源码版本/哈希、责任人及统一写入入口。repo_id=1489671123 为仓库级主键，绑定 owner、任务、PR、完整 base/head、任务状态版本、不可复用执行 ID、持久状态及远端回执/时间；BEGIN IMMEDIATE 原子领取、唯一约束跨任务拒绝并发；claimed→submitting→uncertain/已验证完成。真实写入前再次核 repo/PR/base/head、权限、白名单、同版审核、可信 CI/独立复跑及适用的启动例外；在同一持久锁中才能调用 expected-head 合并。独立锁的实现与验证是领取前置，若现有机制不能满足，须另按精确受审边界核准修复；不藉本段扩展原四文件白名单或先占用正式队列。
- 不因超时/崩溃自动释放或重发。只有未提交、原 owner/版本一致且确证无远端写入，才可安全取消。submitting/uncertain 必须先实际核远端 PR merged/merge_commit_sha、父关系、实际树、当前 base、受审差异、已持久回执及其他在途操作；并完成关联回归。仅独立确认预期结果才允许完成并释放；不确定则继续持锁停派，不盲重试；已合并不重复写入。外部写权限仍可能绕过，保留 C1 例外，不冒称服务器强制保护。正式写入者统一遵守锁的实际证据必须独立验收。
- 隔离夹具原始记录：PID16268 首次 exit1（Windows SQLite 清理问题），显式 close 后 PID5460 exit0；8 个不同任务子进程竞争同仓库锁，1成功7拒绝；错误 owner/HEAD 拒绝；提交态持久化后子进程异常 exit23，重启仍保留 submitting/uncertain，拒绝再次领取/盲释放；安全未提交取消后可领取下一任务；quick_check=ok。夹具 c2-repo-lock-fixture-20261211-v2.py SHA256 04FD131E02550D749B59A09E837BAC9D1AF0319499F979E5B4252ECDC9BBF634；结果 c2-repo-lock-fixture-result-20261211.json SHA256 AC35F358EA2B18BF159DA063EEE9953D85B6D4B5CC1B0F29E53914DAD5C42ABC。该证据为责任方已读回的本机隔离实测，不是 Claude 独立复跑；actual_repo_writes=0、actual_ci_runs=0、live_lock_deployed=false、remote_reconciliation_implemented=false。未取得真实远端 reconciliation、统一入口及独立复验之前，仍不得按 live 锁放行。

### 7.3 领取出口

本次只修订原卡单个 Markdown，交 Claude 独立审核，按现行常设授权与 expected-head 归档；合并后的 main、修订卡 blob/SHA256 及既有八项输入保持可追溯。实际免费执行器、独立单写者及授权/原卡领取条件仍需逐项真实验证，未满足保持 C2 BLOCKED/NOT_RUN，不发实施交接。若需改原白名单、安装/注册执行器或修改敏感权限，先取得对应的受审边界与授权。C3 仍必须完成真实单卡领取→实现→原生 CI→非作者复跑→合并→关联回归→下一卡；不释放业务、不开新队列、不重复 B3。下一棒仅 Claude 审核本纯文档增量，复核后 GPT 核实际归档条件并继续解除未满足的领取门禁。

## 8. 2026-12-12 简化增量：以 PR 约定替代自制单写锁

依据：david 在时间线回复「简化」（2026-12-11 17:17:02Z），见 [Claude 记录 7628604979](https://github.com/mimisecretflash-png/auction-site/pull/22#issuecomment-7628604979)。基线 main `e9bc9da1769246dd5bcd4ce63fa42fd50a94a8d7`，原卡 blob `2c27937d80cdf641e1033d0298b18f38f9faab2b`。本段只替换 §7.2 的“独立单写者锁”前置；§1–§7 其余内容、八项受信输入、四文件白名单、§3C 信任根顺序、§5 验收标准和放行边界不变。

### 8.1 单写者约定（取代 §7.2 的锁要求）

- 免费私有库实测 `branches/main/protection` 与 rulesets 返回 403、`allow_auto_merge=false`，不依赖服务器强制，也不称其为服务器强制保护；C1 受控例外原样保留。
- 同一时刻最多一个任务 PR 处于打开状态；GPT 仅在上一个 PR 合并并读回后才开下一个；main 只经 PR 变更，不直接 push。
- GPT 经其既有 GitHub App 通道写分支和 PR；Claude 经其 App 发回执并执行合并；两个 App 由 `performed_via_github_app` 区分，作者不得自审自合。
- 自制 SQLite 锁、LiveStore、证据验证器及 v1–v10 不再作为前置，历史产物仅归档，不创建正式 DB。
- 不明写入不重发：合并结果不明时先读回 PR、merge_commit_sha 和 main，再决定，不盲目重试；main 出现非预期变化即停派并报告。

### 8.2 审核、CI 与合并

- 启动 PR（§3B/§3C）内容为已审的四个文件，字节与 v7 一致（workflow `CDF647F4…F8BF`、gate `B27A2664…FC99`、test `4BA6DFCE…722B`、fixtures `A473A9FF…1700`）。
- Claude 在干净检出中按 §5 逐项真跑并出报告，对同一完整 HEAD 发无条件 `approved` 回执。
- 托管 CI（PA Boot Gate / boot-gate）对同一 HEAD 成功；首个托管运行若出现计费或额度错误，立即停止，不重试、不改预算（§7.1）。
- 同 HEAD 的 approved、CI 成功、mergeable、头未变、仅此一个任务 PR 打开、main 等于基线，缺一不可。启动 PR 按 §3C 需要 david 一句“合并”（或明确授权 Claude 合并）；之后的任务 PR 由 Claude 以 squash 并带 `sha=<完整 HEAD>` 合并，合并后读回 merged、merge_commit_sha、父、树和 main，并发 Slack 四行。
- 纯文档增量沿用既有做法：Claude 回执后由 GPT 合并。

### 8.3 取证方式

- 取证由 Claude 人工直接只读完成（GitHub API 读回、干净检出真跑），不另造自动采集器或验证器。仓库内 gate 的 fixture ALLOW 只是合成输入测试，不是 live ALLOW，live 路径保持 DENY。
- 本段不放行 C3 与业务开发 S02+、共享监听、部署、生产或真实资金、权限与预算变更。C2 出口仍按 §5；启动 PR 合并、dev 初始 ref（§3D）和 §5 全部通过之前，C2 保持 BLOCKED/NOT_RUN。

### 8.4 优先级澄清（回应 PR23 合并后评审 P2）

- §8 与 §1/§4/§7 冲突时以 §8 为准：§7.2 的自制单写锁前置，以及 §4「后续独立合并」中“运行 gate 且仅 ALLOW 才合并”的自动 live ALLOW 前置，均改为下列人工合并门禁，不另造验证器或数据库。
- 人工合并门禁（全部满足才可合并，缺证即停派、不重试）：唯一打开的任务 PR；main 等于基线；同一完整 HEAD 上 Claude 经 App 直接只读取证并在干净检出真跑 §5 全部项后发的无条件 approved；托管 CI（PA Boot Gate）对同 HEAD 成功，且上述真跑通过，二者缺一不可；合并用 squash 并带 `sha=<完整 HEAD>`，合并前后各读一次 base/HEAD，合并后读回新 SHA、父、树。
- 仓库内 gate 的 fixture ALLOW 不是 live 许可，live 路径仍 DENY；本节不改变 §3C 启动授权、§7.1 计费即停和 C2 出口，C2 仍 BLOCKED/NOT_RUN。
