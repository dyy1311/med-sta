# Contributing to MedSta

[中文](CONTRIBUTING.md) · [Architecture diagram](docs/guide/figures/architecture.en.svg) · [Report flow](docs/reviews/v0.1.2-follow-up.en.md) · [Code guide](docs/guide/develop.en.md) · [Report history](docs/reviews/v0.2.0-follow-up.en.md)

## Run the checks locally

Start at the repository root with Python 3.12 and Node.js 22. Browser tests start local servers. The default suite uses a stub model and needs no model credentials.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e "./backend[dev]"
(cd frontend && npm ci && npx playwright install chromium)
MEDSTA_REAL_LLM=0 bash scripts/ci.sh
```

The [developer guide](docs/guide/develop.en.md) explains how to change ports. For report export changes, start with these tests.

```bash
(cd backend && python -m pytest tests/test_report_origin.py -q)
(cd frontend && npm test -- src/App.hydrate.test.tsx src/workspace/WorkspacePanel.test.tsx)
```

## Submit a reproducible change

1. Describe the steps, expected behavior and actual result. Use a minimal synthetic table. Keep real records, secrets, session directories and logs out of submissions.
2. Follow the [spec workflow](docs/guide/spec.en.md) for features. For fixes, write a failing regression test first. Register new statistical tools and update both product guides.
3. Describe the scope, verification commands, untested cases and compatibility with existing data. Include lockfile changes for frontend dependency updates. For a release, synchronize the Python package, OpenAPI, frontend package and root lockfile versions, then update the [changelog](CHANGELOG.md).

## Documentation changes

Update both READMEs and the relevant Chinese and English guides with behavior changes. Keep the [overview](docs/guide/figures/overview.en.svg) and architecture diagrams editable as SVG. Open both languages at the width used in the README, then check labels, arrow direction and links.
