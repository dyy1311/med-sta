# MedSta 文档地图

[English](README.en.md) · [安装和启动](../../README.md) · [变更记录](../../CHANGELOG.md)

第一次使用时，先按[离线启动说明](../../README.md#a-离线启动)打开网页。新建会话，上传[合成样例](../../frontend/e2e/fixtures/cohort.csv)，按[操作示例](02-user-guide.md#4-两种模式实操)核对均值。

| 顺序 | 文档 | 可以回答的问题 |
|---|---|---|
| 01 | [项目说明](01-project.md) | 可以分析哪些表格？数据存放在哪里？哪些操作会请求模型？ |
| 02 | [使用指南](02-user-guide.md) | 如何选择方法、核对输出、切换表格、找回历史报告？ |
| 03 | [开发指南](03-development.md) | 方案由谁校验？如何跟踪工作流和复现浏览器测试？ |
| 04 | [工具与流程图解](04-visual-guide.md) | 哪些工具能串联？系统如何选择检验方法？导出的结果来自哪张表？ |

[图 01 · 分析流程](figures/01-workflow.svg)展示从导入到审阅的两条路径。[图 02 · 技术架构](figures/02-architecture.svg)展示工作台、后端、模型和存储的职责。

开发时可进一步查看[前端配置](../../frontend/README.md)和[贡献指南](../../CONTRIBUTING.md)。
