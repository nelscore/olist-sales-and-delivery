# Olist verification record

The report covers the historical Olist snapshot. The Desktop tests and the web dashboard run in separate environments.

## Reproduce on a workstation

Extract the full source ZIP to a writable folder. Open PowerShell there. Run with licensed Windows Excel Desktop supporting Power Query and Docker Desktop in Linux container mode. Leave port 8080 free. The first Docker build downloads images, packages and the public historical data.

```powershell
.\Verify.ps1
```

Use `-Check Excel` or `-Check Docker` to test only one dependency. Read the JSON under the newly printed `validation-olist*` folder. A missing dependency returns BLOCKED and a nonzero exit code. NOT RUN means a check was excluded. No credentials, machine names or local paths are required in the evidence. Keep the refreshed workbook local because Excel embeds an absolute CSV path.

| Check | What must happen |
|---|---|
| Excel | Load the CSV through the Microsoft Mashup provider. Compare 556 × 9 values against the frozen sheet. Refresh the PivotTable, create a PivotChart, recalculate five controls, save a copy and reopen it. Require a linked series of 27 states totalling R$13,220,248.93. |
| Docker | Build an isolated Compose project, load PostgreSQL twice, serve Nginx on loopback, match the HTTP payload by SHA-256 and check the homepage. Remove the test stack and its dedicated volume. |
| Power BI | Launch the signed Desktop build on a temporary Windows runner. Refresh, exercise five tabs, query the local semantic model and capture the report window. Inspect individual interaction results separately. |

The Excel check preserves the original workbook. Its output query points at the adjacent CSV in the evidence directory. To repeat the full refresh including copying data to Source, rerun the script. An Excel Refresh All alone does not perform this copy. Existing files in the source tree are never used as evidence of a new run.

## Acceptance results

- [Ubuntu Docker run](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50483656856) passed build, refresh, replay, HTTP comparison and cleanup. An earlier run failed to remove root-owned output after serving the correct payload. Running the Linux refresh with the caller's UID and GID fixed cleanup.
- The local workspace validated the Compose configuration. The daemon rejected the local socket connection. No run on the owner's personal computer is claimed.
- [Workbook test](tests/test_workbook.py) checked all 5,004 source values and 5,004 cached PivotTable values against the CSV, including the missing payment convention. Seven offline tests passed. The Windows job parsed the scripts, then recorded an Excel skip because Excel Desktop was absent. No Excel COM refresh, PivotChart execution or Excel licence verification is claimed.
- The [initial interaction run](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50483119386) revealed a standard hover tooltip and an ambiguous drill-through selector. The revised tests distinguish the context menu from navigation buttons. The KPI and axis checks require changed pixels inside the plot and a stable filtered total. A colour calculation check in DAX alone does not verify the colour of each bar.

- [Revised native release](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50487303774) passed 17/17 listed interactions, 14 original DAX checks and 34 additional comparisons. The latter comprise nine query checks, three KPI selections, ten intervention targets, ten colour decisions and two Alagoas checks. The role connection returned 40,494 orders in SP and zero outside it. A simulated local model role does not establish production security.
- The test runner added a hidden table to a disposable model and replaced only the file input of Periods.pq with the same CSV bytes in memory. The Microsoft Power Query engine in Power BI returned 556 distinct keys and reconciled all seven numeric totals. This excludes Excel file access, the Excel provider, query refresh and PivotChart rendering.
- The revised Service chart shows both SLA colours. The [Service hover screenshot](Desktop-Hover.png) shows the custom delivery profile for Alagoas. The row reports 397 orders, 21.41% late, 21.09 transit days and a 3.85 review mean. The automated check requires all four values together. A standard tooltip cannot pass. Drill-through preserved that state and returned R$78,855.72 GMV. Both Service and SLA scenario charts reference this page. Direct hover validation covered the Service chart on the hosted Windows display, not every state or screen size.

## Native interaction matrix

[Download results and screenshots](DesktopEvidence.zip) · [Workflow](.github/workflows/desktop.yml)

| Test | Result | Observed evidence |
|---|---|---|
| state | PASS | Total 80 3 15,930.97 3,644.36 19,586.25 199.14 |
| indicator-GMV | PASS | Changed chart samples 3056 / Total 80 3 15,930.97 3,644.36 19,586.25 199.14 |
| indicator-Late orders | PASS | Changed chart samples 3208 / Total 80 3 15,930.97 3,644.36 19,586.25 199.14 |
| indicator-Orders | PASS | Changed chart samples 4094 / Total 80 3 15,930.97 3,644.36 19,586.25 199.14 |
| bookmark-2 | PASS | Page 2 of 5 |
| bookmark-3 | PASS | Page 3 of 5 |
| bookmark-4 | PASS | Page 4 of 5 |
| bookmark-1 | PASS | Page 1 of 5 |
| service-month | PASS | Total 1 1 100.00% 1.61 36.00 1.00 |
| target | PASS | Total 96,470 6,534 6.77% 5,570 |
| scenario-month | PASS | Total 1 1 100.00% 1 |
| detail-state | PASS | Total 80 3.75% 4.09 17.56 15,930.97 |
| axis-Purchase month | PASS | Changed chart samples 4535 / Total 80 3.75% 4.09 17.56 15,930.97 |
| axis-Destination | PASS | Changed chart samples 4535 / Total 80 3.75% 4.09 17.56 15,930.97 |
| clear-detail | PASS | Total 96,470 6.77% 4.16 9.33 13,220,248.93 |
| hover | PASS | Select Row AL 397 21.41% 21.09 3.85 |
| drill | PASS | Total 397 21.41% 3.85 21.09 78,855.72 |
