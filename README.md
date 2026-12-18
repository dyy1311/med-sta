# MedSta

[English](README.en.md) · [文档地图](docs/guide/README.md) · [变更记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [技术架构](docs/guide/figures/architecture.svg)

[![CI](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml/badge.svg)](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml)

MedSta 是一款在本机运行的统计分析工具。上传 CSV 或 Excel 后，你可以自己装配分析步骤，也可以用对话生成方案并逐项确认。Python 程序计算统计量，生成表格和图形。选择对话路径时，还可以根据计算结果生成中文解读。

使用者是懂数据与统计概念，并希望把选择方法、计算、作图和解读放在一次协作里完成的科研人员、分析师和学生。一次处理一份数据集，覆盖描述与质检、组间比较、分类资料、相关与回归、时间序列、生存分析、缺失插补，以及去重、筛选、标准化等清洗。完整名单以 [产品说明](docs/guide/product-guide.md) 为准，其中的工具名与代码里的工具注册表保持一致。

当前不做这些事：把多份数据联结后再建模、训练深度学习模型、接入外部数据库、把结果当作确证性试验的主分析。方案里可以写下估计目标，系统不能替你完成事前注册或方案冻结。竞争风险、完整多重插补等方法尚未实现，产品说明里标为计划中。

[![从一张表到一份分析报告](docs/guide/figures/overview.svg)](docs/guide/figures/overview.svg)

## 一次分析怎么走完

1. 上传 CSV 或 Excel。单文件不超过 50MB。行数默认不超过 20 万，可用环境变量 `MEDSTA_MAX_ROWS` 调整。已绑定数据的会话再次上传时，可以选择加入当前工作区或新建会话。
2. 核对每一列的类型。需要时可以查看列类型建议，再逐列或全部采纳。
3. 用对话描述分析意图。模型整理出方案，写明方法、所用的列和依据。程序按已登记的统计工具校验这份方案，拒绝未登记的方法和不合法的参数。
4. 确认方案、图形和显著性水准。
5. 统计程序逐步执行。工作区给出统计表、图形和中文解读。某一步失败时，这一步的结果仍会留下。你可以改参数后重跑这一步，也可以让模型只重写这一步。
6. 交付之后，可以针对已有结果继续提问，也可以提出修正，回到讨论后再执行。

另一条路径由你自己装配：在「工具装配」里串起清洗和分析步骤。校验通过后直接执行，不调用模型。这条链可以存成模板，供以后复用。

**重新查看旧结果**　在工作区选择原表。刷新后，用「报告轮次」打开历史结果，或点「加载更早轮次」向前查找。切换工作表会选中该表的最新轮次，导出前请核对所选轮次。[产品说明](docs/guide/product-guide.md)介绍了下载和恢复方法。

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

手动装配可以直接启动。若要使用模型功能，编辑项目根目录的 `.env`，填入 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`。这三个变量指向任意 OpenAI 兼容接口，例如 GLM、DeepSeek、vLLM 或 Ollama。

```bash
python main.py
```

浏览器打开 <http://localhost:5173>。后端健康检查是 <http://localhost:8000/health>，正常时返回 `{"status":"ok"}`。

`python main.py --prod` 会先构建前端，再由 8000 端口同时提供页面和接口。构建完成后打开 <http://localhost:8000>。

开发模式下，改完代码后重新运行 `python main.py` 才会生效。启动器不带代码自动重载。后端和前端的输出写在 `logs/dev.log`。

**试跑样例**　新建会话并上传[合成样例](frontend/e2e/fixtures/cohort.csv)。在「工具装配」中选择「描述性统计」，勾选 `value`，选择「不出图」，添加到工作链并执行。在统计表中核对 6 个观测值的均值为 4。

模型尚未配置时，页面可以打开，讨论会提示缺少哪几项配置。自动化测试默认使用模拟模型，不读取 `.env`，也不访问网络。

## 配置怎么填

要改的配置只有两份样例。复制成同名、去掉 `.example` 的文件后再填。两份文件都已在 `.gitignore` 的忽略规则里：根目录忽略 `.env`，不要把填好的文件提交进仓库。

程序读取项目根目录的 `.env` 时，已经在环境里存在的同名变量不会被覆盖。

### 项目根目录 `.env`

样例是 [`.env.example`](.env.example)。对话和中文解读要用到前三项。页面、上传和健康检查在这三项为空时仍能打开，讨论会提示缺哪一项。

| 变量 | 怎么填 |
|---|---|
| `LLM_BASE_URL` | 模型服务的根地址，末尾不要自己加 `/chat/completions`。样例是智谱的 OpenAI 兼容地址。DeepSeek、vLLM、Ollama 换成它们自己的地址 |
| `LLM_API_KEY` | 该服务发给你的密钥。Ollama 本地没有密钥时，填服务要求的占位字符串 |
| `LLM_MODEL` | 该服务上的模型名，与控制台里的名字一致，例如 `glm-4-flash` |
| `LLM_TIMEOUT` | 单次请求最长等待秒数。不填则是 120。填数字 |
| `MEDSTA_INTERPRET` | `1` 开启对话方案的中文解读，`0`、`false`、`off`、`no` 关闭。关闭后表格和图形仍会交付。不填则开启 |
| `MEDSTA_INTERPRET_MAX_SENTENCES` | 每步结论最多几句。填 1 到 5 的整数，超出这个范围会收到 1 或 5。不填则是 1。写成非数字时按 1 |
| `MEDSTA_AUTH_TOKEN` | 单令牌。样例里这一行是注释。要启用就删掉行首的 `#`，等号右边换成一长串只有你知道的字符串。启用后，HTTP 请求带 `X-Auth-Token` 或 `Authorization: Bearer <token>`，WebSocket 带 `?token=`。`/health` 不校验。留着注释就是不启用 |
| `MEDSTA_USERS` | 多用户。格式是 `用户名:密码,用户名:密码`，逗号分隔，密码里不要写逗号。样例是注释。删掉 `#` 才生效。一旦填写，它优先于单令牌。每人只看到自己的会话，分析模板在组内共享。登录令牌在内存里，重启后要重新登录 |
| `MEDSTA_MAX_ROWS` | 上传允许的最大行数。不填或填了非数字，都按 200000。超过上限的文件会被拒绝并删除刚写入的副本 |
| `MEDSTA_DATA_ROOT` | 会话目录。不填时使用 `data/sessions`（从 `backend` 目录启动时就是 `backend/data/sessions`）。只在你要把数据放到别的磁盘时填写绝对路径 |

`MEDSTA_REAL_LLM` 不放进 `.env`。它只控制测试：在运行命令前写成 `MEDSTA_REAL_LLM=1`，才会执行那一项真实模型冒烟。平时不要设。

### 前端目录 `frontend/.env`

样例是 [`frontend/.env.example`](frontend/.env.example)。只有页面和接口不在同一台机器、或接口不是 `http://localhost:8000` 时才需要。

| 变量 | 怎么填 |
|---|---|
| `MEDSTA_API` | 后端根地址，例如 `http://127.0.0.1:8000`。Vite 用它把 `/sessions`、`/ws` 等请求代理过去。不创建这份文件时，开发服务器就代理到 `http://localhost:8000` |

Vite 只读 `frontend/` 目录下的 `.env`，不读项目根目录那一份。改完后重新运行 `python main.py`。

参加开发时还可以在命令前临时设置这些变量，不必写进文件：`CI_SKIP_E2E=1` 跳过浏览器测试，`CI_SKIP_COVERAGE=1` 跳过覆盖率门槛，`COVERAGE_MIN` 改覆盖率下限，`MEDSTA_E2E_API` 与 `MEDSTA_E2E_WEB` 改浏览器测试使用的端口，`MEDSTA_PYTHON` 指定跑桩后端的 Python。

## 数据放在哪里

默认情况下，上传文件、快照、历史报告、事件记录、模板和图表写在 `backend/data/`。该目录已在 `.gitignore` 中，不会进入版本库。重启时根据快照和数据文件恢复会话。若数据文件缺失或方案格式错误，程序会跳过该会话，保留原文件。密钥只放在 `.env`，这个文件同样被忽略。

启动器把服务绑在 `0.0.0.0`，同一网络中的其他机器也能访问。只在自己的电脑上使用时，请确认防火墙。放到局域网或公网之前，先设置 `MEDSTA_AUTH_TOKEN` 或 `MEDSTA_USERS`。

不要把能识别个人的临床数据上传到未加访问控制的实例。MedSta 用于探索性分析，不替代统计专业判断，也不是医疗器械。

仓库里没有这些材料，它们只留在维护者的电脑上：教材全文、一份临床基线表，以及两份方法学整理稿。更早的提交历史里可能仍有副本。这一版没有改写历史。

## 技术架构

[![MedSta 逻辑架构](docs/guide/figures/architecture.svg)](docs/guide/figures/architecture.svg)

浏览器连接本机 FastAPI 服务。模型可建议方法和解释结果，Python 程序校验方案、计算统计量。手动装配可独立运行。实现细节见[开发入口](docs/guide/develop.md)和 [0.3.0 复测记录](docs/reviews/v0.3.0-follow-up.md)。

## 参与开发

安装测试依赖：

```bash
python -m pip install -e "./backend[dev]"
```

```bash
# 后端（默认模拟模型）
(cd backend && python -m pytest)

# 前端组件与交互
(cd frontend && npm test)

# 浏览器全流程（自动拉起桩后端与 Vite）
(cd frontend && npx playwright install chromium)
(cd frontend && npm run test:e2e)

# 与 GitHub Actions 相同的本地检查
bash scripts/ci.sh
```

需要清理会话时，先用 `python scripts/clean_sessions.py --help` 查看范围。该脚本可能删除真实会话及其数据文件，请先备份。工作区的「清空产出」会保留已登记的数据表。

推送到 `main`、`release/**` 或打开拉取请求时，GitHub Actions 会运行后端、前端和浏览器三组检查。分支保护需要在仓库 Settings → Branches 里单独打开。打开之后，持续集成通过才能合并。

新功能先写 spec，再按可观察行为写测试和实现。流转规则见 [spec 说明](docs/guide/spec.md)。

## 文档

给使用者看的说明集中在 [docs/guide/](docs/guide/README.md)，中英各一份。地图列出每份该谁读，以及哪些材料故意不在仓库里。

| 中文 | English | 读它了解什么 |
|---|---|---|
| 本页 | [README.en.md](README.en.md) | 安装、启动、配置文件怎么填 |
| [产品说明](docs/guide/product-guide.md) | [product-guide.en.md](docs/guide/product-guide.en.md) | 能做什么、一次分析怎么走、交付什么 |
| [文档地图](docs/guide/README.md) | [README.en.md](docs/guide/README.en.md) | 文档分工，以及仓库不收录的材料 |
| [项目画像](docs/guide/project-profile.md) | [project-profile.en.md](docs/guide/project-profile.en.md) | 定位、边界、改代码前要守住的事实 |
| [开发入口](docs/guide/develop.md) | [develop.en.md](docs/guide/develop.en.md) | 从哪几个文件开始改、测试怎么跑 |

## 许可证

本项目以 [MIT 许可证](LICENSE) 授权。你可以自由使用、修改和再分发，只需在副本中保留版权声明和许可证文本。软件按原样提供，作者不提供担保。
