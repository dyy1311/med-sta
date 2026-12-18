# MedSta 0.1.1 design for reliable data profiles and workspaces

[中文](./2026-12-17-release-design.md)

We propose a patch release on `release/v0.1.0`, starting from `fbadf55`. Users should see consistent column definitions after uploading data, editing types, refreshing the browser, and restoring a session. They should also be able to verify that the original table remains available after clearing analysis outputs. Statistical methods, model prompts, the snapshot version, and public routes stay unchanged for this patch.

## Design options

| Approach | Benefits | Costs |
|---|---|---|
| Fix reproducible user workflows and add regression tests (recommended) | Directly addresses issues such as unselectable columns and inconsistent missing counts while preserving the existing protocol | Large files and the global session manager still need to be split up later |
| Separate storage, event dispatch, and frontend state first | Makes it easier to embed MedSta in other applications | Changes affect reconnection, review, and task cancellation, making it hard to verify the data fixes independently |

## Expected behavior

1. Parsed CSV, XLS, and XLSX tables use the same string column names as their profiles. Apply `str` to each column name returned by pandas, preserving data and column order. If the conversion produces duplicate names, reject the entire table with HTTP 400 and ask the user to rename the columns. Delete the copy from this upload and leave the active table unchanged. Keep any suffixes pandas has already added.
2. Recalculate the missing count from the new summary counts after each type change. For numeric types, count values that cannot be converted as missing. Switching back to another type restores the original column’s definition of missing values. Even after repeated changes to the same table, individual edits, batch edits, WebSocket confirmation, and restoration after restart must agree. Preserve the original values.
3. The workspace and the type confirmation card share the existing seven type labels and options. Both display date, boolean, and text types accurately. Show a placeholder when there are no usable numeric values and display a true zero mean as 0.00. Use a synthetic CSV in the browser to verify a type change, a change back, and a refresh.
4. Skip the entire session if its snapshot is corrupt. If a file is missing or a plan is invalid after some datasets have loaded, leave no partial session or orphaned plan. Preserve the original files on disk and keep other sessions in the same directory available. Retain the current compatibility rules. Skip type overrides with unknown types or missing columns, and fall back to the first table if the active table ID is invalid. Clear memory before running the existing test for recovery from the `executing` state.
5. Extend tests for clearing outputs to cover cancellation, confirmation, rejection during execution, and restarting after a clear. Verify that the original table and registered derived tables survive. Use only temporary test directories. Clearing outputs does not guarantee deletion of chat history.
6. Run automated checks on pushes to `main` and `release/**`, on pull requests, and on manual triggers. Align the backend package, OpenAPI, frontend manifest, and lockfile root package at `0.1.1`. Add a changelog entry and update the Chinese and English documentation. Handle tagging, pushing to the remote, and publishing the release separately.

## Constraints and acceptance criteria

Keep Python ≥3.10, Node.js 22, and the existing dependencies. Use fixtures or synthetic data and skip live model calls by default. No snapshot migration or reanalysis of historical reports is required. Keep older files with ambiguous column names on disk. Users must rename the columns and reimport those files. Developers can choose the implementation details and should reuse the existing parser, profiler, service, and component boundaries where possible. Add a targeted regression test for each behavior, then run `bash scripts/ci.sh`. Backend coverage must reach at least 83%, and the frontend build, Vitest, and Chromium checks must all pass.
