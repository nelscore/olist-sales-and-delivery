# Olist | Commerce & Supply Chain Intelligence

**Where should an operations team investigate late deliveries first?** This historical case study connects merchandise value, customer experience and fulfilment risk across the Brazilian Olist marketplace. Independent portfolio analysis by Nelsan Meher.

[Explore the dashboard](https://nelsan-olist-marketplace-observatory.refreshingdate256.chatgpt.site) · [Executive case](CASE.md) · [Management Excel](Olist-Management.xlsx) · [Power BI project](PowerBI.zip) · [Engineering & validation](MODEL.md) · [Interview kit](PORTFOLIO.md)

![Executive view with monthly GMV and service pressure by destination](proof/page-0.png)

**Native validation**  [Windows Desktop run](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50487303774) passed [14 of 14 DAX controls](DesktopResults.csv). View the captured [Commerce](Desktop-1.png), [Service](Desktop-2.png) [SLA scenario](Desktop-3.png), [Destination detail](Desktop-4.png) and [Lane tooltip](Desktop-5.png) pages. [Docker Compose run](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50483656856) verified the full stack on Ubuntu. [PostgreSQL container refresh](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50474252049) and [legacy tests](https://github.com/nelscore/olist-sales-and-delivery/actions/runs/50474252090) passed.

[Interaction matrix and limits](VALIDATION.md) · [Desktop evidence ZIP](DesktopEvidence.zip) · [Workstation check](Verify.ps1)

17 native interaction tests passed, including all four bookmark destinations, both axis choices and an Alagoas drill-through. Hovering over Alagoas on Service opened the [custom delivery profile](Desktop-Hover.png) with orders, late rate, transit time and review score. The SP demo role excluded all other states. Power Query transformations ran in Power BI. The Excel Desktop refresh and PivotChart still require a licensed workstation. Docker ran on hosted Ubuntu.

## Decision brief

| Eligible delivered purchases | Result |
|---|---:|
| Purchase window | 15 Sep 2016 – 29 Aug 2018 |
| Eligible / all orders | 96,470 / 99,441 |
| Distinct observed buyers | 93,350 |
| Item GMV | R$13,220,248.93 |
| Billed freight | R$2,198,145.90 |
| Recorded payments | R$15,421,082.85 |
| Orders after promised date | 6,534 (6.77%) |
| Review mean, late / on time | 2.27 / 4.29 |

Start with the São Paulo → Rio de Janeiro lane. Among 8,048 single-seller deliveries, 1,147 missed their promise. Audit handoff scans, transit and promised lead times before changing carrier contracts. [Two decision points](BACKTEST.md) were evaluated retrospectively. The checkout model overpredicted. On 18,808 eligible handoffs, adjusted boosting beat the recent-rate baseline on Brier loss (0.02851 vs 0.03031). The adjusted deadline rule led at 0.02777. Uncertainty supports further testing before operational use.

## Explore

- Choose a destination on Geography to open the executive view. Change the trend metric and year. Sales, supply chain and scenarios share that selection. Other panels explicitly identify full-history data.
- Inspect customer cohorts, delay mentions, seller scorecards, category benchmarks, route comparisons, risk calibration and payment exceptions. Try a 5% late-rate target under limited contact capacity.
- Extract **PowerBI.zip** together and open **powerbi/OlistBI.pbip** in recent Windows Power BI Desktop. Refresh the embedded snapshot. Use Commerce for dynamic measures, Service for destination comparisons and SLA scenario for the maximum late percentage. Single-select a target or the default is 5%. Right-click a state on Service to drill through to Destination detail. Use the Axis field parameter to switch breakdown, hover on Service for Lane tooltip and use the bookmark navigator to move between views. The colour measure uses the current page context and defaults to a 5% ceiling. The SP demo role filters Region. Test via View as before sharing. [DAX controls](DesktopChecks.dax) compare against SQL-derived aggregates.
- Open **Olist-Management.xlsx**. Select a state in Control C5 and change C18:C20. Portfolio checks and the trend remain national. See the StateTrade PivotTable on Pivot. [Workbook preview](proof/excel.png).
- [Original study](CLASSIC.md) · [Archived dashboard](web/classic/index.html) · [Risk](proof/page-7.png) · [Customers](proof/page-2.png) · [Operations](proof/page-3.png) · [Scenario](proof/page-8.png).

## Run locally

Serve the bundled snapshot with `python -m http.server 8080 --directory web`. Open http://localhost:8080/. No sign-in, API keys or external chart services required.

For a full refresh use Python 3.12, curl and a **dedicated PostgreSQL 16 database**. The loader replaces project tables inside ob_stage, ob_dw and ob_mart. Use a clean database without other tables. Set DATABASE_URL via your shell or secret manager.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r platform.txt
sh refresh.sh --rebuild
python warehouse/load.py raw
python warehouse/verify.py
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
python bi/browser_test.py
python -m unittest discover -s tests -v
```

The downloader accepts matching CSVs already in raw/. If Kaggle prompts for login, download the credited snapshot manually and extract the nine files there. A changed input needs review of the checksums, fixed historical assertions and downstream controls. Use `sh refresh.sh` for unchanged SQL. Use --rebuild after model edits. The refresh exports the web data, reports, benchmark, project and DAX controls. Workbook distribution is separate. For Excel on Windows use `powershell -File bi/Refresh.ps1` from the root to create a refreshed copy using [Power Query](bi/Periods.pq). Excel Desktop was unavailable on the hosted runner. Power Query refresh and PivotChart execution in Excel remain unverified. The script checks the saved chart and writes ExcelEvidence.json only after a successful refresh. The optional workbook generator requires the authoring runtime @oai/artifact-tool 2.8.263.

For Compose, set DB_PASSWORD to a URL-safe local password. Run `docker compose run --rm refresh`, then `docker compose up -d dashboard`. The refresh service mounts the repository. Generated raw files remain ignored. The GitHub commerce workflow uses a PostgreSQL service container, validates a fresh download and publishes an artifact. Production publication is separate.

## Sources & scope

[Olist, Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). [Row counts & SHA-256 hashes](proof/inputs.json). Modifications include normalization, aggregation, enrichment and statistical analysis. Derived data and related data visualizations retain those attribution, non-commercial and share-alike terms. MIT covers project code only. Raw reviews and customer-level records stay out of the repository.

Historical sample. Partial months, missing coordinates and incomplete delivery outcomes limit inference. No actual marketplace revenue, margin, operating cost or intervention benefit is known. The original results and SQLite pipeline remain available for comparison. Use warehouse/model.sql for current PostgreSQL reporting.
