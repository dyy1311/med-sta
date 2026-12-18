# MedSta frontend

[中文](README.md)

React, TypeScript, and Vite. Install, start, and test from the repository [README](../README.en.md) (Chinese: [README.md](../README.md)). The other guides are in [docs/guide/](../docs/guide/README.en.md).

The dev server uses port 5173 and proxies API and WebSocket calls to `http://127.0.0.1:8000`. When the API is elsewhere, copy [`.env.example`](.env.example) to `frontend/.env` and set `MEDSTA_API`.

The launcher forwards `--port` to the development proxy. For example, `python main.py --port 9000` sends API and WebSocket requests to port 9000. An explicit `MEDSTA_API` setting overrides this default. The shell value takes precedence over `frontend/.env`.
