# 变更记录 / Changelog

## 0.1.1 · 未发布 / Unreleased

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
