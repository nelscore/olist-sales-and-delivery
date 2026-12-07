# Olist | Late deliveries and customer reviews

A marketplace operations team has limited time to investigate missed delivery promises. Which orders deserve a closer look, and how much does the customer experience differ?

![Order volume and review score by delivery timing](results/delivery.png)

Of 99,441 marketplace orders, 96,470 were marked delivered and had both a delivery date and an estimate. Of these, 6,534 arrived late (6.8%). Late orders with feedback averaged **2.27/5**, compared with **4.29/5** for on-time orders. Feedback covered 6,381 late orders and 89,443 on-time orders.

## An operational decision

Start with the seller associated with 172 late orders out of 1,772 eligible deliveries (9.7%). It has the highest late-order count among sellers with at least 50 eligible deliveries. Ranking by count puts the largest customer impact first. The minimum volume keeps very small samples out of rate comparisons. A multi-seller order can appear under several sellers, so seller counts cannot be summed into a marketplace total.

Before changing a seller policy, inspect handoff and carrier transit times for those orders and compare similar routes. The marketplace delivery date describes the whole order. These results alone cannot assign responsibility or estimate the effect of accelerating delivery.

## Where did late orders spend the extra time?

Across the marketplace, median purchase-to-carrier time was 3.50 days for late orders and 2.15 for on-time orders. The larger gap came after handoff: median carrier-to-customer time was 26.20 versus 6.95 days. That makes route and transit-time comparisons a better first investigation than tightening every seller’s dispatch deadline. Route mix and the promised delivery window can affect both groups.

This comparison uses 96,281 orders with complete, chronological timestamps. The remaining 189 still count in the overall delivery metric. Each stage has its own median; adding them would not give the median end-to-end journey. [Stage counts and medians](results/delivery_stages.csv)

## Working files

- [SQL views](analysis.sql) define the calendar-day deadline, order grain and seller eligibility.
- [Delivery and review counts](results/delivery_summary.csv) preserve unreviewed orders in the denominator. Multiple responses for one order are averaged before comparing orders.
- [Seller queue](results/seller_delivery.csv) ranks eligible sellers by late-order count.
- [Monthly merchandise value](results/monthly_sales.csv) and [category totals](results/category_sales.csv) use item price in BRL and exclude freight. Mean order value divides by distinct itemized delivered orders. Both exports reconcile to the same merchandise total.

## Reproduce

Download and unzip [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Keep the original CSV filenames. This rebuild uses five tables and runs locally with Python 3.12 and SQLite. The repository contains aggregate results, SQL and a generated figure. The earlier Power BI report and PostgreSQL queries were unavailable for this rebuild.

```sh
python -m pip install -r requirements.txt
python analyze.py /path/to/unzipped-olist
```

The script checks join keys, reconciles order counts and merchandise totals, and regenerates every file in results. [Input manifest](results/source_manifest.json) records source row counts and checksums. Source credit: Olist, via Kaggle. The dataset is distributed under CC BY-NC-SA 4.0. Dataset-derived outputs follow the same terms.
