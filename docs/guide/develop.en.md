# Developer entry

[中文](./develop.md)

This page answers two questions: which files to read first, and how to show that a change is right.

## Three rules already in the code

1. The model chooses methods and wording. The host computes or checks p-values, intervals, significance, and whether a column exists.
2. The server state machine owns the session stage. The page only displays that stage.
3. Tool names, parameters, and charts are registered only in `backend/src/medsta/stats/registry.py`. When you add a tool, put its name in both the Chinese and English [product guides](./product-guide.md). The documentation tests fail when those drift.

## A reading order

```text
Backend: main.py → medsta/launcher.py → medsta/app.py → session/service.py
         → agents/discussion.py → stats/registry.py → pipeline/executor.py
Frontend: frontend/src/types.ts → App.tsx → chat/ → workspace/ → builder/
```

How to fill in config files is in the [README](../../README.en.md). Tests do not read `.env` by default.

## Which checks to run

After installing `backend[dev]` in the mamba environment `Sta`, or in the virtual environment from the README:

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

## Embedding the app and restoring reports

From 0.2.0, create each application with `create_app(data_root=...)` and use `app.state.service.manager` for its sessions. For a standalone `SessionService`, use `service.manager`. Remove imports of the former `medsta.session.manager.manager` singleton. HTTP clients can keep their existing endpoints.

Give each app a separate root. It contains a directory for each session ID and a `templates/` directory for saved chains. The default `data/sessions` still uses its sibling `data/records` for workflow records. A root whose name differs from `sessions` now uses the sibling `<root-name>.records`. Existing records are not migrated automatically. Keep all roots and record directories distinct. Multiple processes writing to the same store are unsupported.

In `GET /sessions/{session_id}/workspace`, `previous_reports` runs from oldest to newest. The latest run stays in `report`. When a complete history is present, merge only workspace events newer than `profile_seq`. Older servers without `previous_reports` still require replay. See the [architecture and test matrix](../reviews/v0.2.0-follow-up.md).
