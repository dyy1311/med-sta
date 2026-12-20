# 参与 MedSta 开发

[English](CONTRIBUTING.en.md) · [架构图](docs/guide/figures/02-architecture.svg) · [代码导读](docs/guide/03-development.md)

## 复现本地检查

在仓库根目录，用 Python 3.12 和 Node.js 22 运行以下命令。浏览器测试会启动本机服务。默认使用模拟模型，无需配置模型密钥。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e "./backend[dev]"
(cd frontend && npm ci && npx playwright install chromium)
MEDSTA_REAL_LLM=0 bash scripts/ci.sh
```

如需指定端口，请看[开发入口](docs/guide/03-development.md)。只改报告导出时，可先跑以下测试。

```bash
(cd backend && python -m pytest tests/test_report_origin.py -q)
(cd frontend && npm test -- src/App.hydrate.test.tsx src/workspace/WorkspacePanel.test.tsx)
```

## 提交可复核的改动

1. 描述复现步骤、预期和实际结果。用最小合成表复现，避免提交真实记录、密钥、会话目录和运行日志。
2. 新增功能请说明使用场景和验收条件。修复问题时先写能复现的测试。统计工具要登记到注册表，同步中英文产品说明。
3. 提交前说明改动范围、验证命令、未测场景和旧数据兼容性。依赖变化需提交锁文件。发布时同步修改 Python 包、OpenAPI、前端包与锁文件根版本，并更新[变更记录](CHANGELOG.md)。

## 更新文档

行为变化时同步修改中英文 README 和相关指南。保留可编辑的 SVG [项目说明图](docs/guide/figures/01-workflow.svg)和架构图。按 README 的显示宽度打开两个语言版本，检查标签、箭头方向和链接。
