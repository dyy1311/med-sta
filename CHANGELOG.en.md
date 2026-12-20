# Changelog

[中文](CHANGELOG.md) · [Install and run](README.en.md)

## 0.3.2 · 2026-12-20

- An immediate upload waits for the new session to open. The file can no longer land in the previous empty session or trigger its table selection dialog.
- Dropping a file onto the chat upload area sends it once. When dropping several files, the app binds the first table before asking where to put the others.
- If you imported files in quick succession or dropped several at once in an older build, check the session and selected table. Rerun any analysis that used the wrong table.

## 0.3.1 · 2026-12-20

- An empty or invalid `LLM_TIMEOUT` defaults to 120 seconds so the application can start.
- Sign in with a shared access token or a user account. Account passwords support Unicode. Signing in again rebuilds the workspace after a server restart.
- An upload started while a session is being created uses that same session. A failed table switch keeps the original table visible. A draft remains tied to its source table across restarts.
- Unsent chat drafts survive a connection loss. Background results reach the reconnected browser. If the server restarted during type confirmation, resend the goal when prompted.
- Follow the bilingual [user guide](docs/guide/02-user-guide.en.md) and [architecture diagram](docs/guide/figures/02-architecture.en.svg). Browser tests cover offline execution, Excel, chart loading and actual downloads.

**Upgrade** Back up the full data directory and your local configuration. Install the release in a separate directory and keep the original data paths accessible. Redraft older multi-table plans if the source table cannot be determined.

## 0.3.0 · 2026-12-18

- **Upgrade**　The launcher now listens on `127.0.0.1` by default. For existing LAN deployments, configure access control and add `--lan` to the startup command.
- Startup honors existing environment variables before reading project settings. The example configuration disables model calls by default. The development proxy reads `frontend/.env` and supports custom launcher ports.
- Run `python scripts/smoke_baseline.py` from the repository root to check the statistical workflow with a reproducible synthetic sample.
- The workspace pages through runs by source table. Refresh loads summaries and the latest report. Selecting an older run fetches its details, with retry on failure. Existing clients retain full history by default.
- After switching tables, exports match the selected run. Archived review cards retain test warnings and method notes. The workspace rejects clear requests during chart updates.
- An immediate restart after interruption now preserves the new execution. Overlapping questions cannot start two answers. Manual chains and saved templates skip automatic model interpretation.
- Added project and architecture diagrams in both languages.

## 0.2.0 · Included in 0.3.0

Applications now own their session managers. Replace the module singleton with `app.state.service.manager` and give each instance a distinct data root. Previous reports and plans survive restarts. Choose a run on the source table to export it. Replayed events respect the workspace snapshot. Browser tests cover manual chains, saved templates and downloads across runs. Result tables omit chart revision metadata.

**Upgrade**　Version 1 snapshots still load. Runs never saved before this upgrade cannot be recovered. Back up the entire data directory, including each session’s `reports/` folder. Clearing outputs deletes archived reports.

## 0.1.2 · Included in 0.3.0

Exports and review cards follow the dataset and plan that produced each report. Follow-up questions require the original table. Late interpretations from earlier runs are discarded. Repeated charts and derived tables keep separate files. Redrawing a chart from a legacy snapshot requires a saved execution plan. Image export replays earlier data transformations in a temporary directory. Plan validation infers column types once per call and supports one-shot iterators. Result tables omit nested metadata. See the new [contributing guide](CONTRIBUTING.en.md).

**Upgrade**　Reinstall development dependencies. Snapshot format 1 now includes an optional report dataset ID and execution plan. Only the latest report per session survives restart. Older multi-table snapshots with ambiguous origins still support saved table downloads. Rerun the original analysis for charts and full reports. Download results before clearing outputs.

## 0.1.1 · Included in 0.3.0

Excel headers now use the same text keys throughout the workspace. Both type editors offer seven types. Missing counts follow the selected type, and empty numeric summaries display a dash. Numeric summaries use 0 and 1 for booleans and exclude missing dates. Replayed events no longer replace a newer profile. Switching sessions resets unsubmitted type choices. The server skips incomplete sessions and keeps their files. CI also runs on release branches.

**Upgrade**　No snapshot migration is required. If two parsed headers have the same text, rename them in a copy and upload it again. Restore moved files to their original paths and restart. Download any results you need before clearing outputs.

## 0.1.0 · Initial public release

Local table import, conversational and manual analysis, statistics, charts, report export and session recovery.
