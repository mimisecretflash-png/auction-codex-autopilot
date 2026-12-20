# 项目需求：Glowtail 夜光灵蛇（原创贪食蛇）

原创游戏，名字、画面、配色全部自创，不模仿任何现有游戏或品牌。
纯前端：一个 index.html + ES 模块（src/*.js）+ styles.css，无构建步骤，无第三方依赖，无网络请求。
单元测试用 Node 自带 `node --test`；浏览器测试用本机已有的 Edge/Chrome 无头模式。

## 冻结验收

tests/ 目录下的测试是冻结的验收断言，任何任务都不得修改、删除或绕过它们。
每张任务卡只需让它自己列出的测试文件通过，同时不得让已完成任务的测试变红。

## 十张任务卡（拆卡时必须保留这 10 个编号）

- S01 架构与测试框架：package.json（"type":"module"，scripts.test 为 `node --test tests/*.test.mjs`），src/ 目录，README.md 写清模块划分（须含“架构”二字）。测试 tests/s01.test.mjs。
- S02 核心游戏引擎：src/engine.js，纯函数、可注入随机种子。导出 createGame({cols,rows,seed})、step(state)、changeDirection(state,dir)、createRng(seed)。测试 tests/s02.test.mjs。
- S03 商业级 UI：index.html、styles.css、src/ui.js。深色夜光风格，画布 #board、分数 #score、最高分 #best、开始 #start-btn、暂停 #pause-btn、排行榜 #leaderboard，页面标题含 Glowtail，带 viewport meta（width=device-width），脚本加载完成后 document.body.dataset.ready = "1"。测试 tests/s03.test.mjs。
- S04 手机触控适配：src/input.js，导出 detectSwipe(start,end,threshold)、keyToDirection(key)，只改 src/input.js（ui.js 接入由 S03 负责）。测试 tests/s04.test.mjs。
- S05 难度、障碍物、道具：src/levels.js，导出 speedForLevel、levelForScore、createObstacles(level,cols,rows,seed)、POWERUPS；createGame 接受 obstacles，撞障碍物死亡。测试 tests/s05.test.mjs。
- S06 排行榜与存档：src/storage.js，导出 addScore(storage,name,score)、getLeaderboard(storage)、saveGame(storage,state)、loadGame(storage)，storage 兼容 localStorage 的 getItem/setItem。测试 tests/s06.test.mjs。
- S07 音效、动画、性能：src/audio.js 导出 createAudio(ctxFactory)（无 AudioContext 时静音降级），src/anim.js 导出 easeOutCubic(t)；引擎 10000 步在 1.5 秒内。测试 tests/s07.test.mjs。
- S08 浏览器自动化测试：真实无头浏览器加载 index.html 后 DOM 出现 data-ready="1"、#board 画布和分数 0。测试 tests/s08.test.mjs。
- S09 全量回归：全部测试一起通过，README 增加“测试”一节。测试 tests/s09.test.mjs。
- S10 打包交付：scripts/package.mjs 生成 dist/glowtail.zip（含 index.html、styles.css、src/engine.js），dist/RELEASE.md 写版本与运行方法。测试 tests/s10.test.mjs。
