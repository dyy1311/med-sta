# 变更记录 / Changelog

## 0.3.0 · 2026-12-18

- **升级提示**　启动器默认只监听 `127.0.0.1`。原有局域网部署请配置访问控制并在启动命令中增加 `--lan`。
- 启动时优先使用已设置的环境变量，再读取项目配置。示例配置默认关闭模型请求。开发代理可读取 `frontend/.env`，也能跟随启动器的自定义端口。
- 使用可重复生成的合成样例验证统计流程。在项目根目录运行 `python scripts/smoke_baseline.py` 即可试用。
- 工作台按表分页查看报告。刷新时先载入摘要和会话末轮，选择旧轮次时再取明细。缺失归档可重试。旧客户端仍可请求完整历史。
- 切表后导出与所选轮次一致。历史审阅卡保留检验提醒和方法依据。补绘完成前无法清空产出。
- 修复中断后立即重跑时新执行句柄丢失、同时追问触发重复答疑的问题。手动工作链与模板执行跳过自动模型解读。
- 新增中英双语项目说明图和架构图，补齐历史评估和计划的英文版。[复测数据与升级说明](docs/reviews/v0.3.0-follow-up.md)

**English**

- **Upgrade**　The launcher now listens on `127.0.0.1` by default. For existing LAN deployments, configure access control and add `--lan` to the startup command.
- Startup honors existing environment variables before reading project settings. The example configuration disables model calls by default. The development proxy reads `frontend/.env` and supports custom launcher ports.
- Run `python scripts/smoke_baseline.py` from the repository root to check the statistical workflow with a reproducible synthetic sample.
- The workspace pages through runs by source table. Refresh loads summaries and the latest report. Selecting an older run fetches its details, with retry on failure. Existing clients retain full history by default.
- After switching tables, exports match the selected run. Archived review cards retain test warnings and method notes. The workspace rejects clear requests during chart updates.
- An immediate restart after interruption now preserves the new execution. Overlapping questions cannot start two answers. Manual chains and saved templates skip automatic model interpretation.
- Added project and architecture diagrams in both languages and English editions of earlier plans and reviews. See [measurements and upgrade notes](docs/reviews/v0.3.0-follow-up.en.md).

## 0.2.0 · 随 0.3.0 发布 / Included in 0.3.0

- 每个应用独立管理会话。嵌入调用请将全局 `medsta.session.manager.manager` 改为 `app.state.service.manager`。多个实例应使用不同的数据根目录。
- 新一轮结果生成时归档上一轮报告和执行方案。重启后可按原工作表选择「报告轮次」并导出。工作区按事件序号处理历史回放和清空操作。
- 手动装配、模板复用和跨轮次下载已纳入浏览器回归。结果表隐藏补绘版本字段。

**升级提示**　继续读取版本 1 快照。升级前未保存的轮次无法补回。备份时请保留完整数据目录，含各会话的 `reports/`。清空产出会删除历史归档。详见[本轮复核与架构图](docs/reviews/v0.2.0-follow-up.md)。

**English**　Applications now own their session managers. Replace the module singleton with `app.state.service.manager` and give each instance a distinct data root. Previous reports and plans survive restarts. Choose a run on the source table to export it. Replayed events respect the workspace snapshot. Browser tests cover manual chains, saved templates and downloads across runs. Result tables omit chart revision metadata.

**Upgrade**　Version 1 snapshots still load. Runs never saved before this upgrade cannot be recovered. Back up the entire data directory, including each session’s `reports/` folder. Clearing outputs deletes archived reports.

## 0.1.2 · 随 0.3.0 发布 / Included in 0.3.0

- 报告和审阅卡按原工作表归档。切表、重新执行同名图或重启后，导出仍使用对应的方案和工作表。导出单图时在临时目录重放此前的清洗和插补步骤。
- 追问已交付结果时会核对工作表。补绘只更新对应轮次的审阅卡，同名步骤也能丢弃已过期的解读。
- 同次方案校验共享列名和类型推断，每一步仍检查实际数据。修复列名迭代器在第二步耗尽的问题。
- 结果表过滤嵌套的图表与方法说明字段。移除无引用的前端依赖和模板文件，补充[贡献指南](CONTRIBUTING.md)。

**升级提示**　更新后重新安装开发依赖。快照仍为版本 1，新增报告的 `dataset_id` 与快照的 `report_plan`。重启后每个会话仅恢复最新报告。旧多表快照无法确定来源时仍可下载结果表，图表和完整报告需在原表上重新执行。旧单表快照缺少执行方案时无法重绘单图。同名图及各轮派生表会分开保存，清空产出前请先下载需要的结果。

**English**　Exports and review cards follow the dataset and plan that produced each report. Follow-up questions require the original table. Late interpretations from earlier runs are discarded. Repeated charts and derived tables keep separate files. Redrawing a chart from a legacy snapshot requires a saved execution plan. Image export replays earlier data transformations in a temporary directory. Plan validation infers column types once per call and supports one-shot iterators. Result tables omit nested metadata. See the new [contributing guide](CONTRIBUTING.en.md).

**Upgrade**　Reinstall development dependencies. Snapshot format 1 now includes an optional report dataset ID and execution plan. Only the latest report per session survives restart. Older multi-table snapshots with ambiguous origins still support saved table downloads. Rerun the original analysis for charts and full reports. Download results before clearing outputs.

## 0.1.1 · 随 0.3.0 发布 / Included in 0.3.0

- Excel 年份等非文本表头现在可以按显示的列名编辑。若解析后的两列转为文本后同名，上传会提示改名，当前工作区保持不变。
- 工作区与类型确认卡支持同一组七种类型。反复切换后缺失数按当前类型计算。无可用数值显示「—」，真实零均值显示 0.00。修复了布尔列计算分位数和日期空值计数问题。
- 重启遇到缺少数据文件或方案格式错误的会话时，保留磁盘原件并跳过整个会话。其他会话仍可正常加载。
- 刷新时按事件序号核对画像，旧版回放消息仍可查看。切换会话或数据集后，类型确认卡重新读取对应表的设置，未提交的选择不会带到另一张表。
- 补充清空产出、改型刷新与版本一致性测试。持续集成也检查 `release/**` 推送。

**升级提示**　无需迁移快照。若旧表存在歧义列名，请保留原件，在副本中改名后重新上传。若数据文件被移动，请还原到原路径并重启。清空产出前请先下载需保留的结果。

**English**　Excel headers now use the same text keys throughout the workspace. Both type editors offer seven types. Missing counts follow the selected type, and empty numeric summaries display a dash. Numeric summaries use 0 and 1 for booleans and exclude missing dates. Replayed events no longer replace a newer profile. Switching sessions resets unsubmitted type choices. The server skips incomplete sessions and keeps their files. CI also runs on release branches.

**Upgrade**　No snapshot migration is required. If two parsed headers have the same text, rename them in a copy and upload it again. Restore moved files to their original paths and restart. Download any results you need before clearing outputs.

## 0.1.0 · 初始公开版本 / Initial public release

提供本地表格导入、对话与手动工具链、统计计算、可视化、报告导出和会话恢复。参见[版本审查](docs/reviews/v0.1.0-review.md)。

Local table import, conversational and manual analysis, statistics, charts, report export and session recovery.
