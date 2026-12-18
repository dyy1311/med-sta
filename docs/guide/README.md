# 文档地图

[English](./README.en.md)

本目录是公开发布的指导文档。先读和你要做的事对应的那一栏。每份都有中文和英文。仓库根目录的 README 仍是打开项目时的第一页，里面有安装步骤和配置填法。

## 指导文档

| 你要做的事 | 中文 | English |
|---|---|---|
| 安装、启动、把配置文件填对 | [README](../../README.md) | [README.en.md](../../README.en.md) |
| 知道产品能做什么、一次分析怎么走 | [产品说明](./product-guide.md) | [product-guide.en.md](./product-guide.en.md) |
| 看清定位和改代码时不能打破的事实 | [项目画像](./project-profile.md) | [project-profile.en.md](./project-profile.en.md) |
| 找到该改的文件并跑测试 | [开发入口](./develop.md) | [develop.en.md](./develop.en.md) |
| 写功能规格、看目录怎么流转 | [规格说明](./spec.md) | [spec.en.md](./spec.en.md) |
| 只改前端、或让页面连到别的后端 | [前端说明](../../frontend/README.md) | [frontend/README.en.md](../../frontend/README.en.md) |

配置只有两份样例，填法写在 README 的「配置怎么填」：

- 项目根目录 [`.env.example`](../../.env.example) → 复制为 `.env`
- [`frontend/.env.example`](../../frontend/.env.example) → 只在后端地址不是 `http://localhost:8000` 时复制为 `frontend/.env`

## 图解与发布记录

- 从[项目说明图](figures/overview.svg)了解两条分析路径，从[技术架构图](figures/architecture.svg)了解模块职责。
- 查阅 [0.3.0 复核报告](../reviews/v0.3.0-follow-up.md)和[实施计划](../superpowers/plans/2026-12-18-v030.md)，了解当前测量结果和使用边界。
- 历史资料包括 [0.2.0 复核](../reviews/v0.2.0-follow-up.md)、[0.1.2 复核](../reviews/v0.1.2-follow-up.md)、[原始审查](../reviews/v0.1.0-review.md)及其[架构图](../reviews/v0.1.0-architecture.md)和[工具特征表](../reviews/v0.1.0-tools.csv)。

## 不在这个公开发布里的材料

下面这些只留在维护者的电脑上：

- 《医学统计学》第 8 版全文、一份临床基线表、两份方法学整理稿
- 早期内部架构草图、方法口径底稿、教学手册、历史设计记录、时间线和内部评估记录
- 已经完成或废弃的历史 spec、内部待办

更早的 Git 历史里可能仍有副本。这一版没有改写历史。对外说明以本目录和仓库根目录的 README 为准。统计规则以代码里的工具注册表和 [产品说明](./product-guide.md) 为准。
