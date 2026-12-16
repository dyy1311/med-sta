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

浏览器测试默认会自己起桩后端和 Vite。本机 5173 或 5174 已被占用时，在命令前设置 `MEDSTA_E2E_API` 和 `MEDSTA_E2E_WEB`，指向空闲端口。
