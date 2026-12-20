# Glowtail 夜光灵蛇 发布说明

- 版本：0.1.0（与 `package.json` 的 `version` 一致）
- 产物：`dist/glowtail.zip`，由 `node scripts/package.mjs` 生成
- 压缩包内容：`index.html`、`styles.css`、`src/*.js`（引擎、界面、输入、关卡、存档、音效、动画）

## 运行方法

1. 解压 `glowtail.zip` 到任意目录。
2. 在该目录启动静态文件服务器，例如：
   ```sh
   python -m http.server 8000
   ```
3. 浏览器打开 `http://localhost:8000/index.html`。

无需安装依赖、无需构建步骤、无网络请求。

注意：部分浏览器直接以 `file://` 打开页面时会阻止 ES 模块加载，请使用上面的静态服务器方式运行。

## 打包方法

```sh
node scripts/package.mjs
```

生成 `dist/glowtail.zip`。
