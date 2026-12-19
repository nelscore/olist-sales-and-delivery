# Portfolio materials

## 75-second walkthrough

- 0–12 s · Open Executive. “I reconciled 99,441 historical orders down to 96,470 eligible deliveries. Item GMV excludes freight.”
- 12–25 s · Open Geography, choose RJ, then Supply chain. “I compared the São Paulo to Rio route with a high-volume domestic lane. Transit is the first investigation target.”
- 25–38 s · Open Customers. “I calculated review scores per order, checked uncertainty and separated association from causation.”
- 38–50 s · Open Delivery risk. “The checkout model overestimated risk. At carrier handoff, an adjusted deadline rule beat the recent-rate baseline and boosting on Brier loss.”
- 50–65 s · Set 5% in Financial scenarios, reduce assumed success to 20%. “The intervention becomes infeasible even with perfect targeting.”
- 65–75 s · Show Excel controls, the star model and SQL plans. “Every KPI has a grain and a reconciliation path.”

## LinkedIn draft

How can a delivery dashboard overcount late orders? In my Olist case study, joining order outcomes directly to line items produced 7,264 late lines for 6,534 late orders.

I rebuilt the analysis in PostgreSQL and Python, connected it to a Power BI project and an Excel management workbook, and published an interactive ten-page dashboard. One operational lead stood out. On the São Paulo to Rio de Janeiro route, 1,147 of 8,048 single-seller orders missed their delivery promise.

I tested delivery risk at two decision points. At checkout, the model overestimated late deliveries. On 18,808 eligible carrier handoffs, adjusted boosting improved on a recent-rate baseline. A simple deadline rule achieved the lowest probability error. The uncertainty intervals overlap zero, so I would test on new shipments before automating alerts.

Explore the historical case study at https://nelsan-olist-marketplace-observatory.refreshingdate256.chatgpt.site

Data by Olist via Kaggle, CC BY-NC-SA 4.0. Independent educational analysis. #SQL #PowerBI #SupplyChainAnalytics

## CV bullets

- Built a PostgreSQL dimensional warehouse from nine Olist datasets, reconciling 99,441 orders, 112,650 items and 103,886 payment records through automated Python and SQL tests.
- Developed a Power BI project, Excel management workbook and ten-page dashboard covering R$13.22M in historical merchandise value, seller performance, retention and delivery SLA.
- Benchmarked indexed seller aggregation using EXPLAIN ANALYZE, reducing median execution time from 5.026 ms to 0.551 ms across seven warm trials per condition.

## Interview prompts

**Why preaggregate before joining?** An order with two items and three payments creates six rows. Aggregate both separately to one order, or retain payment and line facts for detail.

**How do you calculate cohort size?** Take each unique buyer’s first eligible purchase month, deduplicate buyer-months and divide each active count by the initial cohort. Missing future observations stay blank.

**Why use a temporary benchmark?** It holds rows and query constant without dropping a production index. The comparison excludes index construction and write overhead.

**Why use DIVIDE in DAX?** The denominator may be absent under a filter. A blank ratio conveys that absence. Totals divide sums instead of averaging regional percentages.

**How does prior month work?** Read the selected serial month, clear the calendar filter and filter to index minus one. Destination context stays in place. Missing prior months return blank.

**How would you verify security?** Use View as SP demo, confirm 40,494 orders and check cross-filtered visuals. Validate access again with a restricted service account before sharing. The public website has no RLS.

**What would improve the model?** Capture immutable checkout promises and fulfilment capacity, monitor prevalence drift, use mature time-based validation and reserve a fresh holdout for recalibration.
