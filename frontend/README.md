# MedSta 前端

[English](README.en.md)

React、TypeScript 与 Vite。安装、启动和测试见仓库根目录的 [README](../README.md)（英文：[README.en.md](../README.en.md)）。其余说明在 [docs/guide/](../docs/guide/README.md)。

开发服务器默认使用 5173 端口，并把页面发起的接口与 WebSocket 代理到 `http://127.0.0.1:8000`。后端在别的地址时，按 [`frontend/.env.example`](.env.example) 复制为 `frontend/.env`，填写 `MEDSTA_API`。

开发代理会跟随启动器的 `--port` 参数。例如，运行 `python main.py --port 9000` 时，API 和 WebSocket 请求都转发到 9000 端口。如需指定其他地址，优先使用环境变量 `MEDSTA_API`，其次读取 `frontend/.env` 中的同名配置。

安装 Chromium 后，在本目录运行 `npm run test:e2e`。脚本先构建生产资源，再验证 Vite 代理和 FastAPI 单端口页面。浏览器测试使用临时会话和合成表格。
