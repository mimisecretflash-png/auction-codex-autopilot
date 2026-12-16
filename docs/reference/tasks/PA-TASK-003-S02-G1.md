# PA-TASK-003 — S02 工程基础与供应链门禁（G1）

状态：draft / G1_CANDIDATE / NOT_RUN。此卡只冻结 S02 工程前置及后续实现验收合同；未经 Claude 同 HEAD 独立审核、文档 PR 合并和后续明确状态转换，不得标记 ready-for-dev。当前授权不包含 G2 工程实现或生产放行。

## 1. 唯一目标

冻结一份可复现、可审计的 S02 工程基础任务规格：Node/pnpm 工作区、精确依赖和容器镜像锁定、许可证与 SBOM/CVE 门禁、五个长期运行服务的本地 Compose、迁移一次性任务、健康检查及独立 CI。只建立空壳工程与运行基础，不实现竞拍业务。

通过条件：G1 文档 PR 只改本卡白名单；Claude 对同一 40 位 HEAD 独立复核；现有 PA Boot Gate 对该 HEAD 成功；所有 G1 命令和差异断言通过。G1 完成不等于 G2 已释放，更不等于 S02 已实测完成。

## 2. 冻结来源与需求对应

- docs/R1-SPEC-03.txt 第12章：Monorepo、PostgreSQL 权威状态、Redis 仅缓存/通知、开源复用门禁、精确补丁版本/镜像 digest/lockfile、许可证/SPDX/SBOM/CVE、五服务 Compose、127.0.0.1 绑定、healthcheck、迁移 job、持久卷和回滚。
- docs/R1-SPEC-04.txt 第18章：S02 工程交付范围；不得把计划或局部测试称为整体完成。
- docs/R1-SPEC-04.txt 第19章及 docs/ACCEPTANCE.md：AC01 的 S02 部分是 Docker 干净启动和五服务就绪；登录、退出、权限拒绝仍需 S03，不得由 S02 冒领完整 AC01。
- docs/REQUIREMENTS.md：冻结需求索引；不得修改 R1 业务规则。
- WORKFLOW.md、AGENTS.md、docs/HANDOFF.md、docs/templates/TASK.md：任务卡、独立复核、PA_HANDOFF_V1 和四行交接规则。
- 不得改写 R1 原文、AC 条件或业务范围。

## 3. 基线与依赖

- 仓库：mimisecretflash-png/auction-site；GitHub repository ID 1489671123。
- 集成分支：dev。
- G1 文档 PR 的冻结基线：a8fe2eb4943fe8e578c43df5efc05ea8dd2ef4c3（原 S01 基线之后仅合并 #35/#36/#37 的 B2 规范及证据文档，未涉及本卡范围）。
- 本轮核对的 main：711d1a253caaa1e513192c04e88decd15c550d8c；不得以 main 代替 dev，也不得向 main 提交。
- S01 PR #31 已合并至 dev，merge SHA 为 ae1b1cf238da8c78c5c1e2f62922c6eeaa48d956；其 S01 静态设计范围和合并后技术回归已有证据。不得把静态原型称为业务系统。
- Owner 已明确：C1 高棉语母语审校延期到整个界面完成后，C1 当前保持 PENDING。C1 不是 S02 工程基础的依赖，不阻塞本 G1；C1 仍是 AC13/完整三语 UI 验收及最终发布门禁。本卡不执行、不代签、不降低 C1。
- 当前 dev 不存在 package.json、pnpm-workspace.yaml、pnpm-lock.yaml、Compose 文件或业务应用源码；不得假定工程骨架已存在。
- 现有 .github/workflows/pa-boot-gate.yml blob 004a1848a09c91a5f21f66705eed565d323fd07c 是受信启动门禁，使用固定 Node 22.22.1 和 scripts/boot/merge-gate.*；G2 不得修改或替换该 workflow。工程 CI 应单独新增工作流，且须在未来子卡白名单中列明。

## 4. G1 文档 PR 白名单

本 G1 PR 只允许：

1. 新增 docs/tasks/PA-TASK-003-S02-G1.md。
2. 修改 docs/TASKS.md：只更新 S02 行，并修正 S01/S02 当前状态说明。

不得修改、删除、重命名或格式化其他文件；不得修改 docs/R1-*、docs/REQUIREMENTS.md、docs/ACCEPTANCE.md、WORKFLOW.md、AGENTS.md、docs/HANDOFF.md、docs/templates/TASK.md、.github/workflows/pa-boot-gate.yml、scripts/boot/* 或任何业务源码。

G2 工程实现不在本 PR 白名单内。G2 必须在 G1 合并后另行冻结实现子卡；每张子卡必须列出精确文件路径（新增/修改/删除逐项区分），不得用本卡推定整个目录可写。

## 5. S02 后续实现范围（仅定义，不在本轮实施）

### 5.1 Monorepo 与运行时

目标结构严格沿用 R1：
- apps/web：Next.js 前后台壳。
- apps/server：Fastify REST/WebSocket 服务壳。
- apps/bot：后台 Worker 进程壳；保留用户授权 Worker 与隔离实验 Worker 的边界，不实现出价策略。
- packages/shared、packages/auction-core、packages/database、packages/simulation、packages/ui：仅建立必要工作区边界，不提前写业务规则、DDL 或 UI。

PostgreSQL 是唯一权威持久状态；Redis 兼容服务仅用于缓存/通知，不承载最终余额、出价时间或交易判定。首版不引入额外消息队列、微服务、服务器或同类替代框架。

### 5.2 版本选择策略（候选，不等于安装/锁定）

所有最终直接/传递依赖必须精确到补丁版本；packageManager、Node runtime、lockfile、OCI 镜像 digest 均需固定。禁止 latest 镜像标签、浮动依赖范围、无证据的升级和自动 audit fix。

- Node：R1 原候选为 Node 22，但官方发布表显示 22.x 已进入 Maintenance LTS，EOL 为 2027-04-30；24.x Maintenance LTS 至 2028-04-30；26.x Active LTS 至 2029-04-30。G2 优先验证 Node 26 的全栈兼容性，若 Next/Fastify/Playwright/Testcontainers 等任一关键工具未通过，则退至 Node 24；新项目不得默认继续用 Node 22，除非给出兼容证据并获 Owner 书面例外。此版本选择只属于 R1“兼容候选基线”的工程定档，不改变产品规格。
- pnpm：沿用 R1 的 10.x 主版本候选；截至 2026-12-13，10.34.10 是已发布的 10.x 补丁版本，发布说明包含 Windows cross-spawn 命令注入修复。G2 需再次核对官方发布和 Node 兼容后精确固定；不因 pnpm 12.27.0 更新而无理由升级主版本。
- TypeScript：沿用 R1 的 5.x 候选，精确固定兼容补丁；不擅自切换主版本。
- Web：Next.js 16（Active LTS）/ React 19、Tailwind 4、shadcn/ui 精选组件、next-intl 4；仅安装实际需要的组件。
- Server：Fastify 5、匹配版本的 @fastify/websocket、Zod 4、Pino。
- Persistence：Drizzle ORM；PostgreSQL 17.x。当前官方版本表列出 17.12，支持至 2029-11-08；G2 需重新核对当日最新安全补丁并固定镜像 digest，不自动跳到 PostgreSQL 18/19。
- Cache/notification：R1 尚未批准 Redis 许可证选择。Valkey 9.2.2 是可评估候选，官方 release 于 2026-12-09 发布并包含安全修复，仓库 COPYING 为 BSD 3-Clause；但必须先完成协议兼容、Node 客户端、镜像 digest、CVE 和许可证核查，并取得 Owner 对最终 Redis/Valkey 选择的明确批准。不得自行把候选写成已批准。
- Redis 官方许可证说明：Redis 7.2.x 及以前为 BSD-3-Clause；7.4 为 RSALv2/SSPLv1；Redis 8+ 为 RSALv2/SSPLv1/AGPLv3。不得因镜像标签或客户端包许可证推断服务端许可证；未批准的 RSAL/SSPL/AGPL 不得进入交付。
- 测试候选：Vitest、fast-check、Playwright、Testcontainers 按 S02 实际需要选用；k6 压测属于 S11，不得为本阶段提前扩充运行服务。

### 5.3 Compose 与网络边界

- 五个长期运行服务：web、server、bot、postgres、cache（最终 Redis/Valkey 类型待批准）。
- 可有一个一次性 migrate job；它不是第六个长期运行服务，必须幂等、串行、记录 schema version，且通过 service_completed_successfully 控制应用启动。S02 不创建账户、账本、券、商品、订单等业务 DDL。
- 只有 Web 可映射到宿主机回环地址，例如 127.0.0.1:3000:3000。Server、Bot、PostgreSQL、Cache 不得发布宿主机端口；Web 通过 Compose 内部服务名访问 Server，浏览器端走同源代理，不依赖 host.docker.internal。
- 数据库和 Cache 只在内部网络可达；健康依赖用 service_healthy，迁移任务用 service_completed_successfully。Compose 的依赖顺序不能只依赖“容器已启动”。
- PostgreSQL 使用命名持久卷；Cache 是否持久化须按 R1 缓存/通知语义明确配置。测试必须使用隔离 Compose project 和虚拟数据。
- .env.example 只放无效占位符；真实 .env 必须 gitignore；不提交密钥、个人资料、真实地址或支付凭据。
- 健康检查只返回最小状态，不泄漏环境变量、连接串、用户数据或异常堆栈。至少分别证明 Web/Server/Bot 进程健康、PostgreSQL ready、Cache PING 正常。
- 回滚以已验证的上一版 commit/image digest 和受控 revert PR 为准；不得使用 docker compose down -v、删除卷、清库或重置共享数据来制造通过。

### 5.4 供应链、许可证和 CI

- 产出 pnpm-lock.yaml，使用 pnpm install --frozen-lockfile；所有容器镜像固定 digest，并保存 image→digest 清单。
- 对源依赖及每个运行时镜像生成 CycloneDX 或 SPDX SBOM；同时保留直接/传递依赖许可证表（SPDX identifier、来源、归属、再分发义务）。
- 使用一个可复现工具链优先（候选 Trivy），同时检查依赖/镜像漏洞与许可证；禁止重复引入 Syft/Grype/Trivy 多套同类扫描器，除非有明确缺口证据。
- 阈值：未处置 Critical/High CVE 为失败；Medium 必须逐项记录版本、影响、缓解和责任人；运行时依赖许可证不得为未知/未判定；任何 AGPL/SSPL/RSAL 或其他需批准的限制性许可证均须先取得 Owner 明确批准。扫描结果、误报依据和例外必须留证。
- 新增独立 .github/workflows/s02-engineering.yml（仅在未来 G2 子卡批准后）；PR 到 dev 和 push dev 均执行 frozen install、lint、typecheck、unit tests、build、Compose config/build/health smoke、SBOM/license/CVE scan。所有 GitHub Actions 固定到完整 commit SHA，权限最小化；不得加 deploy/release/生产凭据步骤。
- 保留现有 PA Boot Gate 原样运行；不得以新 CI 取代或弱化它。

## 6. G2 实机前置（本轮只读检查结果）

2026-12-13 在授权 Windows 设备只读检查：
- Windows 11 Build 26300；Node v22.22.1；Corepack 0.34.6；npm 10.9.4；Git 2.53.0.windows.2；GitHub CLI 2.106.1；WSL 3.0.5，Ubuntu distro 当前为 Stopped。
- Docker Desktop 安装路径未发现，docker CLI 不存在；pnpm 命令不存在。
- C:\Users\jiang\AI-Workbench\auction-site 当前不存在；本轮未创建本地 clone。
- 因此本机尚不能执行 Compose 实测；这不阻塞远端 G1 文档复核，但在 G2 开始前必须建立干净 clone、安装/核验 Docker Engine + Compose、启用可用 Linux/WSL 环境，并通过 node/Corepack/pnpm 版本预检。不得在本 G1 PR 内安装 Docker、升级 Node 或修改用户环境。

## 7. 未来 G2 可执行验收命令与断言

以下是 G2 实施卡必须执行的命令模板；实际任务卡需将占位符替换为已批准的服务名、端口、版本和路径，并保存完整 stdout/stderr、环境、起止时间、退出码及产物 SHA256。

~~~powershell
git rev-parse HEAD
git status --porcelain=v1 --untracked-files=all
node --version
corepack pnpm --version
docker version
docker compose version
pnpm install --frozen-lockfile
pnpm -r lint
pnpm -r typecheck
pnpm -r test
pnpm -r build
docker compose config --quiet
docker compose up --build --wait --wait-timeout 180
docker compose ps --format json
curl.exe --fail --silent --show-error http://127.0.0.1:3000/healthz
docker compose exec -T postgres sh -lc 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
~~~

Cache 健康命令按最终获批服务执行：Valkey 使用 docker compose exec -T cache valkey-cli ping；Redis 使用对应官方 redis-cli ping。预期 PONG。五个长期运行服务必须 healthy；迁移 job 必须 exit 0。docker compose port web 3000 必须仅返回 127.0.0.1 绑定；PostgreSQL/Cache/Server/Bot 不得有宿主机 published port（通过 docker inspect 检查 HostConfig.PortBindings，不以端口恰好未占用代替证明）。

再执行隔离持久化/重启探针：在一次性 S02 测试表写入 marker，docker compose restart postgres 后 marker 仍存在；随后 docker compose down（不得加 -v）再 up --wait，marker 仍存在。回滚演练必须恢复上一版镜像 digest/配置，不删除卷、不清库。

SBOM/扫描命令模板：

~~~powershell
trivy fs --format cyclonedx --output artifacts/sbom/source.cdx.json .
trivy image --format cyclonedx --output artifacts/sbom/<service>.cdx.json <image>@sha256:<digest>
trivy sbom --scanners vuln,license --severity HIGH,CRITICAL --exit-code 1 artifacts/sbom/source.cdx.json
pnpm audit --audit-level high
~~~

每个运行时镜像都须生成并扫描 SBOM；上面的 source 命令不能代替 image SBOM。验收产物至少包括：lockfile、镜像 digest 清单、SPDX 许可证清单、source 与 image SBOM、CVE/许可证扫描报告、Compose config、5 服务健康状态、端口绑定断言、迁移 job 退出码、持久化/重启日志、CI run URL。无证据即 NOT_RUN。

## 8. 正例、负例、安全与非目标

- 正例：干净环境一键构建启动；依赖健康后才启动应用；迁移 job 幂等；重启和非破坏性回滚可复现；SBOM 和许可证/CVE 报告绑定同一 commit 与镜像 digest。
- 负例：缺 lockfile、浮动版本、:latest、镜像无 digest、未知许可证、未批准限制性许可证、Critical/High CVE、健康检查假绿、DB/Cache 暴露宿主机、Web 绑定 0.0.0.0、迁移失败仍启动应用、把缓存当账本、真实密钥入库，任一均失败。
- 本阶段禁止：账户/权限/RBAC 业务实现、虚拟券/余额/账本、商品/库存、竞拍状态机/出价/结算、自动出价策略、平台保底实验逻辑、订单/地址/支付/物流、UI 页面/正式三语翻译、外部支付或物流接入、真实资金/消费者数据、生产部署、生产凭据、额外服务器。
- C1 高棉语审校保持 PENDING；不得在 S02 以字体探测、机器翻译或模型输出代替母语审校。
- AC01 只能报告 S02 的“5 服务干净启动/健康”子项；登录/退出/权限拒绝未完成 S03 前仍为 NOT_RUN。AC02–AC18 不得由 S02 认领通过。

## 9. G1 文档 PR 的验收命令

在干净检出并绑定本卡基线后执行：

~~~powershell
git rev-parse HEAD
git ls-remote origin refs/heads/dev refs/heads/main
git status --porcelain=v1 --untracked-files=all
git diff --check a8fe2eb4943fe8e578c43df5efc05ea8dd2ef4c3...HEAD
git diff --name-status a8fe2eb4943fe8e578c43df5efc05ea8dd2ef4c3...HEAD
node --check scripts/boot/merge-gate.mjs
node --test scripts/boot/merge-gate.test.mjs
~~~

预期：远端 dev 起始基线为 a8fe2eb4943fe8e578c43df5efc05ea8dd2ef4c3；工作树干净；diff 仅有本卡列出的两个文件；git diff --check exit 0；启动门禁测试 86/86 pass；PR 同 HEAD 的 PA Boot Gate 必需检查 completed/success。Claude 必须独立读取同一 PR HEAD、核对需求/白名单/版本事实/命令和非目标，不得以作者说明代替复核。

## 10. 失败处理、回滚与完成条件

- 发现需求冲突、需要更改 R1、Redis/Valkey 许可证选择未获 Owner 批准、需要增加服务器/权限/生产资源，立即标记 blocked 并说明最小恢复条件；不得自行决策越界。
- G1 PR 失败时只修复本卡白名单内的文档；新 HEAD 必须由 Claude 重新按同版独立审核。不得强推、不得把旧 HEAD 审核沿用到新 HEAD。
- 文档 PR 合并前复核远端 dev 最新 SHA、PR head、必需检查和所有 review；合并后读回 dev 完整 40 位 SHA，并重跑本卡文档检查。失败使用 revert PR，不重置/强推 dev。
- G1 完成条件：Claude 同 HEAD 独立复核通过；G1 文档 PR 合入 dev；合并后 SHA/差异/CI 读回；Slack 四行交接已发送并读回。
- G1 完成后，G2 仍保持 NOT_RELEASED，须另行状态转换/授权及工程子卡冻结；本轮不自动启动 G2、不释放业务卡、不放行生产。

## 11. 当前责任与证据

- 任务定规/G1 作者：GPT。
- G1 文档独立复核：Claude（必须非作者、同一完整 HEAD）。
- G2 实施负责人：待 G1 合并后按工作流分配；本卡不启动实施。
- 独立技术审核、实机复验及合并后回归：GPT。
- CODING-MAX 免费模型只可提供脱敏文本候选；不得接收私有源码/密钥/个人信息，候选由 GPT 独立核验，不能签发通过。
- 当前状态：G1_CANDIDATE；代码实现、自测、独立实现复验、S02 Compose 实机、业务 AC 均 NOT_RUN。

## 12. 官方依据（2026-12-13 核对）

- Node.js release schedule: https://github.com/nodejs/Release/blob/main/README.md
- Node.js previous releases: https://nodejs.org/en/about/previous-releases
- pnpm 10.34.10 release: https://github.com/pnpm/pnpm/releases/tag/v10.34.10
- Next.js 16 upgrade/runtime requirements: https://nextjs.org/docs/app/guides/upgrading/version-16
- Next.js support policy: https://nextjs.org/support-policy
- Fastify 5 Node.js support: https://fastify.dev/docs/latest/Guides/Migration-Guide-V5/
- PostgreSQL versioning policy: https://www.postgresql.org/support/versioning/
- Redis license matrix: https://redis.io/legal/licenses/
- Valkey 9.2.2 release: https://github.com/valkey-io/valkey/releases/tag/9.2.2
- Valkey COPYING (BSD 3-Clause): https://github.com/valkey-io/valkey/blob/unstable/COPYING
- Docker Compose health/dependency ordering: https://docs.docker.com/compose/how-tos/startup-order/
- Trivy SBOM and license/vulnerability scanning: https://trivy.dev/docs/latest/guide/supply-chain/sbom/
