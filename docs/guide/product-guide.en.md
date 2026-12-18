# MedSta product guide

[中文](./product-guide.md)

> For researchers, analysts, and students: **upload data → state the intent → review the plan → receive results you can explain**.

[![From a table to an analysis report](figures/overview.en.svg)](figures/overview.en.svg)

**Working without a model**　Use the tool builder or a saved template. This path skips automatic model interpretation even when a model is configured. Column type suggestions, chat and follow-up questions are separate model actions.

## 1. What it is

MedSta brings method selection, computation, charts and review into one workspace.

- **You** select the data, check column types, approve the methods and parameters, and decide how to use the results.
- **The model** can suggest column types, draft a plan, explain results and answer questions. These actions send request content to the configured provider.
- **The local statistics engine** validates methods, columns and parameters, computes statistics and draws charts. Check interpretations against the source and computed results, especially numbers marked as unverified.

## 2. Who it is for

| Reader | Typical work | What you get |
|---|---|---|
| Clinical researcher | Two-group comparison, survival, a baseline table | Premise checks and a fallback path, plus tables and charts you can put in a paper |
| Analyst | Exploration, correlation or regression, missing data | One conversation produces a set of charts; imputation can continue into the next analysis |
| Student | Seeing why this test was chosen | Each step shows `strategy.steps` and a `method_note` |

It is the wrong tool for a confirmatory trial that must be registered in advance, for joining multi-center databases, and for deep-learning models.

## 3. What it can do

The tool names below stay aligned with the tool registry in the code. Required fields and allowed charts come from the running `GET /capabilities`.

### Description and data checks

- `describe`: overview of numeric or categorical columns, optionally by group
- `descriptive_stats`: standard deviation, CV, IQR, range, mode, skewness, geometric mean, and a suggested report form (x̄±s / M(P25~P75) / G) from the distribution shape
- `reference_range`: a reference interval (normal, percentile, or log-normal; 90/95/99; one-sided or two-sided)
- `missing_report`: missing rate by column, pattern (univariate, monotone, or arbitrary), share of complete rows, and a hint when groups differ
- `normality_test` / `levene_test`: normality, and equality of variance (Levene uses α=0.10)
- `aggregate_table`: a grouped summary for bar and pie charts

### Comparing continuous groups

- `group_compare`: two groups. The automatic path is Shapiro, then Levene, then t, Welch, or Mann-Whitney. A paired design tests the normality of the differences and falls back to the Wilcoxon signed-rank test
- `one_sample_test`: one-sample t or Wilcoxon, one-sided or two-sided
- `anova`: several groups, then post-hoc tests (SNK-q by default; also Tukey, Dunnett, LSD, Schéffé, Holm, Bonferroni)
- `randomized_block_anova`: a randomized block design (two F tests)
- `factorial_anova`: two factors, including the first-order interaction
- `repeated_measures_anova`: one within-subject factor. Sphericity is not corrected, and the result says so

### Categorical data

- `chi_square`: a 2×2 table uses one of three formulas from the sample size and the smallest expected count (the uncorrected formula, the corrected formula, or Fisher). A significant R×C table can be partitioned
- `mcnemar_test`: a paired 2×2 table

### Association and prediction

- `correlation`: Pearson, Spearman, or Kendall, with r², a strength band, and a reminder that correlation is not causation
- `regression`: linear regression, an ANOVA table, and residual checks (normality, equal variance, and the sample-size ratio)
- `logistic_regression`: odds ratios and AUC. Complete separation is refused instead of returning a diverging estimate
- `timeseries_forecast`: a trend fit and a short extrapolation

### Time to event

- `survival_analysis`: a Kaplan-Meier curve and median survival, log-rank or Breslow, Cox hazard ratios with a 95% interval, a proportional-hazards check, and RMST. The note distinguishes missing values from censoring

### Missing data

- `impute`: MICE (20 draws, then the mean and the between-imputation variance) or mean, median, or LOCF for sensitivity only. MICE writes an imputed dataset into the workspace
- A single imputed dataset is not multiple imputation. Standard errors are too small, and both the result and the interface say so

### Cleaning

- `dedupe`: drop duplicate rows, or duplicates on chosen columns (`keep=first` or `last`). Duplicates produce a cleaned dataset
- `filter_rows`: keep rows that match every condition (`eq`, `ne`, `gt`, `ge`, `lt`, `le`, `between`, `in`, `isna`, `notna`)
- `standardize`: z-score or min-max inside each column. Column names stay the same
- `bin_column`: equal-frequency or equal-width bins. A new `{col}_bin` column holds integer bin numbers starting at 1
- `outlier_report`: IQR (k is adjustable) or a z-score cutoff of 3. The report does not change the data
- `winsorize`: pull outlying values back to a boundary (IQR or percentiles)

Cleaned and imputed datasets appear as workspace tabs and do not replace the current dataset automatically. The tool builder can put cleaning and analysis in one chain. The cleaned table is what the next step reads.

### Study design

- `sample_size`: six designs. Give an effect size to get a sample size, or give a sample size to get power

## 4. The path through the app

```text
Upload → confirm column types → describe the intent → review the plan (including the estimand)
   → confirm charts, alpha, and correction → run → review results and the interpretation → deliver or revise
```

> One file is at most 50MB, and the row count is at most `MEDSTA_MAX_ROWS` (default 200000).
> If the session already has data, the next upload asks whether to add a dataset tab or start a new session.

Excel column headers are read as text. If two parsed names become identical, rename them in a copy and upload it again. The active table stays unchanged after a rejected upload.

Both the workspace and confirmation card offer continuous, ordinal, categorical, index, date, boolean and text types. Changing a type updates the summary and leaves the source intact. In a numeric summary, values that cannot be converted count as missing. Switching back restores the original missing count. A dash indicates no numeric observations. A mean of zero appears as 0.00.

**Exporting a report**　Select the source table in the workspace. After multiple runs, use **报告轮次** to choose a run on that table. The latest is selected by default. Choose the style and format, then click **导出报告** for Word, PDF or Markdown. The current page retains results generated while it is open. After a refresh, the workspace starts with the latest run and up to ten archive titles per table. Switching tables selects the latest run, even when you return to a table you viewed earlier. Older review cards keep test warnings and method notes. Follow the link to the workspace and select the run on its source table to see the full results. Selecting an earlier run loads its tables and charts and switches the full report download to that run. Use **加载更早轮次** for earlier entries. Charts and tables keep their own download links. If retrieval fails, use **重试加载报告** to retry. The API accepts `GET /report/{session_id}?report_id={report_id}&format=docx`. Find the report ID in the workspace snapshot or review event.

Starting with 0.2.0, saved reports and their plans survive restarts. Each run uses additional disk space. Chat history cannot restore unsaved pre-upgrade runs or missing or damaged archives. If a download returns 404, rerun the analysis on the original table. For older multi-table snapshots without a source ID, download the saved tables under **来源未知的旧结果表**. These results stay out of each table’s report selector. Older single-table snapshots can export saved reports, but redrawing charts requires a saved plan. Clearing outputs disables chart links on previous review cards.

Clearing outputs removes charts, result tables and reports. Download results first. Wait for any chart updates or step retries to finish before clearing. If saving the snapshot fails, the original results remain available. Check the disk and retry. If only file deletion fails, the report has already left the workspace. Retry to remove residual files. Imported tables and registered derived datasets remain available after a restart.

| Mode | Who leads | What comes out |
|---|---|---|
| Discussion | The model chooses meaning; the host checks it | An `AnalysisPlan`: steps, parameters, reasons, estimand |
| Execution | The host runs a fixed procedure | Tables, charts, the strategy trace, method notes |

After delivery you can ask questions about the delivered results, or choose “adjust the analysis plan” and return to the discussion.

## 5. What you receive

| Item | Where | What it contains |
|---|---|---|
| Table | Workspace | Statistics, p-values, significance marks. Export CSV or Excel |
| Chart | Workspace | The registered chart types. Several charts can share a board. Group comparisons can show significance |
| Strategy trace | Review card | Why this method was chosen, and the next-best method |
| Method note | Review card, expandable | When the method applies, how the number is defined, and what not to claim |
| Interpretation | Inside the review card | A controlled Chinese conclusion, with marks on numbers that were not checked, and an exploratory-analysis statement |
| Imputed dataset | Its own workspace tab | MICE output, labeled as imputed, with the standard-error warning |

## 6. Limits

The engine covers description, comparison, association, regression, time series, survival, imputation, and interpretation on one dataset. It checks whether a method applies, runs premise tests, and records the fallback.

These are marked `planned` on `/capabilities` and are not implemented: competing risks (Fine–Gray), full multiple imputation with Rubin's rules, MMRM, Hochberg or hierarchical gatekeeping, and exporting or pre-registering a statistical analysis plan.

The result is not a commitment that it can be the primary analysis of a confirmatory study. An estimand is recorded and shown. The system cannot check that the study was registered or that the protocol is frozen.

## 7. Related documents

| Document | Contents |
|---|---|
| [中文](./product-guide.md) | This guide in Chinese |
| [Document map](./README.en.md) | Which guide to read, and what is kept out of the public release |
| [Project profile](./project-profile.en.md) | Position, limits, and facts to keep when changing code |
| [Developer entry](./develop.en.md) | Where to start in the code, and how to run tests |
