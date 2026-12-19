"""Publish only aggregates. Run from repository root."""

import os, json, statistics, decimal
from pathlib import Path
import numpy as np, pandas as pd, psycopg
from psycopg.rows import dict_row
from scipy.stats import ttest_ind
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss

db = psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
run = db.execute


def rows(sql):
    return run(sql).fetchall()


run("""set search_path=ob_dw,ob_mart,public;
create temp table d as select * from delivered;
create temp table l as select * from lanes;
create temp table probe as select * from fact_item;
analyze probe""")


def encode(x):
    if isinstance(x, decimal.Decimal):
        return float(x)
    if isinstance(x, np.generic):
        return x.item()
    return str(x)


def save(p, v):
    Path(p).write_text(json.dumps(v, default=encode, allow_nan=False, indent=2))


who = rows("select seller_key from probe group by 1 order by count(*) desc,1 limit 1")[
    0
]["seller_key"]
query = f"select count(*),sum(price) from probe where seller_key={who}"
bench = {"query": query, "version": rows("show server_version")[0]["server_version"]}
for mode in ["heap", "indexed"]:
    if mode == "indexed":
        run("create index seller_lookup on probe(seller_key,order_key);analyze probe")
    result = rows(query)
    if mode == "heap":
        control = result
    assert result == control
    plans = [
        rows("explain (analyze,buffers,format json) " + query)[0]["QUERY PLAN"][0]
        for i in range(8)
    ][1:]
    times = [p["Execution Time"] for p in plans]
    bench[mode] = dict(
        ms=times, median=statistics.median(times), example=plans[0], output=result
    )
save("proof/benchmark.json", bench)
print("ms", bench["heap"]["median"], bench["indexed"]["median"])
out = {"periods": pd.read_csv("reports/periods.csv").fillna(0).to_dict("records")}


def add(key, sql):
    out[key] = rows(sql)
    pd.DataFrame(out[key]).to_csv("reports/" + key + ".csv", index=False)


add(
    "audit",
    """select min(day) first,max(day) last,count(distinct buyer_key) customers,count(*)-count(paid) missing_paid,
count(*) filter(where paid<>gmv+freight) payment_deltas,sum(paid-gmv-freight) matched_gap,
count(*)-count(transit_days) invalid_stage,count(*) filter(where sellers>1) multi,
(select count(*) from fact_order where status='delivered') delivered,
(select count(*) from l where km is null) missing_km,
(select count(*) from l) pairs,
(select count(*) from d join fact_item using(order_key) where late=1) late_lines,
(select sum(late) from l) late_pairs from d""",
)
add(
    "payments",
    "select method,count(*) entries,count(distinct order_key) orders,sum(paid) gross from fact_payment join (select order_key from d) t using(order_key) group by 1 order by 4 desc",
)
add(
    "rfm",
    "select segment,count(*) buyers,sum(frequency) orders,sum(monetary) gmv,avg(monetary) observed,avg(recency) days from rfm group by 1 order by 2 desc",
)
add("cohort", "select * from cohort order by 1,2")
add(
    "stages",
    """select late,count(*) orders,count(rating) reviewed,avg(rating) score,count(transit_days) usable,avg(dispatch_days) dispatch,avg(transit_days) transit,avg(delay) bias,avg(abs(delay)) mae from d group by 1 order by 1""",
)
add(
    "comments",
    """with msg as (select order_key,bool_or(lower(body) ~ 'atras|demor') mentions from fact_review where length(trim(body))>0 group by 1)
select late,count(*) comments,count(*) filter(where mentions) mentions from msg join d using(order_key) group by 1 order by 1""",
)
add(
    "lanes",
    """select origin||' → '||state route,count(*) n,sum(late) late,avg(km) km,avg(charge) freight,avg(transit_days) transit,avg(dispatch_days) dispatch from l where sellers=1 group by 1 having count(*)>=100 order by 3 desc,1""",
)
add(
    "distance",
    """select case when km is null then 'Unknown' when km<250 then '0–249' when km<750 then '250–749' when km<1500 then '750–1499' else '1500+' end band,count(*) n,sum(late) late,avg(charge) freight,avg(transit_days) transit,avg(rating) score from l where sellers=1 group by 1 order by min(km)""",
)
add(
    "sellers",
    """with s as (select seller_id,origin,count(*) n,sum(late) late,sum(value) gmv,avg(rating) score,count(rating) reviewed,avg(dispatch_days) dispatch from l group by 1,2)
select *,dense_rank() over(order by gmv desc) rank,sum(gmv) over(order by gmv desc,seller_id)/sum(gmv) over() share from s order by gmv desc,seller_id""",
)
for key, field in [("categories", "category"), ("products", "product_id,category")]:
    add(
        key,
        f"""with b as (select order_key,{field},sum(price) v,count(*) items from fact_item join dim_product using(product_key) group by order_key,{field})
 select {field},count(*) n,sum(items) units,sum(v) gmv,sum(late) late,avg(rating) score,count(rating) reviewed from b join d using(order_key) group by {field} order by gmv desc,1"""
        + (" limit 100" if key == "products" else ""),
    )
assert (
    abs(sum(x["gmv"] for x in out["categories"]) - decimal.Decimal("13220248.93"))
    < 0.01
)
a, b = [
    np.array(
        [
            float(r["rating"])
            for r in rows(f"select rating from d where late={i} and rating is not null")
        ]
    )
    for i in [1, 0]
]
test = ttest_ind(a, b, equal_var=False)
out["welch"] = dict(
    gap=a.mean() - b.mean(),
    ci=list(test.confidence_interval()),
    p=float(test.pvalue),
    t=test.statistic,
)
# Holdout at purchase. Estimate only within the observed completed-delivery population.
data = pd.DataFrame(
    rows("""select day,arrived,late,state,promise-day allowance,gmv::float,freight::float,units,sellers,extract(isodow from day)::int weekday,km
from d join (select order_key,max(km) km from l group by 1) f using(order_key) order by day,order_id""")
)
day = pd.to_datetime(data.day)
tr = (day < "2018-04-01") & (data.arrived < "2018-06-01")
te = day >= "2018-06-01"
features = ["allowance", "gmv", "freight", "units", "sellers", "weekday", "km", "state"]
x = pd.get_dummies(data.loc[tr, features], dtype=float)
z = pd.get_dummies(data.loc[te, features], dtype=float).reindex(
    columns=x.columns, fill_value=0
)
y = data.late[te].to_numpy()
model = HistGradientBoostingClassifier(
    max_iter=85,
    max_leaf_nodes=12,
    min_samples_leaf=100,
    l2_regularization=5,
    early_stopping=False,
    random_state=17,
)
p = model.fit(x, data.late[tr]).predict_proba(z)[:, 1]
rate = data.late[tr].mean()
groups = np.array_split(np.argsort(-p, kind="stable"), 10)
out["risk"] = dict(
    train=tr.sum(),
    test=len(y),
    rate=rate,
    actual=y.mean(),
    auc=roc_auc_score(y, p),
    ap=average_precision_score(y, p),
    brier=brier_score_loss(y, p),
    baseline=brier_score_loss(y, np.full(len(y), rate)),
    capture=y[groups[0]].sum() / y.sum(),
    bands=[
        dict(n=len(g), pred=p[g].mean(), actual=y[g].mean(), late=y[g].sum())
        for g in groups
    ],
)
from rolling import evaluate, at_handoff

out["risk"]["rolling"] = evaluate(data)
handoffs = pd.DataFrame(
    rows("""select purchased,handoff,arrived,promise,late,state,origin,km,gmv::float,freight::float,units,sellers
from d join (select order_key,max(km) km,case when count(*)=1 then max(origin) else 'Multiple' end origin from l group by 1) f using(order_key)
where purchased<=handoff and handoff<arrived and handoff::date<=promise order by handoff,order_id""")
)
out["risk"]["handoff"] = at_handoff(handoffs)
save("proof/risk.json", out["risk"])
out["sources"] = json.loads(Path("proof/inputs.json").read_text())
out["sellers"] = [x for x in out["sellers"] if x["n"] >= 50 or x["share"] <= 0.81]
save("web/data.json", out)
print(out["audit"], out["welch"], str(out["risk"])[:370])
db.close()
