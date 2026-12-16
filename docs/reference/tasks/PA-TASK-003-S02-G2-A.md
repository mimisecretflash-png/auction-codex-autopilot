# PA-TASK-003-A — S02 G2-A 工程环境与供应链前置证据

状态：draft / G2_NOT_RELEASED / NOT_RUN。本卡先冻结单点交付：一份可复核的工程环境与供应链选择证据包。卡文档审核合并不等于 G2 实施、环境安装、许可证例外、正式业务或生产授权。未满足前置不得 ready-for-dev。

## 1. 唯一目标、依赖和边界

- 来源：已归档 PA-TASK-003-S02-G1.md §3、§5.1–5.4、§6–10；R1-SPEC-03 第12章；R1-SPEC-04 第18/19章 S02、AC01；WORKFLOW.md、AGENTS.md、docs/HANDOFF.md 和任务模板。
- 仓库 ID 1489671123，mimisecretflash-png/auction-site，集成 dev。卡文档基线 471900f3a9b2f7f51e7ca621648bc10e60712a1a，G1 PR #34 已合并，Claude #7677821281 同头独立通过，PR CI 49146758364 / dev CI 49147131878 均8/8；独立 86/86。G1 blob f8a3395c6ac6230b8f55467f99e2134bcad0b368。S01 #31 的历史证据与 C1 PENDING 不变。
- 当前仓库根目录仅 .github、docs、scripts、AGENTS.md、README.md、WORKFLOW.md；没有工程 package.json/lockfile/Compose/应用源码。G2-A 不建立业务骨架，不宣称完成 AC01。目标是先证实可复现工具链、缓存方案、隔离运行环境和供应链证据采集能力，避免后续实施返工。
- 卡文档归档后，实施证据 PR 必须以当时完整 dev SHA 为起点，记录卡的合并 SHA/blob，独立检出；禁止强推、直接写 dev。唯一工作卡/PR、既有门禁与释放顺序不变。B2/#36 部署、B3 与正式队列均不因本卡放行。

## 2. 本轮实际只读证据及待解条件

2026-12-14 ICT，Windows 本地 DC PID25712 exit0：Build 26300；Node v22.22.1；Corepack 0.34.6；npm 10.9.4；Git 2.53.0.windows.2；gh 2.106.1；WSL Ubuntu Stopped/2，list exit0；docker/pnpm/trivy 命令均缺失，Docker Desktop 安装路径不存在；%USERPROFILE%\AI-Workbench\auction-site 不存在；C盘可用391.3GiB，RAM15.3GiB；本地 TCP 3000 端口已有1个监听。此结果仅为本轮读取，不能证明 Linux 内部工具不存在、隔离能力或完整资源性能。

- 环境首选复用现有合法、已验证的隔离 Docker Engine + Compose；目前未发现可用实例。官方 Docker Engine Ubuntu / Compose plugin 为开源候选，Docker Desktop 仅在适用免费许可、无冲突、无额外权限/账号变更并获适用环境授权时考虑，不擅自切换既有 Ubuntu、系统 Node、PATH、WSL 配置、虚拟化、Docker socket 权限或共享服务。Docker Desktop 与 WSL 内直接安装 Engine 的冲突须先只读核验；不卸载任何现有组件。不另建服务器。缺隔离或必要权限即 BLOCKED；本卡不授权安装、创建新 distro、提权或改变系统信任。
- TCP 3000 目前占用：保留原服务，不终止、不改端口、不占用其他项目；后续若需独立测试，先核空闲回环端口，并按 G1 明确冻结具体测试端口与 Compose project（不得替换业务默认口径或公开绑定）。本卡不启动 Compose。
- Valkey 优先作为 Redis 兼容缓存候选（官方项目 BSD-3-Clause，官方迁移文档说明兼容边界）；最终选择必须通过客户端/协议、版本发布、镜像摘要、所有再分发义务、CVE 实测，及 R1/G1 所要求的 Owner 选择记录。未批准不使用 Redis/Valkey 作为正式交付。无具体版本/镜像实测，不写成已锁定。
- 供应链候选版本继承 G1；本轮不盲定最新补丁：Node 26 优先兼容验证、失败退 Node24；pnpm 10、TS5、Next16/React19/Tailwind4/next-intl4、Fastify5 及对应 WS、Zod4/Pino、Drizzle、PostgreSQL17、缓存待选。具体 patch、依赖 LICENSE、下载包 SHA/integrity、OCI digest、CVE 数据库时间均须实际读回。Node22 仅保留原启动门禁使用，不替换共享版本。

## 3. 单点交付、精确文件白名单

本规范 PR：只新增 docs/tasks/PA-TASK-003-S02-G2-A.md（本文件），只修改 docs/TASKS.md 中 S02 状态及 G1 归档说明。

未来 G2-A 实施证据 PR：只新增 docs/evidence/PA-TASK-003-S02/G2-A-ENVIRONMENT.md（一份证据与候选选择表，关联本地真实日志/哈希）。不得在同 PR 改本卡、任务表、其他卡、R1、受信门禁、CI、应用源码、package.json、lockfile、Dockerfile 或 Compose。任何新增安装脚本、配置或环境变更，若必要须先单独确定精确路径、工具来源/版本、隔离方式、非生产权限及实际授权，不能用本证据卡直接扩权。实施证据只读核验与临时探针限已授权专用目录/环境；不上传凭据、私有源码、宿主机账号资料、真实个人或消费者数据。CODING-MAX 只安排互不冲突的公开依赖许可证/兼容性资料候选；按实时免费资格和已有授权派发，仅脱敏公开输入，结果须人工智能独立核实，不能替代真实测试。未派发如实记录。

## 4. 验收合同（待执行，所有必需项缺一不可）

A. 固定实际隔离环境。记录 OS/架构、CPU/RAM/可用磁盘、Node/pnpm/Corepack、Docker server/client/Compose、Trivy 版本及实际安装来源、许可证和完整版本。核独立执行目录、当前用户、专用容器 context、无需生产/共享凭据、不共享业务卷/宿主敏感挂载，保留已运行项目不动。不具备则只提交 BLOCKED 证据，不执行 B/C 中的写入或下载。独立环境须在启动后用合法探针证明真实 Docker server；只显示客户端版本不算通过。
B. 固定精确候选矩阵及证据。对 G1 所列实际使用的顶层依赖逐项保存 npm 官方 registry metadata（version、engines、peerDependencies、license、dist.integrity、dist.tarball），发行标签与源码 LICENSE、再分发要求；用临时隔离目录的实际冻结安装和最小兼容探针证明 Node 26 或 Node 24 与 Next/Fastify/WS/Playwright/Testcontainers 等适用组合兼容。真实锁定传递依赖需在后续骨架卡产出并复验；本卡仅提交候选探针的本地 lockfile/hash，不冒充最终生产 lockfile。不得安装无用包、盲用 latest、降级安全阈值或自动 audit fix。外部下载/费用/敏感安装遵守现有门禁。
C. Cache/PostgreSQL 及供应链证明。在授权专用环境固定官方精确 tag 对应平台镜像 manifest digest，再按 digest 运行非生产临时探针；cache PING、SET/GET、TTL、DEL、发布订阅及断线重连/超时失败均用拟定精确 Node 客户端实际断言，且只使用虚构 key/channel。不得测试真实交易。PostgreSQL pg_isready 与独立测试表 marker 持久性、镜像回滚方式须能实际验证。镜像须无对外 published port；不删除卷或清库。记录每个候选镜像 digest/平台与 SBOM、扫描报告、许可结论；Critical/High 未处置即 FAIL，Medium 逐项记录；未知/限制性许可证按 G1 拒绝或待 Owner 选择。Valkey/Redis 最终决策记录缺失则 BLOCKED，不签发 ready-for-dev。此探针不是正式五服务 Compose，也不是 AC01。
D. 受信门禁及回归：PA Boot Gate workflow blob 004a1848a09c91a5f21f66705eed565d323fd07c，scripts/boot/* 不改；固定 Node22.22.1 原门禁独立运行。核 S01 静态原型、三语和 C1 状态不变；路径无交叉不重跑720个无关浏览器项。原工作流同 HEAD Claude 作者自测/GPT 非作者实际独立复验；纯文档卡由 Claude 非作者同头审核。

## 5. 可执行验收命令与断言

以下在已获授权的干净专用 Windows 检出/隔离环境执行，所有命令记录实际 cwd、版本、起止、输出及退出码。环境缺失时仅运行对应只读检查，不尝试安装或绕权限。

~~~powershell
git rev-parse HEAD
git status --porcelain=v1 --untracked-files=all
git ls-remote origin refs/heads/dev refs/heads/main
Get-Command node,corepack,pnpm,docker,trivy -ErrorAction SilentlyContinue
wsl --list --verbose
Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue
node --version
corepack --version
pnpm --version
docker version
docker compose version
docker context show
trivy --version
& 'C:\Program Files\nodejs\node.exe' --check scripts/boot/merge-gate.mjs
& 'C:\Program Files\nodejs\node.exe' --test scripts/boot/merge-gate.test.mjs
~~~

预期：实际 runtime/server/Compose/扫描器均可用，固定版本及来源有证据，原门禁 exit0、86/86。端口占用报告不是失败，擅自占用才失败。后续已授权隔离探针中的命令须先填入精确候选和已核验 digest，再执行；下列变量不是默认值、也不是运行授权：

~~~powershell
npm view "$Package@$ExactVersion" version engines peerDependencies license dist.integrity dist.tarball --json
docker buildx imagetools inspect "$Image@$Digest"
docker image inspect "$Image@$Digest" --format '{{json .RepoDigests}}'
trivy image --format cyclonedx --output "$EvidenceDir/image.cdx.json" "$Image@$Digest"
trivy image --scanners vuln,license --severity HIGH,CRITICAL --exit-code 1 "$Image@$Digest"
trivy fs --format cyclonedx --output "$EvidenceDir/source.cdx.json" "$ProbeDir"
trivy fs --scanners vuln,license --severity HIGH,CRITICAL --exit-code 1 "$ProbeDir"
~~~

预期：exact version/integrity/digest 一致；实际 probe lockfile frozen install、兼容断言、镜像和 SBOM 检查全部 exit0；许可还需完整 LICENSE/SPDX 人工智能独立核对，不能只依赖 severity 过滤。实施前将精确探针启动命令、端口/容器名、依赖值、断言、清理/保留路径列入证据计划并经同版审核；未固定不执行。此卡不授权生成新的测试执行器。实施证据文档必须列每一项 PASS/FAIL/BLOCKED/NOT_RUN、命令/退出码、完整 SHA256、日志位置、真实失败原因、许可决策来源，不用计划或静态元数据冒充真实运行。环境变化重核而非盲重试。

## 6. 后续队列、责任与停止规则

当前仅本卡候选。待 G2-A 实际闭环后，再按已验环境和版本定档顺序冻结 G2-B（工作区与锁文件）、G2-C（五服务壳及迁移/Compose）、G2-D（供应链 CI/实机验收）；具体子卡路径、依赖、断言均须另行逐卡冻结，不提前领取、不把候选顺序当授权。G2-C 不能提前业务 DDL、UI 或出价代码；G2-D 只认实际5服务健康等 S02 AC01子项。C1/AC13 留待原时点。

卡作者 GPT；下一棒 Claude 仅同头审本卡及状态表，核实 PID25712 环境证据、目标/精确白名单、原G1/R1与门禁。未来 G2-A 执行者 Claude（合法范围内），GPT 独立真实复验与合并后回归；当前无实施放行。卡归档、前置依赖、环境授权、缓存选择以及现行启动门禁按适用阶段核实；未满足不派发实现。不安装、不提权、不新增服务、不触生产、不放行 B3/#36、不清数据。失败只修白名单，连续两次独立不通过熔断；回滚使用独立受审 revert PR，保留本地隔离证据，禁止删除卷/共享文件。正式四行 Slack/GitHub 交接读回后才标闭环。

## 7. 官方参考（用于方案取证，不代表通过）

- Docker Windows 安装、WSL 冲突说明：https://docs.docker.com/desktop/setup/install/windows-install/ 、https://docs.docker.com/desktop/features/wsl/
- Docker Engine Ubuntu、Compose plugin：https://docs.docker.com/engine/install/ubuntu/ 、https://docs.docker.com/compose/install/linux/
- Valkey 项目许可证与迁移兼容：https://github.com/valkey-io/valkey 、https://valkey.io/topics/migration/
- 其他依赖、镜像与安全来源沿用 G1 §12，最终选型需重新核实固定版本的真实官方资料。