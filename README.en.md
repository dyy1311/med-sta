# MedSta 0.3.2

[中文](README.md) · [Document map](docs/guide/README.en.md) · [Changelog](CHANGELOG.en.md) · [Contributing](CONTRIBUTING.en.md) · [Visual guide](docs/guide/04-visual-guide.en.md) · [Architecture](docs/guide/figures/02-architecture.en.svg)

[![CI](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml/badge.svg?branch=release%2Fv0.3.2)](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml)

MedSta is a local web app for statistical analysis. Upload one CSV or Excel table, then build a workflow from **28 tools** or review a plan drafted by a model. In both modes, local Python code computes the statistics and produces tables and charts. The interface and generated interpretations are in Chinese.

[Run it locally](#run-it-locally) · [Get the six-row CSV](frontend/e2e/fixtures/cohort.csv) · [From import to export](docs/guide/figures/01-workflow.en.svg) · [Browse all 28 tools](docs/guide/figures/03-tools.en.svg)

## Review a plan before running it

> Describe the distribution of `value`, then compare groups A and B.

This example uses six synthetic rows and a mock model. The left pane shows the proposed steps, the middle pane shows column types and the right pane lets you edit a chain manually. Check the outcome (`value`), grouping column (`group`) and whether observations are paired before running the plan.

[![Chinese plan review screen with summary statistics, a two-group comparison, the data profile and the tool builder](docs/guide/figures/plan-review.png)](docs/guide/figures/plan-review.png)

MedSta supports exploratory analysis of one table at a time, including cleaning and quality checks, summaries, group comparisons, categorical analysis, correlation and regression, time series, survival analysis and imputation. It does not join tables for modeling, train deep learning models or connect directly to databases. Researchers remain responsible for preregistration and finalizing protocols. See the [product guide](docs/guide/02-user-guide.en.md).

## Choose a mode

One installation supports both modes. Start offline and add a model later without reinstalling MedSta. Both modes use the same local Python statistics engine.

| Task | Offline · no model | Model-assisted |
|---|---|---|
| Import CSV or Excel, check data quality, clean and impute | Available | Available |
| Choose column types and methods | Choose manually | Choose manually or review model suggestions |
| Build a workflow and reuse saved templates | Available | Available |
| Match a built-in template to your columns | Local rules | Model suggestions with a rule-based fallback |
| Compute statistics, draw charts and reopen saved runs | Available | Available |
| Export Word, PDF or Markdown reports | Available | Available |
| Draft a plan in chat, generate a Chinese interpretation or ask follow-up questions | Unavailable | Requires a reachable model service |

[Try both modes with the same six-row CSV](docs/guide/02-user-guide.en.md#4-try-both-modes).

## Build a chain from 28 tools

**Did later steps use the cleaned table?** Copy the [six-row CSV](frontend/e2e/fixtures/cohort.csv) and append `B,6.5,43` once. In **工具装配** (tool builder), add whole-row deduplication, summary statistics and a two-group comparison, in that order. In real data, check subject and visit identifiers first to avoid removing repeated measurements.

[![Deduplication, summary statistics and group comparison](docs/guide/figures/04-chain.en.svg)](docs/guide/figures/04-chain.en.svg)

| Input for `value` | Rows | Mean A | Mean B | Difference (A − B) |
|---|---:|---:|---:|---:|
| With the extra copy | 7 | 2.50 | 5.75 | −3.25 |
| After whole-row deduplication | 6 | 2.50 | 5.50 | −3.00 |

Download the CSV from each step. The summary should show six observations and a mean of 4.00. The group comparison should use the same six rows. Six tools can pass a new table to later steps. Inspect individual outputs, edit or reorder steps, and save the chain as a template.

**Method checks.** A third group blocks a two-group comparison. An ordinal outcome triggers a warning. Paired analyses match rows by position within each group, so verify the pairing first.

**Report provenance.** After switching tables in a session, select the original table and report round for export. Use `report_id` to check the source, result column and plot against the earlier analysis.

[Reproduce the three steps](docs/guide/04-visual-guide.en.md#2-a-three-step-chain) · [Test selection](docs/guide/figures/05-tests.en.svg) · [Check a report’s source](docs/guide/04-visual-guide.en.md#5-reports-and-source-tables) · [New session uploads](docs/guide/04-visual-guide.en.md#6-uploading-to-a-new-session)

## Run it locally

You need Python 3.10 or newer (continuous integration uses 3.12) and Node.js 22.

The commands below use Bash. On Windows, run them in WSL. Downloading the project and installing Python and Node.js dependencies normally requires internet access. Once installed, the offline workflow runs without internet access.

```bash
git clone --single-branch --branch release/v0.3.2 https://github.com/dyy1311/med-sta.git
cd med-sta

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -e "./backend"
cd frontend && npm ci && cd ..

cp -n .env.example .env
```

### A. Start offline

The sample leaves `LLM_API_KEY` empty. To disable the model for this launch even if you have configured one before, run the following command from the repository root with the virtual environment active.

```bash
LLM_BASE_URL='' LLM_API_KEY='' LLM_MODEL='' python main.py --prod
```

Open <http://127.0.0.1:8000> after the local build. Select **新建会话空间** (new session). Upload the [sample CSV](frontend/e2e/fixtures/cohort.csv) and open **工具装配** (tool builder). No API key or model download is needed. For a persistent setup, leave the three values blank in `.env` and remove any corresponding shell variables.

### B. Start with a model

In the root `.env`, set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` for your OpenAI-compatible service. See [Configuration](#configuration) for the values. Start the service if you host it yourself, then run MedSta.

```bash
python main.py --prod
```

Open <http://127.0.0.1:8000>, upload the sample and ask “Describe the value column without drawing a chart.” Review the proposed steps before running them. A remote service requires a network connection. A fully local service can work without internet access if its model and dependencies are already installed.

To switch modes, stop the launcher with Ctrl+C and restart using the corresponding command. `MEDSTA_INTERPRET=0` disables automatic interpretation only. Chat and other model features remain available.

**Development**　In either mode, omit `--prod` to use Vite at <http://127.0.0.1:5173>. The backend health check at <http://127.0.0.1:8000/health> reports service availability independently of model connectivity. Keep `logs/dev.log` private as it can contain URLs with tokens.

## Configuration

The root [`.env.example`](.env.example) covers the model, access control and storage. Copy [`frontend/.env.example`](frontend/.env.example) to `frontend/.env` only to change the backend address for the development server. Keep both configuration files out of version control.

The launcher loads the root `.env` before creating the app. Existing environment variables take precedence.

### Repository-root `.env`

The sample is [`.env.example`](.env.example). Chat and the written interpretation need the first three variables. The page, upload, and health check still work when those three are empty. If chat is unavailable, check all three settings.

| Variable | What to enter |
|---|---|
| `LLM_BASE_URL` | Root URL of the model service. Do not add `/chat/completions` yourself. The sample is Zhipu's OpenAI-compatible URL. Replace it with the URL from DeepSeek, vLLM, or Ollama |
| `LLM_API_KEY` | The key from that service. If a local Ollama install has no key, enter the placeholder string that service expects |
| `LLM_MODEL` | The model name as shown in that service's console, for example `glm-4-flash` |
| `LLM_TIMEOUT` | Request timeout in seconds. Enter a positive number. Blank or invalid values default to 120 |
| `MEDSTA_INTERPRET` | `1` enables Chinese interpretation for plans created in chat. `0`, `false`, `off`, or `no` turns it off. Tables and charts are still delivered. Empty means on |
| `MEDSTA_INTERPRET_MAX_SENTENCES` | Maximum sentences in each step's conclusion. Enter an integer from 1 to 5. Values outside that range become 1 or 5. Empty means 1. A non-number is treated as 1 |
| `MEDSTA_AUTH_TOKEN` | A single token. In the sample this line is a comment. Delete the leading `#` and replace the value with a long, random ASCII string. HTTP calls then send `X-Auth-Token` or `Authorization: Bearer <token>`, and the WebSocket sends `?token=`. `/health` is not checked. Leaving the line commented leaves this mode off |
| `MEDSTA_USERS` | Several users, written as `name:password,name:password`. Do not put a comma inside a password. The sample line is a comment. Delete `#` to enable it. When it is set, it takes priority over the single token. Each person sees only their own sessions. Analysis templates are shared in the group. Login tokens are kept in memory, so a restart asks everyone to log in again |
| `MEDSTA_MAX_ROWS` | Maximum rows in one upload. Empty or non-numeric means 200000. A file over the limit is rejected and the copy just written is deleted |
| `MEDSTA_DATA_ROOT` | Directory for sessions. Empty means `data/sessions` (that is `backend/data/sessions` when you start from the `backend` directory). Set an absolute path only when the data should live on another disk |

`MEDSTA_REAL_LLM` does not belong in `.env`. Set `MEDSTA_REAL_LLM=1` on the test command when you want the one real-model smoke test. Leave it unset for ordinary runs.

### `frontend/.env`

The sample is [`frontend/.env.example`](frontend/.env.example). Create this file only to point the development proxy at another backend.

| Variable | What to enter |
|---|---|
| `MEDSTA_API` | API root, for example `http://127.0.0.1:8000`. Vite proxies `/sessions`, `/ws`, and the other API paths to it. The default target is `http://127.0.0.1:8000` |

The development proxy uses `MEDSTA_API` from the environment first, then `frontend/.env`. Otherwise it follows the backend port chosen with `python main.py --port` (default 8000). Restart the launcher after changing the file.

For development you can also set these on the command line, without a file: `CI_SKIP_E2E=1` skips the browser tests, `CI_SKIP_COVERAGE=1` skips the coverage gate, `COVERAGE_MIN` changes that gate, `MEDSTA_E2E_API` and `MEDSTA_E2E_WEB` choose the browser-test ports, and `MEDSTA_PYTHON` chooses the Python that runs the stub backend.

## Signing in and reconnecting

With a shared token, enter it in **访问令牌** (access token). With user accounts, enter **用户名** (username) and **密码** (password). A server restart invalidates account login tokens. Sign in again and choose the saved session. If **重连中** (reconnecting) appears, wait for **已连接** (connected). Check the conversation before retrying an action to avoid duplicate work.

## Where data is stored

By default, uploads, snapshots, archived reports, event logs, templates and charts are written under `backend/data/`. That directory is gitignored. A restart restores sessions from their snapshots and data files. Missing files or an invalid analysis plan cause the affected session to be skipped. Its files remain on disk. Secrets stay in `.env`, which is also gitignored.

The launcher listens on `127.0.0.1` by default. To share on a trusted LAN, configure `MEDSTA_AUTH_TOKEN` or `MEDSTA_USERS` first, then run `python main.py --prod --lan`. This listens on all IPv4 interfaces. Restrict network access to the intended clients.

Do not upload clinical data that can identify a person to an instance without access control. MedSta is for exploratory analysis. It does not replace statistical judgment and it is not a medical device.

Column type suggestions can send up to five nonempty distinct values from each column. Template matching, chat, interpretation and follow-up questions may send profiles, questions or results to the configured provider. Use the offline command above to disable all model requests. To analyze data locally without a model, confirm column types yourself and use the tool builder or a saved template.

## Architecture

[![MedSta logical architecture](docs/guide/figures/02-architecture.en.svg)](docs/guide/figures/02-architecture.en.svg)

The browser talks to a local FastAPI service. The model can suggest methods and explain results. Python validates each plan and computes the statistics. The manual builder runs without a model. See the [developer guide](docs/guide/03-development.en.md) for the workflow, model inputs and report history API.

## Development

Install the test extras:

```bash
python -m pip install -e "./backend[dev]"
```

```bash
# Backend (stub model by default)
(cd backend && python -m pytest)

# Frontend components and interaction
(cd frontend && npm test)

# Browser flows (stub model, Vite proxy and offline production build)
(cd frontend && npx playwright install chromium)
(cd frontend && npm run test:e2e)

# The same checks as GitHub Actions
bash scripts/ci.sh
```

Before removing sessions, check `python scripts/clean_sessions.py --help` and back up your data. This script can delete real sessions and their data files. The workspace action for clearing outputs keeps registered datasets.

GitHub Actions runs backend, frontend and browser checks for pull requests and pushes to `main` or `release/**`.

See [Contributing](CONTRIBUTING.en.md) before submitting an issue or a change.

## Documents

The [documentation index](docs/guide/README.en.md) lists Chinese and English guides and diagrams by task.

| Chinese | English | What you learn |
|---|---|---|
| [README.md](README.md) | This page | Install, start, and fill in the config files |
| [产品说明](docs/guide/02-user-guide.md) | [02-user-guide.en.md](docs/guide/02-user-guide.en.md) | What the product does, one analysis, and the deliverables |
| [文档地图](docs/guide/README.md) | [Documentation index](docs/guide/README.en.md) | Guides, diagrams and release notes |
| [项目概览](docs/guide/01-project.md) | [Project overview](docs/guide/01-project.en.md) | Scope, runtime behavior and limitations |
| [开发指南](docs/guide/03-development.md) | [Developer guide](docs/guide/03-development.en.md) | Modules, API and tests |

## License

This project is licensed under the [MIT License](LICENSE) ([Chinese translation](LICENSE.zh.md)). You may use, modify, and redistribute it if you keep the copyright notice and the license text in copies. The software is provided as is, without warranty.
