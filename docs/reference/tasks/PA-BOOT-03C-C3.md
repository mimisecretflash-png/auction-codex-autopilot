# PA-BOOT-03C-C3 — 隔离单任务真实生命周期验收卡

状态：draft / NOT_RUN。仅 G1 任务卡候选；本 PR 仅新增本 Markdown，不实施验收标记、不释放业务。按现行 WORKFLOW.md、docs/HANDOFF.md、docs/ACCEPTANCE.md、PA-BOOT-03C.md C3、PA-BOOT-03C-C2.md §5/§8（含 §8.4）以及用户既有分工执行；不另建监听、服务器、数据库、验证器、队列、权限或预算。

## 1. 目标、依赖与角色

- 唯一目标：使用一个无业务风险的静态验收标记文件，实际跑通领取 → 实现 → 原生 CI → 非作者干净检出复跑 → 合并 dev → 同版回归 → 下一卡正式交接；不得以本任务卡合并、模拟事件或作者自测代替 C3。
- C2 隔离出口：PR25 独立 approved 评论 [7630482292](https://github.com/mimisecretflash-png/auction-site/pull/25#issuecomment-7630482292)，根确认 [7630872867](https://github.com/mimisecretflash-png/auction-site/pull/25#issuecomment-7630872867)，独立 dev 及补证 [7631131059](https://github.com/mimisecretflash-png/auction-site/pull/25#issuecomment-7631131059)，[C2 四行验收读回](https://angle-ewc2928.slack.com/archives/C0CNQ35N6JF/p1797015107014429)。C2 exit evidence SHA256 ea2c149234dd632cedeea75e436ce3364c0ff3ebf303935a1196f21ae721e870；9命令/46检查，独立 TAP 86/86；bootstrap CI 48845841049 与 dev push CI 48850738406 首次成功。B3/C1 限制仍为原隔离例外，不声称服务器强制保护或 live ALLOW。
- 冻结起点 main=dev=受信根 `711d1a253caaa1e513192c04e88decd15c550d8c`，仓库 ID 1489671123 / mimisecretflash-png/auction-site / private。G1 卡 PR 目标 dev，独立同版审核、正常 CI 和归档读回后，锁定实际卡 squash 后 dev 完整 SHA 为实施基线；不得预造该 SHA。main 必须保持受信根不变。任务分支 feat/PA-BOOT-03C-C3 从该实际 dev SHA 唯一建立，不覆盖、不强推。任何 ref、内容、身份、状态异常停派。
- GPT 冻结任务卡、实施与作者自测；Claude 按 §8 既有 App 非作者复核及合格实现 PR 的 expected-head squash 合并；GPT 做合并后回归及真实交接。纯文档 G1 由 Claude 独立审核后按现行纯文档归档规则由 GPT 合并。作者不得自审自合；不使用免费候选代替独立复跑。本卡仅一项静态数据，不另派外部模型或外发私有源码。

## 2. 精确范围和冻结验收

- 实施 PR 仅允许新增 `docs/evidence/PA-BOOT-03C-C3/receipt.json`，模式 100644，UTF-8/ASCII 无 BOM，单行 JSON 加一个 LF，总计 146 字节，固定 SHA256 `2d288d3c9ee297a693c6af06f3d5f1a027783f93dd40cd191f5960ad6ebe2103`，Git blob `d85f896889ac0e3b120a1fc96222376727a087ff`。精确内容（末尾一个 LF）：

```json
{"schema":"PA_C3_ISOLATED_FIXTURE_V1","repo_id":1489671123,"root":"711d1a253caaa1e513192c04e88decd15c550d8c","purpose":"isolated-lifecycle-test"}
```

- 此文件仅为测试输入，不是业务数据、实际验收签名或授权。禁止任何其他新增、删改、重命名、模式变化；禁止改卡、冻结四文件、R1、业务目录、UI、三语、资金、真实地址、依赖、密钥、生产、权限、预算及共享监听。不得用修改门禁获得通过。
- 受信四文件固定于上述根：workflow SHA256 cdf647f449f9dca2aa9b8750e919cab707e534e16061f7e1d97cf3b607cbf8bf；gate b27a26649344fe13120241d43282ded6e09403a32dcb9cd4ae3999c821fffc99；test 4ba6dfcecfad9aad62fdc88f5b28060b74394cb3bbd8b90fd7786790bd63722b；fixtures a473a9ffec08a3ad5adab79bb3ca90d43a494fa8dfda85af3500ebb0ff0f1700。workflow ID 450189868 / PA Boot Gate / boot-gate；固定 ubuntu-24.04、Node v22.22.1，gh 2.106.1。仅既有免费 CI；沿用已接受的当期零超额预算证据，遇计费/额度错误立即停止，不重试、不改预算。G1 文档 PR 的自动 CI 也必须成功，但不计作实现 PR CI。
- 作者及非作者分别在干净检出执行以下命令（真实环境、HEAD、起止、stdout/stderr、退出码均留证）；预期除明确负例外均 exit 0：

```text
node --version
gh --version
git rev-parse HEAD
git status --porcelain --untracked-files=all
git diff --name-status <实际实施base> <实际实施HEAD>
git diff --check <实际实施base> <实际实施HEAD>
git ls-tree <实际实施HEAD> docs/evidence/PA-BOOT-03C-C3/receipt.json
node -e "const a=require('node:assert/strict'),f=require('node:fs'),c=require('node:crypto');const b=f.readFileSync('docs/evidence/PA-BOOT-03C-C3/receipt.json');a.equal(b.length,146);a.equal(c.createHash('sha256').update(b).digest('hex'),'2d288d3c9ee297a693c6af06f3d5f1a027783f93dd40cd191f5960ad6ebe2103');const x=JSON.parse(b);a.equal(x.repo_id,1489671123);a.equal(x.root,'711d1a253caaa1e513192c04e88decd15c550d8c');console.log('C3_MARKER_PASS')"
node --check scripts/boot/merge-gate.mjs
node --test scripts/boot/merge-gate.test.mjs
```

- 实施差异必须仅 A + 指定路径；ls-tree 100644 blob 与固定值一致，工作区前后干净，marker 输出 C3_MARKER_PASS，冻结 gate 测试 86/86，核全部 46 检查的对应证据。标记字节篡改的负例仅在独立临时目录对副本计算哈希，必须不等于固定值，不修改真实检出或远端。既有冻结夹具覆盖缺失/失败/取消/跳过检查、错误 HEAD、越界、重复/过期/跨仓/角色、两次失败、不明回执、限流与 fake live；保存真实 TAP 并按 C2 已验映射逐项索引。live 仍 DENY；不为测试发送非法远端写入、虚假 CI 或无意义评论。

## 3. G1–G5 实际流转与出口

1. G1：本卡 PR 仅一文件新增，Claude 独立审核准确目标、白名单、命令、基线、角色及出口；同 HEAD 正常 CI 成功且无条件 approved 后，GPT 按现行纯文档归档规则以 expected-head squash 合并 dev，读回父/树/实际卡 blob 和 main 未变。归档前不领取实现。记录实际 dev 实施基线以及卡 SHA。
2. G2：以既有 GitHub App 与正式 PA_HANDOFF_V1 顶层评论记录一次合法领取，绑定 repo/task/PR/完整 HEAD、base/角色/事件；单时刻唯一打开任务 PR、已有去重实际读回；不能用 Slack 或普通协调评论当正式事件。GPT 实现仅上述标记，作者干净检出实测后发一次 ready-for-review，交 Claude。不得人为制造重复评论；复用既有隔离事件证据与本任务真实交接。
3. G3/G4：Claude 独立干净检出同 HEAD，核 base=实际 dev 基线、main=受信根、原四文件 hash、全部命令及正负例、角色/App、CI run/job/workflow/实际 checkout HEAD；必须有同 HEAD 的真实 pull_request CI 成功及非作者无条件 approved。缺一即停；如需修复仅在同一 PR 新 HEAD 增量复验；两次失败或不明回执停止，不重派、不盲重试。
4. G5：Claude 非作者在真实同头 approved、CI、独立真跑、唯一 PR、mergeable、main/dev 预期基线都满足时，按既有 dev 合并授权以 squash 并带 expected HEAD 执行一次。合并后读回 merged、merge SHA、单父为实施 base、树与受审 HEAD 一致、标记及受信文件哈希、main 未变。GPT 在实际合并后的 dev 干净检出运行上述 marker、node check/test、diff check 与关联回归，核正常 dev push CI 同合并 SHA 成功、非作者回执和真实交接读回。
5. 出口：真实完成以上全部且四行读回，才判 C3 的本单卡生命周期 done；用既有正式协议向 GPT 交接下一张实际依赖卡的 G1 冻结，验证不重复、不跳级。下一卡目标只能按 R1/S01、S02 的实际依赖和现行任务表核定；依赖未满足时记录 BLOCKED，不虚构下一卡或提前释放业务。C3 全出口（含实际下一卡交接）核齐前不发布业务 ready-for-dev。不宣称服务器强制保护、生产可用或无人值守全能力通过。

失败/回滚：候选未合并则保留或关闭隔离 PR，不删分支、不强推；已合并且回归失败则停派，另按受审 revert PR 恢复 dev 已知基线，不动 main 和其他项目。所有阶段保留 GitHub 实际回执、原始日志/退出码、证据哈希及 Slack 四行读回；不明写入先只读核实，不自动重发。

当前下一棒：Claude 仅独立审本 G1 文档，不实施标记、不合并本卡、不放行业务。实际 PR/HEAD/CI、G1 合并 SHA、后续代码 PR、作者/非作者报告、回归及下一卡真实回执待运行记录。
