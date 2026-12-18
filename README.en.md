# MedSta

[中文](README.md) · [Document map](docs/guide/README.en.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.en.md) · [Architecture](docs/guide/figures/architecture.en.svg)

[![CI](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml/badge.svg)](https://github.com/dyy1311/med-sta/actions/workflows/ci.yml)

MedSta is a local web app for statistical analysis. Upload a CSV or Excel file, then build a chain of tools or ask a model to draft a plan for review. Python computes the statistics and produces tables and charts. Chat plans can also include a Chinese interpretation based on the results.

It is for researchers, analysts, and students who already know the data and the statistical ideas, and who want method choice, calculation, charts, and interpretation in one place. One dataset at a time. The work covers description and data checks, group comparisons, categorical data, correlation and regression, time series, survival, missing-value imputation, and cleaning such as deduplication, filtering, and standardization. The full list is the [product guide](docs/guide/product-guide.en.md). The tool names there stay aligned with the tool registry in the code.

The app does not join several datasets into one model, train deep-learning models, connect to an external database, or serve as the primary analysis of a confirmatory trial. A plan can record an estimand. The system does not register the study or freeze the protocol for you. Competing risks and full multiple imputation are listed as planned in the product guide.

[![From a table to an analysis report](docs/guide/figures/overview.en.svg)](docs/guide/figures/overview.en.svg)

## One analysis

1. Upload a CSV or Excel file. One file is at most 50MB. The default row limit is 200000, changed with `MEDSTA_MAX_ROWS`. If the session already has data, you choose whether the new file joins the current workspace or starts a new session.
2. Check the type of each column. You can ask for type suggestions and accept them one column at a time or all at once.
3. Describe the analysis in chat. The model writes a plan: method, columns, and reason. The program checks the plan against the registered tools and rejects an unknown method or an illegal parameter.
4. Confirm the plan, the charts, and the significance level.
5. The statistics program runs step by step. The workspace shows tables, charts, and a Chinese interpretation. If one step fails, that step's result is kept. You can change its parameters and run it again, or ask the model to rewrite only that step.
6. After delivery you can ask questions about the results, or send a revision and return to the discussion.

You can also build the chain yourself in the tool builder: cleaning steps and analysis steps, checked and then run without calling the model. The chain can be saved as a template.

**Reopen a previous run**　Choose the source table in the workspace. After a refresh, use **报告轮次** to load a saved result or **加载更早轮次** to see older runs. Switching tables selects the latest run on that table. Check the selection before exporting. The [product guide](docs/guide/product-guide.en.md) explains downloads and recovery.

## Run it locally

You need Python 3.10 or newer (continuous integration uses 3.12) and Node.js 22.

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

For the manual builder, start the app directly. To enable model features, edit `.env` at the repository root and set `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`. They point at any OpenAI-compatible API, such as GLM, DeepSeek, vLLM, or Ollama. The next section says what to type in each field.

```bash
python main.py
```

Open <http://localhost:5173>. The health check is <http://localhost:8000/health> and returns `{"status":"ok"}` when the service is up.

`python main.py --prod` builds the frontend and then serves both the page and the API on port 8000. Open <http://localhost:8000> after the build finishes.

In development, run `python main.py` again after you change code. The launcher does not reload code by itself. Backend and frontend output is written to `logs/dev.log`.

**Try the sample**　Start a new session and upload the [synthetic CSV](frontend/e2e/fixtures/cohort.csv). In **工具装配** (tool builder), select **描述性统计** (descriptive statistics), check `value` and choose **不出图** (no chart). Add the step and run the chain. The six observations should have a mean of 4.

If the model is not configured, the page still opens and the discussion tells you which settings are missing. Automated tests use a stub model. They do not read `.env` and they do not use the network.

## How to fill in the config files

There are two sample files. Copy each one to the same name without `.example`, then edit the copy. Git ignores `.env`, including `frontend/.env`. Do not commit the filled files.

When the program reads the root `.env`, a variable that is already set in the environment is left as it is.

### Repository-root `.env`

The sample is [`.env.example`](.env.example). Chat and the written interpretation need the first three variables. The page, upload, and health check still work when those three are empty. The discussion then names the missing ones.

| Variable | What to enter |
|---|---|
| `LLM_BASE_URL` | Root URL of the model service. Do not add `/chat/completions` yourself. The sample is Zhipu's OpenAI-compatible URL. Replace it with the URL from DeepSeek, vLLM, or Ollama |
| `LLM_API_KEY` | The key from that service. If a local Ollama install has no key, enter the placeholder string that service expects |
| `LLM_MODEL` | The model name as shown in that service's console, for example `glm-4-flash` |
| `LLM_TIMEOUT` | Maximum seconds for one request. Empty means 120. Enter a number |
| `MEDSTA_INTERPRET` | `1` enables Chinese interpretation for plans created in chat. `0`, `false`, `off`, or `no` turns it off. Tables and charts are still delivered. Empty means on |
| `MEDSTA_INTERPRET_MAX_SENTENCES` | Maximum sentences in each step's conclusion. Enter an integer from 1 to 5. Values outside that range become 1 or 5. Empty means 1. A non-number is treated as 1 |
| `MEDSTA_AUTH_TOKEN` | A single token. In the sample this line is a comment. Delete the leading `#` and replace the value with a long string only you know. HTTP calls then send `X-Auth-Token` or `Authorization: Bearer <token>`, and the WebSocket sends `?token=`. `/health` is not checked. Leaving the line commented leaves this mode off |
| `MEDSTA_USERS` | Several users, written as `name:password,name:password`. Do not put a comma inside a password. The sample line is a comment. Delete `#` to enable it. When it is set, it takes priority over the single token. Each person sees only their own sessions. Analysis templates are shared in the group. Login tokens are kept in memory, so a restart asks everyone to log in again |
| `MEDSTA_MAX_ROWS` | Maximum rows in one upload. Empty or non-numeric means 200000. A file over the limit is rejected and the copy just written is deleted |
| `MEDSTA_DATA_ROOT` | Directory for sessions. Empty means `data/sessions` (that is `backend/data/sessions` when you start from the `backend` directory). Set an absolute path only when the data should live on another disk |

`MEDSTA_REAL_LLM` does not belong in `.env`. Set `MEDSTA_REAL_LLM=1` on the test command when you want the one real-model smoke test. Leave it unset for ordinary runs.

### `frontend/.env`

The sample is [`frontend/.env.example`](frontend/.env.example). Create it only when the page and the API are not on the same machine, or the API is not `http://localhost:8000`.

| Variable | What to enter |
|---|---|
| `MEDSTA_API` | API root, for example `http://127.0.0.1:8000`. Vite proxies `/sessions`, `/ws`, and the other API paths to it. With no `frontend/.env`, the dev server proxies to `http://localhost:8000` |

Vite reads `.env` in `frontend/`. It does not read the file at the repository root. Run `python main.py` again after you change it.

For development you can also set these on the command line, without a file: `CI_SKIP_E2E=1` skips the browser tests, `CI_SKIP_COVERAGE=1` skips the coverage gate, `COVERAGE_MIN` changes that gate, `MEDSTA_E2E_API` and `MEDSTA_E2E_WEB` choose the browser-test ports, and `MEDSTA_PYTHON` chooses the Python that runs the stub backend.

## Where data is stored

By default, uploads, snapshots, archived reports, event logs, templates and charts are written under `backend/data/`. That directory is gitignored. A restart restores sessions from their snapshots and data files. Missing files or an invalid analysis plan cause the affected session to be skipped. Its files remain on disk. Secrets stay in `.env`, which is also gitignored.

The launcher binds to `0.0.0.0`, so other machines on the same network can connect. Check the firewall when you use it only on your own computer. Set `MEDSTA_AUTH_TOKEN` or `MEDSTA_USERS` before you put it on a LAN or the public internet.

Do not upload clinical data that can identify a person to an instance without access control. MedSta is for exploratory analysis. It does not replace statistical judgment and it is not a medical device.

These materials are not in the repository. They stay on the maintainer's machine: the full textbook, one clinical baseline table, and two methodology compilations. Older commits may still contain copies. This version does not rewrite history.

## Architecture

[![MedSta logical architecture](docs/guide/figures/architecture.en.svg)](docs/guide/figures/architecture.en.svg)

The browser talks to a local FastAPI service. The model can suggest methods and explain results. Python validates each plan and computes the statistics. The manual builder runs without a model. See the [developer guide](docs/guide/develop.en.md) and [0.3.0 measurements](docs/reviews/v0.3.0-follow-up.en.md).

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

# Browser flow (starts a stub backend and Vite)
(cd frontend && npx playwright install chromium)
(cd frontend && npm run test:e2e)

# The same checks as GitHub Actions
bash scripts/ci.sh
```

Before removing sessions, check `python scripts/clean_sessions.py --help` and back up your data. This script can delete real sessions and their data files. The workspace action for clearing outputs keeps registered datasets.

Pushes to `main` or `release/**` and pull requests run the backend, frontend, and browser checks. Branch protection is turned on separately under Settings → Branches. After that, a merge waits for the checks.

A new feature starts as a spec, then tests and code for the behavior you can observe. The flow is in the [spec note](docs/guide/spec.en.md). The Chinese copy is [spec.md](docs/guide/spec.md).

## Documents

The guides a new reader needs live in [docs/guide/](docs/guide/README.en.md), in Chinese and English. The map says who each one is for, and which materials are kept out of the repository on purpose.

| Chinese | English | What you learn |
|---|---|---|
| [README.md](README.md) | This page | Install, start, and fill in the config files |
| [产品说明](docs/guide/product-guide.md) | [product-guide.en.md](docs/guide/product-guide.en.md) | What the product does, one analysis, and the deliverables |
| [文档地图](docs/guide/README.md) | [README.en.md](docs/guide/README.en.md) | How the documents are split, and what is not shipped |
| [项目画像](docs/guide/project-profile.md) | [project-profile.en.md](docs/guide/project-profile.en.md) | Position, limits, and facts to keep when changing code |
| [开发入口](docs/guide/develop.md) | [develop.en.md](docs/guide/develop.en.md) | Where to start in the code, and how to run tests |

## License

This project is licensed under the [MIT License](LICENSE). You may use, modify, and redistribute it if you keep the copyright notice and the license text in copies. The software is provided as is, without warranty.
