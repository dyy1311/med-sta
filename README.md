# MedSta

[![CI](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml/badge.svg)](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml)

MedSta 是一个在本机运行的数据分析网页。上传一份表格并说明分析意图后，模型把意图整理成可审阅的方案。你确认方案后，统计量、表格和图形由代码计算；中文解读只根据这些已经算出的结果来写。同一份数据和同一份方案，得到相同的数值。

使用者是懂数据与统计概念，并希望把选择方法、计算、作图和解读放在一次协作里完成的科研人员、分析师和学生。一次处理一份数据集，覆盖描述与质检、组间比较、分类资料、相关与回归、时间序列、生存分析、缺失插补，以及去重、筛选、标准化等清洗。完整名单以 [产品说明](docs/product-guide.md) 和 [架构文档附录](docs/architecture.md) 为准，二者与代码里的工具注册表保持一致。

当前不做这些事：把多份数据联结后再建模、训练深度学习模型、接入外部数据库、把结果当作确证性试验的主分析。方案里可以写下估计目标，系统不能替你完成事前注册或方案冻结。竞争风险、完整多重插补等方法尚未实现，产品说明里标为计划中。

## 一次分析怎么走完

1. 上传 CSV 或 Excel。单文件不超过 50MB。行数默认不超过 20 万，可用环境变量 `MEDSTA_MAX_ROWS` 调整。已绑定数据的会话再次上传时，可以选择加入当前工作区或新建会话。
2. 核对每一列的类型。需要时可以查看列类型建议，再逐列或全部采纳。
3. 用对话描述分析意图。模型整理出方案，写明方法、所用的列和依据。程序按已登记的统计工具校验这份方案，拒绝未登记的方法和不合法的参数。
4. 确认方案、图形和显著性水准。
5. 统计程序逐步执行。工作区给出统计表、图形和中文解读。某一步失败时，这一步的结果仍会留下。你可以改参数后重跑这一步，也可以让模型只重写这一步。
6. 交付之后，可以针对已有结果继续提问，也可以提出修正，回到讨论后再执行。

另一条路径由你自己装配：在「工具装配」里串起清洗和分析步骤。校验通过后直接执行，不调用模型。这条链可以存成模板，供以后复用。

## 在本机运行

需要 Python 3.10 或更高版本（持续集成使用 3.12），以及 Node.js 22。

```bash
git clone https://github.com/dyy1311/med-sta.git
cd med-sta

python3 -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate

python -m pip install -e "./backend"
cd frontend && npm ci && cd ..

cp .env.example .env
```

编辑项目根目录的 `.env`，填入 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`。这三个变量指向任意 OpenAI 兼容接口，例如 GLM、DeepSeek、vLLM 或 Ollama。

```bash
python main.py
```

浏览器打开 <http://localhost:5173>。后端健康检查是 <http://localhost:8000/health>，正常时返回 `{"status":"ok"}`。

`python main.py --prod` 会先构建前端，再由 8000 端口同时提供页面和接口。构建完成后打开 <http://localhost:8000>。

开发模式下，改完代码后重新运行 `python main.py` 才会生效。启动器不带代码自动重载。后端和前端的输出写在 `logs/dev.log`。

本仓库日常开发使用名为 `Sta` 的 mamba 环境。上面的虚拟环境可以完成同样的安装和启动。

模型尚未配置时，页面可以打开，讨论会提示缺少哪几项配置。自动化测试默认使用模拟模型，不读取 `.env`，也不访问网络。

## 配置

配置写在项目根目录的 `.env`。样例是 [`.env.example`](.env.example)。程序只在对应变量尚未设置时才从这个文件读入。

| 变量 | 作用 |
|---|---|
| `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` | 模型服务地址、密钥和模型名 |
| `LLM_TIMEOUT` | 请求超时，默认 120 秒 |
| `MEDSTA_INTERPRET` | 设为 `0` 时关闭中文解读，表格和图形仍会交付 |
| `MEDSTA_INTERPRET_MAX_SENTENCES` | 每步结论的句数上限，取 1 到 5，默认 1 |
| `MEDSTA_AUTH_TOKEN` | 单令牌。设置后，HTTP 请求需带 `X-Auth-Token` 或 `Authorization: Bearer <token>`，WebSocket 需带 `?token=`。`/health` 不校验 |
| `MEDSTA_USERS` | 多用户，格式 `用户名:密码,用户名:密码`。设置后优先于单令牌。每人只看到自己的会话，分析模板在组内共享。令牌保存在内存里，重启后需要重新登录 |
| `MEDSTA_MAX_ROWS` | 上传行数上限，默认 200000 |

## 数据放在哪里

上传的文件、会话快照、事件记录和图表写在 `backend/data/`。该目录已在 `.gitignore` 中，不会进入版本库。会话会落盘，服务重启后可以恢复。密钥只放在 `.env`，这个文件同样被忽略。

启动器把服务绑在 `0.0.0.0`，同一网络中的其他机器也能访问。只在自己的电脑上使用时，请确认防火墙。放到局域网或公网之前，先设置 `MEDSTA_AUTH_TOKEN` 或 `MEDSTA_USERS`。

不要把能识别个人的临床数据上传到未加访问控制的实例。MedSta 用于探索性分析，不替代统计专业判断，也不是医疗器械。

## 参与开发

安装测试依赖：

```bash
python -m pip install -e "./backend[dev]"
```

```bash
# 后端（默认模拟模型）
cd backend && pytest

# 前端组件与交互
cd frontend && npm test

# 浏览器全流程（自动拉起桩后端与 Vite）
cd frontend && npm run test:e2e

# 与 GitHub Actions 相同的本地检查
bash scripts/ci.sh

# 清掉测试或手工操作留下的会话
python scripts/clean_sessions.py
```

推送到 `main` 或打开拉取请求时，GitHub Actions 会运行后端、前端和浏览器三组检查。用例规模和覆盖率见 [评估基线](docs/evaluation-report.md)，那里的数字会随测试增减更新。分支保护需要在仓库 Settings → Branches 里单独打开。打开之后，持续集成通过才能合并。

新功能先写 spec，再按可观察行为写测试和实现。流转规则见 [spec 说明](spec/README.md)。

## 文档

| 文档 | 读它了解什么 |
|---|---|
| [产品说明](docs/product-guide.md) | 用户、能力、交互过程、交付物与边界 |
| [产品与实现讲解手册](docs/handbook.md) | 从启动到一次分析的调用链，适合开始改代码 |
| [系统架构与统计流程](docs/architecture.md) | 分层职责、检验策略、执行顺序、工具清单 |
| [统计说明](docs/statistics-methods.md) | 各方法的检验路径、教材口径与解读时不要做的事 |
| [评估基线](docs/evaluation-report.md) | 测试资产、已修缺陷和仍开放的缺口 |
| [设计决策](docs/design-notes.md) | 关键取舍 |
| [开发时间线](docs/timeline.md) | 结构性调整的记录 |

## 许可证

本项目以 [MIT 许可证](LICENSE) 授权。你可以自由使用、修改和再分发，只需在副本中保留版权声明和许可证文本。软件按原样提供，作者不提供担保。
