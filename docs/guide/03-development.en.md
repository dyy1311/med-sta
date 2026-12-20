# 03 · Developer guide

[中文](./03-development.md)

Use the architecture diagram to locate a module, then run the checks for the affected workflow.

[![MedSta logical architecture](figures/02-architecture.en.svg)](figures/02-architecture.en.svg)

The arrows show which capabilities support each layer. For a step-by-step user journey, see the [project overview](figures/01-workflow.en.svg).

[Plan review, report provenance and upload timing](04-visual-guide.en.md)

## Responsibilities and data flow

The [session service](../../backend/src/medsta/session/service.py) coordinates a session. The [registry](../../backend/src/medsta/stats/registry.py) defines tools, parameters and charts. Keep both [English](02-user-guide.en.md) and [Chinese](02-user-guide.md) catalogs aligned when adding tools.

| Stage | Inputs and decisions | Validation and handoff |
|---|---|---|
| Import | FastAPI receives CSV or Excel. pandas loads the table and the profiler summarizes columns. | The server issues a dataset ID. The browser switches only after activation succeeds. |
| Optional suggestions | The type advisor receives column summaries and up to five distinct nonempty sample values per column. The template matcher chooses among candidate columns. | The user confirms types. Invalid template suggestions fall back to local rules. |
| Plan | The manual builder supplies steps. For chat, Agently ModelRequest receives the goal, profile and tool constraints. | The server checks columns and parameters. A rejected draft can be revised once after tool validation. The user confirms the plan and chart choices on its source table. |
| Compute | [TriggerFlow](../../backend/src/medsta/pipeline/workflow.py) starts the [Python executor](../../backend/src/medsta/pipeline/executor.py) in a worker thread. | Step events carry progress and results. A review request binds the report to the dataset and the execution plan. The user can accept or request changes. |
| Interpret and export | Optional written interpretation uses evidence from the computed report. Follow-up questions use delivered results. | The host flags unverified numbers. Failed interpretation leaves the tables and charts usable. Export resolves the selected report ID and source table. |

Each session has an event log with increasing sequence numbers. A background task publishes through the live connections for that session. On reconnect the browser requests missing events with `last_seq`. A server restart restores saved data and reports. Running computations and pending questions live in memory and may need resubmission. Check the saved result before repeating work.

## A reading order

```text
Backend: main.py → medsta/launcher.py → medsta/app.py → session/service.py
         → agents/discussion.py → stats/registry.py → pipeline/executor.py
Frontend: frontend/src/types.ts → App.tsx → chat/ → workspace/ → builder/
```

See [Configuration](../../README.en.md#configuration) for model and service settings. Tests use a simulated model by default.

## Which checks to run

Follow [Contributing](../../CONTRIBUTING.en.md) to install the development dependencies and Chromium. From the repository root, run the full test suite.

```bash
bash scripts/ci.sh
```

That is the same set as GitHub Actions: backend ruff, mypy, and pytest; frontend lint, build, and unit tests; and the browser flow.

For a backend-only pass:

```bash
cd backend && python -m ruff check src tests && python -m mypy src/medsta && python -m pytest
```

The real-model smoke test is outside that set. Run it only when the root `.env` is configured:

```bash
cd backend && MEDSTA_REAL_LLM=1 python -m pytest tests/test_real_llm_smoke.py -q
```

After `npm ci`, install Chromium before the first browser run. Playwright starts a stub backend on port 8021 and Vite on port 5174 by default. If either port is busy, use full URLs to select free ports.

```bash
(cd frontend && npx playwright install chromium)
MEDSTA_E2E_API=http://127.0.0.1:8022 MEDSTA_E2E_WEB=http://127.0.0.1:5175 bash scripts/ci.sh
```

To repeat just the production browser scenarios, run `(cd frontend && npm run test:e2e -- production.spec.ts)`. Playwright serves built assets through FastAPI on loopback, uses temporary sessions and disables model requests. The separate chat walkthrough uses a simulated model. Neither test measures the quality of a live provider.

## Check the statistical example

From the repository root, run `python scripts/smoke_baseline.py` to check descriptive statistics, group comparisons and contingency tables. The synthetic test fixture has five groups of 12 rows. Regenerate it with `python scripts/derive_baseline_fixture.py`.

## Embedding the app and restoring reports

From 0.2.0, create each application with `create_app(data_root=...)` and use `app.state.service.manager` for its sessions. For a standalone `SessionService`, use `service.manager`. Remove imports of the former `medsta.session.manager.manager` singleton. HTTP clients can keep their existing endpoints.

Give each app a separate root. It contains a directory for each session ID and a `templates/` directory for saved chains. The default `data/sessions` still uses its sibling `data/records` for workflow records. A root whose name differs from `sessions` now uses the sibling `<root-name>.records`. Existing records are not migrated automatically. Keep all roots and record directories distinct. Multiple processes writing to the same store are unsupported.

## Report history API

The default `GET /sessions/{sid}/workspace` returns the latest `report` and all `previous_reports` in chronological order. For a long session use the same compact mode as the web app.

1. Append `?history=compact`. The response keeps the latest report, empties `previous_reports` and adds `report_pages` keyed by dataset ID. Each page includes up to ten recent summaries, oldest first, excluding the session’s latest run. The empty key holds legacy reports with unknown sources.
2. When `next_before` is present, call `GET /sessions/{sid}/reports?dataset_id={id}&before={next_before}&limit=10`. Prepend the returned items. The cursor excludes the named report and stays stable across new runs. Valid limits are 1 to 50. Use an empty dataset ID for unknown sources.
3. Fetch `GET /sessions/{sid}/reports/{report_id}` to open a run. An unavailable file or expired cursor returns 404. Refresh the index and check the archive. Exports keep their existing URLs.
4. On full WebSocket replay, send `{"type":"resume","last_seq":0,"history":"compact"}`. Archived review events include `summary_only: true`. Steps omit tables and computed values. The `result` object retains `multiplicity_warning`, `method_note`, `strategy` and `chart_error` when present. Incremental replay stays complete. Merge workspace events newer than `profile_seq`.

Older snapshots rebuild the index once per startup until the next save. New snapshots store short summaries. The files in `reports/` remain necessary for details and exports. Run `python scripts/benchmark_history.py` from the project root with the backend installed.

## Execution and interruption

`session/manager.py` owns the session stage and active table. `session/runs.py` tracks background tasks and workflow handles. A computation may finish while its workflow waits for review. After an immediate restart, the cancelled task can release only its own handles. A follow-up reserves the session before sending progress so two answers cannot start at once. Test changes with `backend/tests/test_realtime.py` and `backend/tests/test_tool_chain.py`.
