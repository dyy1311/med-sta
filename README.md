# MedSta 0.3.2

[English](README.en.md) · [文档地图](docs/guide/README.md) · [变更记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [工具与流程图解](docs/guide/04-visual-guide.md) · [技术架构](docs/guide/figures/02-architecture.svg)

[![CI](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml/badge.svg?branch=release%2Fv0.3.2)](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml)

MedSta 是一款在本机运行的统计分析工具。上传一张 CSV 或 Excel 表，可以从 **28 项工具**中手动编排分析步骤，也可以让模型起草方案，逐项审阅后执行。两种方式都由本机 Python 计算统计量、生成表格和图形。界面和模型解读使用中文。

[在本机运行](#在本机运行) · [查看六行样例](frontend/e2e/fixtures/cohort.csv) · [从导入到导出](docs/guide/figures/01-workflow.svg) · [查看 28 项工具](docs/guide/figures/03-tools.svg)

## 先看方案，再执行分析

> 先描述 `value` 的分布，再比较 A、B 两组的差异。

下图使用六行合成数据和模拟模型。左侧是待确认的两步方案，中间可核对列类型，右侧可手动调整工作链。执行前先检查 `value` 是否为目标列、`group` 是否为分组列，以及两组观测是否配对。

[![MedSta 的方案审阅界面，展示描述性统计、两组比较、数据画像和工具装配](docs/guide/figures/plan-review.png)](docs/guide/figures/plan-review.png)

MedSta 每次分析一张表，支持清洗与质检、描述统计、组间比较、分类资料分析、相关与回归、时间序列、生存分析和缺失值插补。适用于探索性分析，暂不支持多表联合建模、训练深度学习模型或直连外部数据库。研究者仍需自行完成事前注册和方案冻结。详见[产品说明](docs/guide/02-user-guide.md)。

## 选择使用模式

同一套 MedSta 支持两种模式。可以先离线使用，之后再配置模型，无需重新安装。两种模式都由本机 Python 程序计算统计量。

| 功能 | 离线模式 · 无需模型 | 模型辅助模式 |
|---|---|---|
| 导入 CSV 或 Excel、数据质检、清洗与插补 | 支持 | 支持 |
| 确认列类型、选择统计方法 | 手动选择 | 手动选择或审阅模型建议 |
| 装配工作链、复用已保存的模板 | 支持 | 支持 |
| 为内置模板匹配数据列 | 本地规则匹配 | 优先使用模型，失败时回退到规则匹配 |
| 统计计算、绘图、查看历史结果 | 支持 | 支持 |
| 导出 Word、PDF 或 Markdown 报告 | 支持 | 支持 |
| 对话拟定方案、自动生成中文解读、交付后追问 | 不提供 | 需连接可用的模型服务 |

[用同一份六行样例体验两种模式](docs/guide/02-user-guide.md#4-两种模式实操)。

## 用 28 项工具编排工作链

**怎样确认后续步骤用的是清洗后的表？** 复制[六行样例](frontend/e2e/fixtures/cohort.csv)，在末尾再加一行 `B,6.5,43`。在「工具装配」中依次加入整行去重、描述性统计和两组比较。在真实数据中，先核对受试者和访视时间，避免误删重复测量。

[![整行去重、描述性统计与两组比较](docs/guide/figures/04-chain.svg)](docs/guide/figures/04-chain.svg)

| `value` 的计算范围 | 行数 | A 组均值 | B 组均值 | 均值差（A − B） |
|---|---:|---:|---:|---:|
| 保留人为添加的重复行 | 7 | 2.50 | 5.75 | −3.25 |
| 整行去重后 | 6 | 2.50 | 5.50 | −3.00 |

下载各步的 CSV。描述统计应显示 6 条记录、总体均值 4.00，两组比较应使用同一张六行表。六项工具可以输出新表供后续步骤使用，其他工具的统计结果可单独查看。步骤可编辑、调序或保存为模板。

**方法约束。** 两组比较收到三组数据时会阻止执行。目标列为等级型时会提示复核。配对分析按组内行序对齐，需要先核实配对关系。

**报告追溯。** 在同一会话切换表格后，选择原表和报告轮次再导出。可按 `report_id` 核对来源表、结果列和图形，避免把最近一次分析的结果放进旧报告。

[复现三步工作链](docs/guide/04-visual-guide.md#2-三步工作链) · [检验选择图](docs/guide/figures/05-tests.svg) · [报告来源核对示例](docs/guide/04-visual-guide.md#5-报告与来源表) · [新会话上传流程](docs/guide/04-visual-guide.md#6-新会话中的文件上传)

## 在本机运行

需要 Python 3.10 或更高版本（持续集成使用 3.12），以及 Node.js 22。

以下命令使用 Bash，Windows 用户可在 WSL 中运行。首次下载项目和安装 Python、Node.js 依赖通常需要联网。安装完成后，离线模式可在断网环境中运行。

```bash
git clone --single-branch --branch release/v0.3.2 https://github.com/dyy1311/med-sta.git
cd med-sta

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -e "./backend"
cd frontend && npm ci && cd ..

cp -n .env.example .env
```

### A. 离线启动

示例配置中的 `LLM_API_KEY` 默认为空。如果以前配置过模型，也可以在激活虚拟环境后，从项目根目录运行以下命令，仅本次启动禁用模型。

```bash
LLM_BASE_URL='' LLM_API_KEY='' LLM_MODEL='' python main.py --prod
```

本机构建完成后打开 <http://127.0.0.1:8000>，点击「新建会话空间」，上传[样例 CSV](frontend/e2e/fixtures/cohort.csv)，进入「工具装配」。无需 API Key，也无需下载模型。若希望长期离线使用，请将 `.env` 中这三项留空，并清除终端中已设置的同名环境变量。

### B. 启用模型辅助

在项目根目录的 `.env` 中填写 OpenAI 兼容服务的 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL`，具体填法见[配置](#配置)。使用自建服务时，先启动模型服务，再启动 MedSta。

```bash
python main.py --prod
```

打开 <http://127.0.0.1:8000>，上传样例，在对话框输入「请对 value 列做描述性统计，不出图」。核对方案后再执行。远程服务需要网络连接。若模型和依赖已在本机备好，完全本地运行的模型服务也可以在断网环境中使用。

切换模式时，用 Ctrl+C 停止启动器，再按对应命令重新启动。`MEDSTA_INTERPRET=0` 只关闭自动解读，对话等模型功能仍可使用。

**开发调试**　两种模式都可省略 `--prod`，通过 <http://127.0.0.1:5173> 使用 Vite 开发服务器。<http://127.0.0.1:8000/health> 只检查后端运行状态，模型连接需通过对话验证。运行日志位于 `logs/dev.log`，可能含带令牌的地址，请勿公开。

## 配置

项目根目录的 [`.env.example`](.env.example) 提供模型、访问控制和存储配置。仅在开发服务器需要连接其他后端地址时，才需复制 [`frontend/.env.example`](frontend/.env.example) 为 `frontend/.env`。请勿提交填写后的配置文件。

启动器在创建应用前加载根目录的 `.env`，已设置的环境变量优先。

### 项目根目录 `.env`

样例是 [`.env.example`](.env.example)。对话和中文解读要用到前三项。页面、上传和健康检查在这三项为空时仍能打开，对话提示未配置时请检查这三项。

| 变量 | 怎么填 |
|---|---|
| `LLM_BASE_URL` | 模型服务的根地址，末尾不要自己加 `/chat/completions`。样例是智谱的 OpenAI 兼容地址。DeepSeek、vLLM、Ollama 换成它们自己的地址 |
| `LLM_API_KEY` | 该服务发给你的密钥。Ollama 本地没有密钥时，填服务要求的占位字符串 |
| `LLM_MODEL` | 该服务上的模型名，与控制台里的名字一致，例如 `glm-4-flash` |
| `LLM_TIMEOUT` | 请求超时秒数，填正数。留空或无效时使用 120 秒 |
| `MEDSTA_INTERPRET` | `1` 开启对话方案的中文解读，`0`、`false`、`off`、`no` 关闭。关闭后表格和图形仍会交付。不填则开启 |
| `MEDSTA_INTERPRET_MAX_SENTENCES` | 每步结论最多几句。填 1 到 5 的整数，超出这个范围会收到 1 或 5。不填则是 1。写成非数字时按 1 |
| `MEDSTA_AUTH_TOKEN` | 单令牌。样例里这一行是注释。要启用就删掉行首的 `#`，等号右边换成一长串随机的 ASCII 字符。启用后，HTTP 请求带 `X-Auth-Token` 或 `Authorization: Bearer <token>`，WebSocket 带 `?token=`。`/health` 不校验。留着注释就是不启用 |
| `MEDSTA_USERS` | 多用户。格式是 `用户名:密码,用户名:密码`，逗号分隔，密码里不要写逗号。样例是注释。删掉 `#` 才生效。一旦填写，它优先于单令牌。每人只看到自己的会话，分析模板在组内共享。登录令牌在内存里，重启后要重新登录 |
| `MEDSTA_MAX_ROWS` | 上传允许的最大行数。不填或填了非数字，都按 200000。超过上限的文件会被拒绝并删除刚写入的副本 |
| `MEDSTA_DATA_ROOT` | 会话目录。不填时使用 `data/sessions`（从 `backend` 目录启动时就是 `backend/data/sessions`）。只在你要把数据放到别的磁盘时填写绝对路径 |

`MEDSTA_REAL_LLM` 不放进 `.env`。它只控制测试：在运行命令前写成 `MEDSTA_REAL_LLM=1`，才会执行那一项真实模型冒烟。平时不要设。

### 前端目录 `frontend/.env`

样例是 [`frontend/.env.example`](frontend/.env.example)。只有开发代理需要指向另一个后端时才需创建。

| 变量 | 怎么填 |
|---|---|
| `MEDSTA_API` | 后端根地址，例如 `http://127.0.0.1:8000`。Vite 用它把 `/sessions`、`/ws` 等请求代理过去。默认代理到 `http://127.0.0.1:8000` |

开发代理优先使用环境变量 `MEDSTA_API`，其次读取 `frontend/.env`。两者均未设置时，跟随 `python main.py --port` 指定的后端端口，默认 8000。修改配置后请重新启动。

参加开发时还可以在命令前临时设置这些变量，不必写进文件：`CI_SKIP_E2E=1` 跳过浏览器测试，`CI_SKIP_COVERAGE=1` 跳过覆盖率门槛，`COVERAGE_MIN` 改覆盖率下限，`MEDSTA_E2E_API` 与 `MEDSTA_E2E_WEB` 改浏览器测试使用的端口，`MEDSTA_PYTHON` 指定跑桩后端的 Python。

## 登录与断线恢复

启用共享令牌后，在「访问令牌」中填写管理员提供的令牌。启用多用户模式时，输入用户名和密码。服务重启后，多用户登录令牌失效，请重新登录并选择原会话。看到「重连中」时等待「已连接」，核对会话记录后再决定是否重试，避免重复执行。

## 数据放在哪里

默认情况下，上传文件、快照、历史报告、事件记录、模板和图表写在 `backend/data/`。该目录已在 `.gitignore` 中，不会进入版本库。重启时根据快照和数据文件恢复会话。若数据文件缺失或方案格式错误，程序会跳过该会话，保留原文件。密钥只放在 `.env`，这个文件同样被忽略。

启动器默认只监听本机 `127.0.0.1`。如需在可信局域网共享，请先配置 `MEDSTA_AUTH_TOKEN` 或 `MEDSTA_USERS`，然后运行 `python main.py --prod --lan`。此时服务监听所有 IPv4 网络接口，请限制可访问的网络范围。

不要把能识别个人的临床数据上传到未加访问控制的实例。MedSta 用于探索性分析，不替代统计专业判断，也不是医疗器械。

列类型建议可能将每列最多五个不同的非空样本值发给模型服务。内置模板匹配、对话、解读与追问可能发送画像、问题或结果。需要完全禁用模型时，请按上文的离线命令启动。要在本机完成分析且不调用模型，请使用「工具装配」或已保存的模板，并自行确认列类型。

## 技术架构

[![MedSta 逻辑架构](docs/guide/figures/02-architecture.svg)](docs/guide/figures/02-architecture.svg)

浏览器连接本机 FastAPI 服务。模型可建议方法和解释结果，Python 程序校验方案、计算统计量。手动装配可独立运行。实现细节见[开发指南](docs/guide/03-development.md)。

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

# 浏览器全流程（模拟模型、Vite 代理和离线生产版）
(cd frontend && npx playwright install chromium)
(cd frontend && npm run test:e2e)

# 与 GitHub Actions 相同的本地检查
bash scripts/ci.sh
```

需要清理会话时，先用 `python scripts/clean_sessions.py --help` 查看范围。该脚本可能删除真实会话及其数据文件，请先备份。工作区的「清空产出」会保留已登记的数据表。

推送至 `main`、`release/**` 或提交拉取请求时，GitHub Actions 会运行后端、前端和浏览器检查。

提交问题或代码前，请参阅[贡献指南](CONTRIBUTING.md)。

## 文档

[文档地图](docs/guide/README.md)按使用场景整理了中英文指南和图示。

| 中文 | English | 读它了解什么 |
|---|---|---|
| 本页 | [README.en.md](README.en.md) | 安装、启动、配置文件怎么填 |
| [产品说明](docs/guide/02-user-guide.md) | [02-user-guide.en.md](docs/guide/02-user-guide.en.md) | 能做什么、一次分析怎么走、交付什么 |
| [文档地图](docs/guide/README.md) | [Documentation index](docs/guide/README.en.md) | 查找操作指南、图示与版本说明 |
| [项目概览](docs/guide/01-project.md) | [Project overview](docs/guide/01-project.en.md) | 适用范围、运行方式与功能限制 |
| [开发指南](docs/guide/03-development.md) | [Developer guide](docs/guide/03-development.en.md) | 模块职责、接口与测试 |

## 许可证

本项目以 [MIT 许可证](LICENSE)（[中文译文](LICENSE.zh.md)） 授权。你可以自由使用、修改和再分发，只需在副本中保留版权声明和许可证文本。软件按原样提供，作者不提供担保。
