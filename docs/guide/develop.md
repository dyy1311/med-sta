# 开发入口

[English](./develop.en.md)

这份说明回答两件事：从哪几个文件读起，怎样证明改对了。

## 三条已经写进代码的规则

1. 模型选择方法和措辞。p 值、区间、显著性和列是否存在由宿主计算或校验。
2. 会话阶段由服务端状态机决定。前端只显示这个状态。
3. 有哪些工具、要什么参数、能画什么图，只登记在 `backend/src/medsta/stats/registry.py`。新增工具时，把工具名写进 [产品说明](./product-guide.md) 的中英文两份，否则文档测试会失败。

## 建议的阅读顺序

```text
后端：main.py → medsta/launcher.py → medsta/app.py → session/service.py
      → agents/discussion.py → stats/registry.py → pipeline/executor.py
前端：frontend/src/types.ts → App.tsx → chat/ → workspace/ → builder/
```

配置文件怎么填，见 [README](../../README.md) 的「配置怎么填」。测试默认不读 `.env`。

## 跑哪些检查

在名为 `Sta` 的 mamba 环境里，或在 README 写的虚拟环境里安装 `backend[dev]` 之后：

```bash
bash scripts/ci.sh
```

这与 GitHub Actions 相同：后端 ruff、mypy、pytest，前端 lint、构建、单元测试，以及浏览器全流程。

只要快速看后端时：

```bash
cd backend && python -m ruff check src tests && python -m mypy src/medsta && python -m pytest
```

真实模型冒烟不在这套检查里。需要时单独运行，并事先配好根目录 `.env`：

```bash
cd backend && MEDSTA_REAL_LLM=1 python -m pytest tests/test_real_llm_smoke.py -q
```

首次运行浏览器测试前，在已执行过 `npm ci` 的前端目录安装 Chromium。浏览器测试会启动桩后端和 Vite，默认端口分别为 8021 和 5174。若端口被占用，可用完整地址指定空闲端口。

```bash
(cd frontend && npx playwright install chromium)
MEDSTA_E2E_API=http://127.0.0.1:8022 MEDSTA_E2E_WEB=http://127.0.0.1:5175 bash scripts/ci.sh
```

## 嵌入应用和恢复报告

从 0.2.0 开始，用 `create_app(data_root=...)` 创建独立应用，通过 `app.state.service.manager` 访问该实例的会话。直接构造 `SessionService` 时用 `service.manager`。请移除对全局 `medsta.session.manager.manager` 的导入。外部 HTTP 客户端沿用现有接口。

每个实例使用独立目录。会话位于根目录下的会话编号子目录，工作链模板位于根目录下的 `templates/`。默认根 `data/sessions` 继续使用同级 `data/records` 保存工作流记录。根目录名称非 `sessions` 时，同级记录目录改为 `<根目录名>.records`，旧记录不会自动迁移。请避免不同实例的根目录和记录目录重叠。当前没有多进程共享写入协调。

`GET /sessions/{session_id}/workspace` 的 `previous_reports` 按时间从早到晚排列，末轮仍在 `report`。客户端收到完整历史后，只合并晚于 `profile_seq` 的工作区事件。缺少历史字段的旧服务端仍依赖回放。见[架构与测试矩阵](../reviews/v0.2.0-follow-up.md)。
