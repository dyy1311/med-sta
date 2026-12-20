# Developer guide

[中文](./develop.md)

Use the architecture diagram to locate a module, then run the checks for the affected workflow.

[![MedSta logical architecture](figures/architecture.en.svg)](figures/architecture.en.svg)

The arrows show which capabilities support each layer. For a step-by-step user journey, see the [project overview](figures/overview.en.svg).

## Responsibilities

1. The model chooses methods and wording. The host computes or checks p-values, intervals, significance, and whether a column exists.
2. The server state machine owns the session stage. The page only displays that stage.
3. Tool names, parameters, and charts are registered only in `backend/src/medsta/stats/registry.py`. When you add a tool, put its name in the [English](./product-guide.en.md) and [Chinese](./product-guide.md) product guides. The documentation tests fail when those drift.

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
