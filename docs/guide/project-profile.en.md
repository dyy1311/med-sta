# MedSta project overview

[中文](./project-profile.md) · [Installation](../../README.en.md) · [Product guide](./product-guide.en.md)

MedSta is a local web application for researchers, analysts and students exploring tabular data. A session can hold several tables. Each analysis uses one table.

[Analysis workflow](figures/overview.en.svg) · [Architecture](figures/architecture.en.svg)

## Two ways to run an analysis

[Offline and model-assisted setup](../../README.en.md#choose-a-mode) · [Step-by-step example](product-guide.en.md#4-try-both-modes)

1. **Tool builder**　Confirm the column types. Select cleaning and analysis steps or open a saved template. Run the validated chain locally without a model.
2. **Chat**　Describe the question and review the proposed methods, columns and parameters. Confirm the plan to start computation. A configured model can interpret the results in Chinese and answer follow-up questions.

Python validates the inputs, computes statistics and draws charts for both workflows. Select the source table and run in the workspace to export a report.

## Runtime settings

| Component | Behavior |
|---|---|
| Model | Configure `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in the root `.env`. Model-assisted actions send requests to that service. |
| Statistical tools | The [registry](../../backend/src/medsta/stats/registry.py) defines available methods, parameters and charts. The [executor](../../backend/src/medsta/pipeline/executor.py) runs the selected steps. |
| Storage | MedSta stores session snapshots, reports, events and charts under `backend/data/` by default. It restores the index at startup and loads earlier results on demand. |
| Access | Access is anonymous by default. `MEDSTA_AUTH_TOKEN` enables a shared token. `MEDSTA_USERS` separates sessions by user while sharing templates. |
| Development server | Vite proxies requests to the backend. See the [frontend guide](../../frontend/README.en.md) to change the address. |

## Scope

MedSta supports exploratory analysis, including cleaning, imputation, descriptive statistics, group comparisons, correlation, regression, time series and survival analysis. See the [product guide](./product-guide.en.md) for supported methods and limitations.

The application does not join datasets, train deep learning models, connect to external databases or support confirmatory trials as their primary analysis system. A plan can record an estimand. Researchers remain responsible for preregistration and protocol finalization.

For implementation details and tests, see the [developer guide](./develop.en.md).
