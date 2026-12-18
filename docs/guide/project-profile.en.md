# MedSta project profile

[中文](./project-profile.md)

For someone opening the repository for the first time: what the product is, what is already true in the code, and which limits still hold. Steps to run it are in the [README](../../README.en.md). The capability list is the [product guide](./product-guide.en.md).

## Position

A local web app. You upload one table and describe the analysis. The model writes a plan you can review, and it writes a Chinese interpretation after the numbers exist. Host code computes the statistics, tables, and charts. Model features are optional.

## Who uses it

Researchers, analysts, and students who know the data and the statistical ideas, and who want method choice, calculation, charts, and interpretation in one collaboration.

[Project overview](figures/overview.en.svg) · [Architecture](figures/architecture.en.svg)

## One analysis

```text
Upload → confirm column types → discuss a plan → confirm charts and the significance level
  → the host computes each step → the workspace shows tables, charts, and the interpretation
  → deliver, or return to the discussion
```

In discussion the model chooses methods and writes reasons. The host rejects an unregistered method or an illegal parameter. During execution the model does not decide the numbers.

The tool builder is the other path: you chain cleaning and analysis, the host checks the chain, and you can save it as a template. That path does not call the model.

## Facts the code already implements

| Fact | What is true now |
|---|---|
| Where the model comes from | `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` in the root `.env`. Any OpenAI-compatible API. The README says how to fill them |
| Who computes the numbers | The tool registry in `backend/src/medsta/stats/registry.py`. Tool names in the [product guide](./product-guide.en.md) stay identical to that registry |
| Where a session lives | Snapshots, archives, events and charts under `backend/data/`. Restart restores the index. Selecting a run loads the details. The directory is not in Git |
| Who can see a session | With no auth settings, the machine is anonymous. `MEDSTA_AUTH_TOKEN` is one shared token. `MEDSTA_USERS` isolates sessions per person and shares analysis templates in the group |
| How the page reaches the API | In development, Vite proxies to `MEDSTA_API`, default `http://localhost:8000` |

## Limits

Included: description, comparison, categorical tests, correlation and regression, time series, survival, imputation, cleaning, and an interpretation of numbers already computed, all on one dataset.

Not included: joining several datasets into one model, deep-learning training, an external database, or using the result as the primary analysis of a confirmatory trial. Competing risks and full multiple imputation are marked planned on the capabilities API. An estimand can be written on the plan. The system does not register the study or freeze the protocol.

## Where to look before editing

The reading order and the test commands are in the [developer entry](./develop.en.md).
