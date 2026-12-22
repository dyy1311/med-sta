# 04 · MedSta Visual guide

[中文](04-visual-guide.md) · [User guide](02-user-guide.en.md)

From the tool menu to a saved report, each diagram describes a specific part of MedSta 0.3.2. Select a diagram to open the full SVG.

## 1. Tools available in the builder

The builder reads the same [tool registry](../../backend/src/medsta/stats/registry.py) as the analysis engine. The menu groups 28 tools into five categories. If the current table has no compatible column, the option appears disabled. The six tools marked **New table** can pass a transformed table to later steps. An outlier report only flags values. Winsorization can change them.

[![Tools available in the builder](figures/03-tools.en.svg)](figures/03-tools.en.svg)

## 2. A three-step chain

Make a copy of [cohort.csv](../../frontend/e2e/fixtures/cohort.csv) and append one more copy of the last row, `B,6.5,43`. This seven-row file contains one intentional duplicate. In real longitudinal data, check subject and visit identifiers before removing rows.

[![A three-step chain](figures/04-chain.en.svg)](figures/04-chain.en.svg)

1. Upload the copy. In **工具装配** (tool builder), choose **重复行去重** (remove duplicates). Leave the column selection empty to compare whole rows. Keep the first occurrence.
2. Choose **描述性统计** (summary statistics) for `value`.
3. Choose **两组比较** (two-group comparison) with `value` as the outcome and `group` as the grouping column. Leave the test on automatic and pairing off.

Click **添加到工作链** (add to chain) after each step. The pencil edits a step, the arrows change its position and the bin removes it. Use **保存模板** (save template) to reuse the steps. Check the column mapping when switching tables.

![The Chinese tool builder with three steps loaded from a template](figures/chain-example.png)

Select **执行工作链** (run chain). Download each CSV to verify the results. The cleaned table has six rows and a mean of 4.0. Group A averages 2.5 and group B averages 5.5, so A minus B is −3.0. Counting the duplicate would give −3.25.

**Offline cross-check.** Use the original six rows without the extra copy. In **工具装配** (tool builder), run only the summary of `value`. The screenshot shows this separate run. The count is 6 and the mean and median are both 4.0. Compare these values with step two of the chain.

[![Offline summary table for the unmodified six-row CSV in the Chinese interface](figures/offline-result.png)](figures/offline-result.png)

## 3. Test selection for two groups

For this example, select independent samples and automatic method selection. MedSta [checks normality within groups and compares the two variances with an F test](../../backend/src/medsta/stats/methods.py). Levene’s test is also available as a separate tool. For paired data, check the row order within each group before running the analysis. MedSta aligns observations by position, drops incomplete pairs, and checks the differences.

[![Test selection for two groups](figures/05-tests.en.svg)](figures/05-tests.en.svg)

| Input | What happens |
|---|---|
| Three groups sent to a two-group comparison | Validation stops the run. Select a multi-group method or explicitly restrict the data to two groups. |
| Ordinal outcome in the two-group plan | The validator flags the choice for review. This warning alone does not block the run. |
| Fewer than two complete pairs | The paired comparison fails at execution. |

These rules describe the [implemented checks](../../backend/src/medsta/stats/registry.py). Review the design and assumptions separately, especially with small samples or zero variance.

## 4. Plan review and execution

In chat, the model proposes a plan. The application checks the columns, parameters and chart choices. The researcher approves the plan before local Python tools compute results. Manual chains skip the model. Review the tables and warnings even when an interpretation is available.

[![Plan review and execution](figures/06-review.en.svg)](figures/06-review.en.svg)

## 5. Reports and source tables

A session can contain several tables. Each run uses one table. To export an earlier result, select its source table and report round. The [regression test](../../backend/tests/test_report_origin.py) checks that the same report ID still returns the original table and plot after a switch and restart.

[![Reports and source tables](figures/07-reports.en.svg)](figures/07-reports.en.svg)

### Checking an earlier report after a table switch

1. Analyze `value` in `first.csv`. Record its `report_id` and save the histogram.
2. In the same session, switch to `second.csv` and analyze `age`. Verify that the plots differ.
3. Restart the service and export by the first report ID. The Markdown should name `first.csv`, the CSV should include `value` and the PNG should have the same SHA-256 digest as the original. Without an ID, this test returns the latest report from `second.csv`.

## 6. Uploading to a new session

Choosing a file while session creation is still pending does not send it to the previous session. When several files are dropped together, the first table binds to the new workspace. The interface asks where to put each remaining file. See the [browser tests](../../frontend/e2e/rapid.spec.ts).

[![Uploading to a new session](figures/08-upload.en.svg)](figures/08-upload.en.svg)
