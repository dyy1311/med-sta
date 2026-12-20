# 开发指南

[English](./develop.en.md)

按架构图定位模块，再根据改动范围选择测试。

[![MedSta 逻辑架构](figures/architecture.svg)](figures/architecture.svg)

箭头表示下层提供的能力。用户操作顺序见[项目说明图](figures/overview.svg)。

## 模块职责

1. 模型选择方法和措辞。p 值、区间、显著性和列是否存在由宿主计算或校验。
2. 会话阶段由服务端状态机决定。前端只显示这个状态。
3. 有哪些工具、要什么参数、能画什么图，只登记在 `backend/src/medsta/stats/registry.py`。新增工具时，把工具名写进 [产品说明](./product-guide.md) 的中英文两份，否则文档测试会失败。

## 建议的阅读顺序

```text
后端：main.py → medsta/launcher.py → medsta/app.py → session/service.py
      → agents/discussion.py → stats/registry.py → pipeline/executor.py
前端：frontend/src/types.ts → App.tsx → chat/ → workspace/ → builder/
```

模型和服务的设置见 [README 的配置说明](../../README.md#配置)。测试默认使用模拟模型。

## 跑哪些检查

按照[贡献指南](../../CONTRIBUTING.md)安装开发依赖与 Chromium 后，在项目根目录运行完整检查。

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

## 验证统计示例

在项目根目录运行 `python scripts/smoke_baseline.py`，使用五组、每组 12 行的合成样例检查描述统计、组间比较和列联表分析。执行 `python scripts/derive_baseline_fixture.py` 可按固定公式重新生成该样例。样例仅用于测试。

## 嵌入应用和恢复报告

从 0.2.0 开始，用 `create_app(data_root=...)` 创建独立应用，通过 `app.state.service.manager` 访问该实例的会话。直接构造 `SessionService` 时用 `service.manager`。请移除对全局 `medsta.session.manager.manager` 的导入。外部 HTTP 客户端沿用现有接口。

每个实例使用独立目录。会话位于根目录下的会话编号子目录，工作链模板位于根目录下的 `templates/`。默认根 `data/sessions` 继续使用同级 `data/records` 保存工作流记录。根目录名称非 `sessions` 时，同级记录目录改为 `<根目录名>.records`，旧记录不会自动迁移。请避免不同实例的根目录和记录目录重叠。当前没有多进程共享写入协调。

## 报告历史接口

默认的 `GET /sessions/{sid}/workspace` 返回最新一轮 `report` 和按时间升序排列的全部 `previous_reports`。长会话可以采用与工作台相同的精简模式。

1. 加上 `?history=compact`。返回值保留最新报告，将 `previous_reports` 置空，并按数据集编号返回 `report_pages`。每表最多返回最近十轮的摘要，按从早到晚排列，排除会话最新轮。空键存放来源未知的旧报告。
2. 若有 `next_before`，请求 `GET /sessions/{sid}/reports?dataset_id={id}&before={next_before}&limit=10`。将返回的条目放到现有列表前面。游标排除指定轮次，新增报告时保持稳定。每页允许 1 至 50 条。旧报告来源未知时传空的数据集编号。
3. 用 `GET /sessions/{sid}/reports/{report_id}` 读取选中轮次。归档不可用或游标失效时返回 404，请刷新索引并检查文件。导出地址保持不变。
4. WebSocket 全量回放可发送 `{"type":"resume","last_seq":0,"history":"compact"}`。历史审阅事件带有 `summary_only: true`。步骤省略表格和计算明细，`result` 保留已有的 `multiplicity_warning`、`method_note`、`strategy` 和 `chart_error`。增量回放仍保持完整。工作区只合并晚于 `profile_seq` 的事件。

旧快照在下一次保存前每次启动都需要重建索引。新快照保存简短摘要。读取和导出明细仍依赖 `reports/` 中的文件。安装后端后，可在项目根运行 `python scripts/benchmark_history.py` 复测。

## 执行与中断

`session/manager.py` 管理会话阶段和当前表，`session/runs.py` 管理后台任务和工作流句柄。进入审阅时，后台计算可以结束，工作流继续等待交付或修正。中断后立即重跑时，旧任务只能释放自己持有的句柄。答疑会在发出进度消息前占用会话，防止两次追问同时开始。变更时运行 `backend/tests/test_realtime.py` 和 `backend/tests/test_tool_chain.py`。
