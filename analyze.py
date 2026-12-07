"""Run: python analyze.py path/to/unpacked_olist_directory"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

root = Path(__file__).resolve().parent
data = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
tables = {
    "orders": ("olist_orders_dataset.csv", ["order_id","order_status","order_purchase_timestamp",
                "order_delivered_customer_date","order_estimated_delivery_date","order_delivered_carrier_date"]),
    "reviews": ("olist_order_reviews_dataset.csv", ["order_id","review_score"]),
    "items": ("olist_order_items_dataset.csv", ["order_id","order_item_id","seller_id","price","product_id"]),
    "products": ("olist_products_dataset.csv", ["product_id","product_category_name"]),
    "translation": ("product_category_name_translation.csv", ["product_category_name","product_category_name_english"]),
}
manifest = {}
with sqlite3.connect(":memory:") as db:
    for name, (file, columns) in tables.items():
        path = data / file
        frame = pd.read_csv(path, usecols=columns)
        manifest[file] = {"rows": len(frame), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if name == "reviews":
            assert frame.review_score.between(1,5).all()
        frame.to_sql(name, db, index=False)
    for table, key in [("orders","order_id"),("products","product_id"),("items","order_id,order_item_id"),
                       ("translation","product_category_name")]:
        db.execute(f"CREATE UNIQUE INDEX key_{table} ON {table} ({key})")
    db.executescript((root / "analysis.sql").read_text())
    outputs = {}
    for table, order in [("delivery_summary","late"),("seller_delivery","late_orders DESC,seller_id"),
                         ("monthly_sales","purchase_month"),("category_sales","item_value_brl DESC,category")]:
        outputs[table] = pd.read_sql(f"SELECT * FROM {table} ORDER BY {order}", db)
        outputs[table].to_csv(out / (table+".csv"), index=False, float_format="%.6f")
    stages = pd.read_sql("""
        SELECT d.late, o.order_purchase_timestamp, o.order_delivered_carrier_date,
               o.order_delivered_customer_date
        FROM orders o JOIN delivery d ON o.order_id=d.order_id
    """, db)
    purchase, carrier, arrival = [pd.to_datetime(stages[col]) for col in
        ["order_purchase_timestamp", "order_delivered_carrier_date", "order_delivered_customer_date"]]
    valid = purchase.le(carrier) & carrier.le(arrival)
    stages["handoff_days"] = ((carrier-purchase).dt.total_seconds()/86400).where(valid)
    stages["transit_days"] = ((arrival-carrier).dt.total_seconds()/86400).where(valid)
    stage_summary = stages.groupby("late").agg(
        eligible_orders=("late","size"), usable_orders=("handoff_days","count"),
        median_purchase_to_carrier_days=("handoff_days","median"),
        median_carrier_to_customer_days=("transit_days","median"))
    assert stage_summary.eligible_orders.sum() == len(stages)
    stage_summary.to_csv(out/"delivery_stages.csv", float_format="%.2f")
    delivery = outputs["delivery_summary"]
    assert delivery.delivered_orders.sum() == db.execute("SELECT COUNT(*) FROM delivery").fetchone()[0]
    assert (delivery.reviewed_orders <= delivery.delivered_orders).all()
    assert abs(outputs["monthly_sales"].item_value_brl.sum() - outputs["category_sales"].item_value_brl.sum()) < .01
(out / "source_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
fig, axes = plt.subplots(1, 2, figsize=(9,4), layout="constrained")
labels = delivery.late.map({0:"On time",1:"Late"})
for ax, values, title, limits in [
    (axes[0], delivery.delivered_orders, "Delivered orders", (0,100000)),
    (axes[1], delivery.average_review, "Mean review score (1–5)", (0,5.3)),
]:
    bars=ax.bar(labels,values,color=["#32636c","#c46b42"],width=.58)
    ax.bar_label(bars,labels=[f"{v:,.0f}" if ax is axes[0] else f"{v:.2f}" for v in values])
    ax.set(title=title, ylim=limits)
    ax.spines[["top","right"]].set_visible(False)
fig.savefig(out/"delivery.png",dpi=150)
print(delivery.to_string(index=False))
print(outputs["seller_delivery"].head(1).to_string(index=False))
