# Implementation, data dictionary and acceptance record

## Audit

The source baseline was nelscore/olist-sales-and-delivery at 9a7fb5d. Reviewed the tracked SQL, Python, Streamlit app, specifications, diagram, documentation, workflows, tests, manifests and output files. No tracked analysis notebook or native report was present. The original Python and SQLite analysis correctly isolates order reviews and order-seller pairs. Running analyze.py on the original inputs reproduced the five CSV exports. The six legacy tests passed. The original stage statistics use medians. The new operations cards display arithmetic means.

The legacy PostgreSQL design grouped cohorts by the order-specific customer_id. Its seller calculation counted late lines against distinct orders. It also attempted to reuse an aggregate alias in the same select list. The legacy file remains marked for historical comparison. The current model uses customer_unique_id and collapses seller-order pairs. Late line count 7,264 becomes 6,547 late seller-order pairs and 6,534 marketplace late orders. The Streamlit prototype relies on additional Plotly and Streamlit packages and combines aggregate tables with different filter scopes. The ten-view web release identifies full-sample panels. The separate clean-table ZIP lacked a readable central directory. No rows from it were used. The legacy repair patch was not applied over the repository.

## Data flow

```mermaid
flowchart TD
 A["Olist CSV files"] --> B["SHA-256 checks and COPY"]
 B --> C["ob_stage and batch log"]
 C --> D["ob_dw dimensions and facts"]
 D --> E["ob_mart order and lane views"]
 E --> F["Periods and control totals"]
 E --> G["Risk and review analysis"]
 F --> H["Power BI and Excel"]
 F --> I["Published historical dashboard"]
 G --> I
```

## Schema

```mermaid
erDiagram
 DIM_CUSTOMER ||--o{ FACT_ORDER : purchases
 DIM_DATE ||--o{ FACT_ORDER : purchased
 DIM_GEO ||--o{ FACT_ORDER : destination
 DIM_GEO ||--o{ DIM_SELLER : origin
 FACT_ORDER ||--o{ FACT_ITEM : contains
 FACT_ORDER ||--o{ FACT_PAYMENT : paid
 FACT_ORDER ||--o{ FACT_REVIEW : reviewed
 DIM_PRODUCT ||--o{ FACT_ITEM : describes
 DIM_SELLER ||--o{ FACT_ITEM : fulfils
```

| Object | Grain and important fields |
|---|---|
| ob_stage.batch | Per changed file load, source name, SHA-256, rows and load time. Old raw versions are not retained. |
| dim_customer | buyer_key maps distinct customer_unique_id. customer_id identifies the source join to an order. |
| dim_geo | geo_key maps state and ZIP prefix. Median coordinates within a broad Brazil bounding box. No direct join to raw point rows. |
| dim_product | product_key maps product_id, weight in grams and translated category with original then Unclassified fallback. |
| dim_seller | seller_key maps seller_id to origin geo_key. |
| dim_date | Purchase day calendar for 2016–19 with month, year and ISO weekday. Source clock assumed local. No timezone conversion. |
| fact_order | 99,441 orders, order_key and unique source ID, status, purchase, approval, carrier handoff, arrival and promised date. |
| fact_item | 112,650 order_key × line, product and seller keys, price and freight in BRL. |
| fact_payment | 103,886 order_key × payment sequence, method, instalments and recorded paid amount. |
| fact_review | 99,224 order_key × review ID, score, response and timestamp. Raw text stays local. |
| delivered | One delivered order with both dates. Item, payment and review facts aggregated separately. |
| lanes | Order × seller. Sum line value and freight within pair. Distance uses Haversine with Earth radius 6,371 km. 1,062 of 97,811 pairs lack a proxy. |
| months | Materialized summary, cumulative sales and trailing three observed months. CALL ob_mart.refresh_summary() refreshes it after a controlled correction. |
| rfm / cohort | One buyer at latest eligible purchase date / acquisition month × observed active month. |
| reports/periods.csv | 556 destination-month rows. idx is year × 12 + month. Count n, late, reviewed and valid. Additive values gmv, freight, paid, stars, transit, dispatch and err. |

File-level incremental ingestion runs under an advisory transaction lock. Identical files skip COPY. Changed files replace only their staging table, then rebuild dependent objects together. This is a bounded snapshot strategy. Generated integer surrogate keys can change between rebuilds. Join future snapshots on business IDs. A failing SQL assertion rolls back the load. Reporting exports follow the commit. Never promote partial output after a failed command.

## KPI contract

- 96,478 orders have delivered status. Eight lack required dates. Use the 96,470 eligible records for comparable commercial and service KPIs. Purchase months at the edges are partial.
- GMV sums item price. Average basket divides by eligible orders. Recorded payments sum payment rows. One order lacks payment and 569 matched orders differ from GMV plus freight. Matched differences net to +R$2,831.48. Do not force a balancing entry. Payment method counts overlap.
- Late means calendar arrival after promise. MAE averages absolute date differences. Stage averages require purchase ≤ handoff ≤ arrival and exclude 189 invalid or missing sequences. Single-seller lane tables require 100 orders. Seller dashboard requires 50. Category and seller counts overlap.
- Ratings average within order first. Unreviewed orders stay outside the denominator. Review-text statistics use any nonempty comment and case-insensitive Portuguese stems. See CASE.md for the Welch test.
- RFM segments test repeat purchase first, then recency within 90 days and monetary threshold R$300. Thresholds are assumptions. Lifetime value here is observed merchandise per buyer over unequal periods. Future revenue, profit and true lifetime value are unknown.
- Pareto share uses an ordered cumulative sum with deterministic seller ID tie-break. Product table covers the first 100 by GMV. Full category and seller CSVs accompany it.

## Risk model card

[Monthly backtests and handoff scoring](BACKTEST.md) extend the original frozen experiment below. Both historical populations and the unsuccessful variants are retained.

A fixed histogram gradient booster uses checkout cart data, weekday, destination, maximum available seller distance and promised lead time. This assumes checkout promises, freight, seller allocation and ZIP proxies are available and unchanged. Historical snapshots cannot establish this. No arrival, rating, handoff or post-delivery status enters features. Training uses 64,308 orders purchased before April 2018 and observed delivered by the start of June. The holdout contains 18,603 purchases from June through August 2018. No hyperparameter search on holdout.

[Risk evidence](proof/risk.json) · ROC AUC 0.611, average precision 0.051, Brier 0.04386 vs 0.03668 for the fixed training rate. Late prevalence fell from 7.93% to 3.61%. The highest-risk group averaged 28.79% predicted against 5.96% observed. Completed-order selection, final-month censoring, possible retrospective changes and the random mix of sellers limit transfer. No prospective deployment or customer-level decisions.

## Validation

- [First load](proof/load.log) and [repeat](proof/repeat.log) on PostgreSQL 16.2. Nine files loaded then nine skipped. Rebuilding from a separate Kaggle download reproduced the dashboard JSON byte-for-byte. Keys, row counts, eligibility, merchandise, payments, monthly sums and pair counts are checked in warehouse/tests.sql.
- [EXPLAIN ANALYZE with buffers](proof/benchmark.json) on a temporary copy of 112,650 items. Fixed highest-volume seller. One warmup then seven executions per condition. Median 5.026 ms sequential vs 0.551 ms bitmap scan with (seller_key, order_key). Identical counts and prices. Second run 4.930 vs 0.585 ms. Timings exclude planning, index build and maintenance. Execution order and cache affect the comparison.
- Excel formula and XML checks passed, including five national controls and a native PivotTable. The trend is a standard line chart. Excel Desktop Power Query and PivotChart automation in bi/Refresh.ps1 requires Windows testing. No Excel Desktop run is claimed.
- Power BI uses an aggregate star with two active lookup relationships and two disconnected selectors. DAX SWITCH supports metric selection. First Windows run found a cyclic query error. The revised project uses literal typed partitions. Windows run 50473669906 refreshed 556 Trade rows and 27 Region rows, verified page numbers and captured five distinct pages and passed 14/14 DAX comparisons. The Desktop screenshots and DesktopResults.csv are at the repository root. The separate Linux run 50451533902 passed a fresh PostgreSQL container load and unchanged-file replay. RLS is a demo. The model includes an Axis field parameter. The report includes bookmark navigation, a destination drill-through binding, a report-page tooltip and conditional SLA colouring. The [interaction matrix](VALIDATION.md) documents the subsequent 17 native tests, simulated role and limits. Service displayed the custom report-page tooltip on hover. The tooltip uses a direct section reference and a default page binding to receive the destination context. No calculation group is needed for the single prior-month measure. Web navigation, hover values, highlights and drill-through are separate features. No Fabric deployment.
- Chromium exercised all ten pages at 1440 and 390 px locally and at the deployed URL. Tests cover geography, filters, seller lookup, category selection, scenarios, overflow and page errors. The hosted check used the environment proxy with browser certificate checks disabled. A separate curl request verified HTTP 200 and matching SHA-256 over normal TLS. The local Docker socket refused connections after Compose configuration validation. Ubuntu run 50483656856 built the image, started PostgreSQL, ran the refresh and repeat load, started Nginx and compared the HTTP JSON response byte for byte. Excel was absent from the Windows runner. A green capability check includes a skip warning and does not establish an Excel pass.
