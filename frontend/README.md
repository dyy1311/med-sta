# MedSta 前端

[English](README.en.md)

React、TypeScript 与 Vite。安装、启动和测试见仓库根目录的 [README](../README.md)（英文：[README.en.md](../README.en.md)）。其余说明在 [docs/guide/](../docs/guide/README.md)。

开发服务器默认使用 5173 端口，并把页面发起的接口与 WebSocket 代理到 `http://localhost:8000`。后端在别的地址时，按 [`frontend/.env.example`](.env.example) 复制为 `frontend/.env`，填写 `MEDSTA_API`。
