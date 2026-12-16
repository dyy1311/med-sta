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

The browser tests start their own stub backend and Vite. If port 5173 or 5174 is already taken, set `MEDSTA_E2E_API` and `MEDSTA_E2E_WEB` to free ports on the command line.
