# Olist | Late deliveries and customer reviews

**[Open the interactive Olist dashboard →](https://nelscore.github.io/work/olist-dashboard.html)**

[![Olist dashboard showing R$13.22M in item sales and 93.2% on-time delivery](https://nelscore.github.io/work/olist-preview.jpg)](https://nelscore.github.io/work/olist-dashboard.html)

Explore monthly sales, compare seller delays and test how many of the 6,534 late orders would need to arrive on time to reach a delivery target.

<p>
  <img src="https://img.shields.io/badge/SQL-SQLite%20%7C%20PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="SQL" />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/pandas-2.2-150458?style=flat-square&logo=pandas&logoColor=white" alt="pandas" />
  <img src="https://img.shields.io/badge/Matplotlib-3.10-11557C?style=flat-square&logo=matplotlib&logoColor=white" alt="Matplotlib" />
  <img src="https://img.shields.io/badge/Data-CC%20BY--NC--SA%204.0-6B7280?style=flat-square" alt="CC BY-NC-SA 4.0" />
  <a href="https://github.com/nelscore/olist-sales-and-delivery/actions/workflows/ci.yml"><img src="https://github.com/nelscore/olist-sales-and-delivery/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/License-MIT-334155?style=flat-square" alt="MIT licence" />
</p>

**Portfolio:** [Read the full case study →](https://nelscore.github.io/work/olist.html) · [LinkedIn](https://www.linkedin.com/in/nelsan-analyst/) · [All case studies](https://nelscore.github.io/#work)

> **Decision in 30 seconds.** Of **96,470** delivered orders with both a delivery date and an estimate, **6,534 (6.8%)** missed the promised date. Late orders averaged **2.27/5** vs **4.29/5** for on-time orders. The larger delay came after carrier handoff — median **26.20 days vs 6.95** — so the first investigation should compare routes and transit times, not tighten every seller's dispatch deadline.

![Order volume and review score by delivery timing](results/delivery.png)

## At a glance

| | |
|---|---|
| **Question** | Which missed delivery promises should operations investigate first? |
| **Data** | 99,441 marketplace orders · 96,470 delivered with both dates · 5 source tables |
| **Tools** | SQL (SQLite, PostgreSQL views) · Python 3.12 · pandas · Matplotlib |
| **Output** | Delivery summary · seller queue · stage medians · monthly/category totals · chart |
| **Timeline** | December 2026 rebuild |
| **Status** | Maintained — output tests + CI |

## The decision

Start with the seller associated with **172 late orders out of 1,772 eligible deliveries (9.7%)**. It has the highest late-order count among sellers with at least **50 eligible deliveries**. Ranking by count puts the largest customer impact first; the minimum volume keeps very small samples out of rate comparisons.

A multi-seller order can appear under several sellers, so seller counts cannot be summed into a marketplace total. Before changing a seller policy, inspect handoff and carrier transit times for those orders and compare similar routes. The marketplace delivery date describes the whole order; these results alone cannot assign responsibility or estimate the effect of accelerating delivery.

## Where the time goes

Across the marketplace, median purchase-to-carrier time was **3.50 days** for late orders and **2.15** for on-time orders. The larger gap came after handoff: median carrier-to-customer time was **26.20 vs 6.95 days**. That makes route and transit-time comparisons a better first investigation than tightening every seller's dispatch deadline. Route mix and the promised delivery window can affect both groups.

This comparison uses **96,281 orders** with complete, chronological timestamps. The remaining **189** still count in the overall delivery metric. Each stage has its own median; adding them would not give the median end-to-end journey. See [`delivery_stages.csv`](results/delivery_stages.csv).

## How I validated it

| Check | Result |
|---|---:|
| Orders marked delivered with both dates | 96,470 |
| Late orders | 6,534 (6.8%) |
| Orders with complete chronological stage timestamps | 96,281 |
| Late / on-time review coverage | 6,381 / 89,443 reviewed |
| Monthly vs category merchandise totals | reconcile to the same total |
| Output tests | `python -m unittest discover -s tests -v` |

The SQL views define the calendar-day deadline, order grain and seller eligibility. Reviews are averaged per order before comparing orders; unreviewed orders stay in the denominator. The source manifest records row counts and SHA-256 checksums.

## Repository map

| Path | Contents |
|---|---|
| [`analysis.sql`](analysis.sql) | SQLite/PostgreSQL-compatible views for delivery, reviews, seller queue and sales |
| [`analyze.py`](analyze.py) | Loads five tables, runs the SQL, reconciles totals, writes results and the chart |
| [`results/`](results/) | Published aggregates, source manifest and figure |
| [`tests/`](tests/) | Output checks used by CI |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub Actions test run |

## Reproduce

Download and unzip the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Keep the original CSV filenames. This rebuild uses five tables and runs locally with Python 3.12 and SQLite.

```sh
python -m pip install -r requirements.txt
python analyze.py /path/to/unzipped-olist
python -m unittest discover -s tests -v
```

The script checks join keys, reconciles order counts and merchandise totals, and regenerates every file in `results`. The repository contains aggregate results, SQL and a generated figure. The earlier Power BI report and PostgreSQL queries were unavailable for this rebuild; the current pipeline is intentionally reproducible from the raw CSVs.

## Limitations and next steps

- The delivery date is order-level; it does not identify which seller or carrier caused a delay.
- The analysis is descriptive. It does not estimate the causal effect of faster handoff or a different carrier.
- Review scores are missing for some orders; they remain in the delivery denominator and are excluded from the average.
- Next: add route-level comparisons, carrier handoff benchmarks and a seller-level pilot with a holdout group.

## Maintenance

See [`CHANGELOG.md`](CHANGELOG.md) for the dated history: initial documentation in **December 2026**, order-level rebuild and reconciled results, then the test/CI and chart refresh.

## Data and licence

Source: **Olist Brazilian E-Commerce Public Dataset**, via Kaggle, distributed under **CC BY-NC-SA 4.0**. The raw data is not redistributed here; the published aggregates are derived from it and follow the same terms. Code is released under the [MIT licence](LICENSE).

---

**Author:** [Nelsan Meher](https://www.linkedin.com/in/nelsan-analyst/) · Data analyst, B.Tech CS 2026 · [Portfolio](https://nelscore.github.io/) · [GitHub](https://github.com/nelscore)
