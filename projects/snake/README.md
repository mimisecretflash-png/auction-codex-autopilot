# Glowtail 夜光灵蛇

原创纯前端贪食蛇。一个 `index.html`、`styles.css` 与 ES 模块 `src/*.js`，无构建步骤、无第三方依赖、无网络请求。

## 架构

### 模块划分

| 路径 | 职责 | 依赖 |
| --- | --- | --- |
| `index.html` | 页面骨架与画布、分数、按钮、排行榜等 DOM 节点 | `styles.css`、`src/ui.js` |
| `styles.css` | 深色夜光视觉样式 | — |
| `src/engine.js` | 核心游戏引擎：纯函数，可注入随机种子（`createGame`、`step`、`changeDirection`、`createRng`） | 无 |
| `src/ui.js` | 界面层：读取引擎状态并绘制画布，绑定按钮与键盘事件 | `engine.js` 及下列模块 |
| `src/input.js` | 输入转换：滑动手势判定、按键到方向的映射 | 无 |
| `src/levels.js` | 难度、障碍物生成、道具定义 | 无 |
| `src/storage.js` | 排行榜与存档，兼容 `localStorage` 的 `getItem`/`setItem` | 无 |
| `src/audio.js` | 音效，无 `AudioContext` 时静音降级 | 无 |
| `src/anim.js` | 动画缓动函数 | 无 |

### 分层原则

- **引擎层**（`engine.js`、`levels.js`）只包含纯逻辑，不访问 DOM、时间或存储，便于单元测试。
- **能力层**（`input.js`、`storage.js`、`audio.js`、`anim.js`）各自独立，通过参数注入依赖（如 storage、AudioContext 工厂）。
- **界面层**（`ui.js` 与 `index.html`）是唯一接触 DOM 的部分，负责组合上述模块。

### 依赖方向

```
index.html -> styles.css
index.html -> src/ui.js -> src/engine.js, src/levels.js, src/input.js,
                           src/storage.js, src/audio.js, src/anim.js
```

下层模块不反向依赖界面层。

## 运行

直接用浏览器打开 `index.html`，或在项目目录启动任意静态文件服务器。

## 测试

```sh
npm test
```

等价于 `node --test tests/*.test.mjs`。测试文件位于 `tests/`，为冻结验收断言，不得修改。
