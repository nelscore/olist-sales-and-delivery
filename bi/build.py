import pandas as pd, json
from pathlib import Path

root = Path("powerbi")


def write(p, d):
    p = root / p
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(d, indent=2))


def meta(kind, ver="2.0.0", **kw):
    return {
        "$schema": f"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/{kind}/{ver}/schema.json",
        **kw,
    }


write(
    "OlistBI.pbip",
    dict(
        version="1.0",
        artifacts=[dict(report=dict(path="OlistBI.Report"))],
        settings=dict(enableAutoRecovery=True),
    ),
)
write("OlistBI.SemanticModel/definition.pbism", dict(version="1.0", settings={}))
write(
    "OlistBI.Report/definition.pbir",
    dict(
        version="4.0",
        datasetReference=dict(byPath=dict(path="../OlistBI.SemanticModel")),
    ),
)
tables = []
rels = []


def tab(name, df, measures):
    cols = []
    casts = []
    for k in df:
        typ, m = {
            "O": ("string", "type text"),
            "f": ("double", "type number"),
            "i": ("int64", "Int64.Type"),
        }[df[k].dtype.kind]
        cols.append(dict(name=k, dataType=typ, sourceColumn=k, summarizeBy="none"))
        casts.append(k + "=" + m.replace("type ", ""))
    literals = [
        "{" + ",".join(json.dumps(v, allow_nan=False) for v in row) + "}"
        for row in df.itertuples(index=False, name=None)
    ]
    expr = (
        "let Snapshot = #table(type table ["
        + ",".join(casts)
        + "],{\n"
        + ",\n".join(literals)
        + "\n}) in Snapshot"
    )
    tables.append(
        dict(
            name=name,
            columns=cols,
            partitions=[
                dict(name=name, mode="import", source=dict(type="m", expression=expr))
            ],
            measures=[
                dict(
                    name=k,
                    expression=v,
                )
                for k, v in measures.items()
            ],
        )
    )


r = Path("OlistBI.Report/definition")
write(r / "version.json", meta("versionMetadata", "1.0.0", version="2.0.0"))
write(r / "report.json", meta("report", themeCollection={}))


def uid(n):
    return f"{n:020}"


def field(s):
    t, k = s.split(".")
    return dict(
        field={
            (
                "Measure"
                if (
                    k
                    in {
                        m["name"]
                        for a in tables
                        if a["name"] == t
                        for m in a["measures"]
                    }
                )
                else "Column"
            ): dict(Expression=dict(SourceRef=dict(Entity=t)), Property=k)
        },
        queryRef=s,
        nativeQueryRef=k,
    )


def visual(i, kind, pos, **fields):
    key = uid(10 * j + i)
    x, y, w, h = pos
    write(
        path / "visuals" / key / "visual.json",
        meta(
            "visualContainer",
            "2.1.0",
            name=key,
            position=dict(x=x, y=y, width=w, height=h, z=i, tabOrder=i),
            visual=dict(
                visualType=kind,
                query=dict(
                    queryState={
                        k: dict(projections=[field(s) for s in v])
                        for k, v in fields.items()
                    }
                ),
            ),
        ),
    )


df = pd.read_csv("reports/periods.csv", dtype={"state": object, "ym": object}).fillna(0)
df["state"] = df.state.astype(object)
cal = df[["idx", "ym"]].drop_duplicates().copy()
cal["ym"] = cal.ym.astype(object)
dim = df[["state"]].drop_duplicates()
m = {
    "Orders": "SUM(Trade[n])",
    "Late orders": "SUM(Trade[late])",
    "GMV BRL": "SUM(Trade[gmv])",
    "Freight BRL": "SUM(Trade[freight])",
    "Paid BRL": "SUM(Trade[paid])",
    "Late rate": "DIVIDE([Late orders],[Orders])",
    "Basket BRL": "DIVIDE([GMV BRL],[Orders])",
    "Review mean": "DIVIDE(SUM(Trade[stars]),SUM(Trade[reviewed]))",
    "Transit days": "DIVIDE(SUM(Trade[transit]),SUM(Trade[valid]))",
    "Promise MAE": "DIVIDE(SUM(Trade[err]),[Orders])",
    "Prior GMV BRL": "VAR i=SELECTEDVALUE('Calendar'[idx]) RETURN CALCULATE([GMV BRL],REMOVEFILTERS('Calendar'),'Calendar'[idx]=i-1)",
    "Interventions": "MAX(0,[Late orders]-INT([Orders]*SELECTEDVALUE(Target[pct],5)/100))",
    "Chosen KPI": """SWITCH(SELECTEDVALUE(Indicator[label],"Orders"),"Orders",[Orders],"GMV",[GMV BRL],"Late orders",[Late orders])""",
}
tab("Trade", df.drop(columns="ym"), m)
tab("Calendar", cal, {})
tab("Region", dim, {})
tab("Target", pd.DataFrame({"pct": list(range(1, 11))}), {})
tab(
    "Indicator",
    pd.DataFrame({"label": pd.Series(["Orders", "GMV", "Late orders"], dtype=object)}),
    {},
)
for t, k in [("Calendar", "idx"), ("Region", "state")]:
    rels.append(
        dict(name="TradeTo" + t, fromTable="Trade", fromColumn=k, toTable=t, toColumn=k)
    )
for a in tables[0]["measures"]:
    k = a["name"]
    a["formatString"] = (
        "0.00%"
        if k == "Late rate"
        else "#,0"
        if k in ["Orders", "Late orders", "Interventions"]
        else "#,0.00"
    )
for j, (title, axis, fil, y, cols) in enumerate(
    [
        (
            "Commerce",
            "Calendar.ym",
            "Region.state",
            "Chosen KPI",
            list(m)[:5] + ["Basket BRL", "Prior GMV BRL"],
        ),
        (
            "Service",
            "Region.state",
            "Calendar.ym",
            "Late rate",
            [
                "Orders",
                "Late orders",
                "Late rate",
                "Transit days",
                "Promise MAE",
                "Review mean",
            ],
        ),
        (
            "SLA scenario",
            "Region.state",
            "Calendar.ym",
            "Interventions",
            ["Orders", "Late orders", "Late rate", "Interventions"],
        ),
    ],
    1,
):
    path = r / "pages" / uid(j)
    write(
        path / "page.json",
        meta(
            "page",
            name=uid(j),
            displayName=title,
            displayOption="FitToPage",
            height=720,
            width=1280,
        ),
    )
    visual(1, "slicer", (16, 16, 180, 425), Values=[fil])
    visual(
        2,
        "clusteredColumnChart",
        (220, 14, 1040, 344),
        Category=[axis],
        Y=["Trade." + y],
    )
    visual(
        3,
        "tableEx",
        (220, 374, 1040, 330),
        Values=[axis] + ["Trade." + k for k in cols],
    )
    if j != 2:
        visual(
            4,
            "slicer",
            (16, 455, 180, 245),
            Values=["Indicator.label" if j == 1 else "Target.pct"],
        )
write(
    r / "pages/pages.json",
    meta(
        "pagesMetadata",
        "1.0.0",
        pageOrder=list(map(uid, range(1, 4))),
        activePageName=uid(1),
    ),
)
write(
    "OlistBI.SemanticModel/model.bim",
    dict(
        name="OlistBI",
        compatibilityLevel=1567,
        model=dict(
            culture="en-US",
            defaultPowerBIDataSourceVersion="powerBI_V3",
            tables=tables,
            relationships=rels,
            roles=[
                dict(
                    name="SP demo",
                    modelPermission="read",
                    tablePermissions=[
                        dict(name="Region", filterExpression='Region[state]="SP"')
                    ],
                )
            ],
        ),
    ),
)
import zipfile

with zipfile.ZipFile("PowerBI.zip", "w", 8) as z:
    for p in sorted(root.rglob("*")):
        if p.is_file() and "OlistBI" in str(p) and ".pbi" not in p.parts:
            z.write(p)
s = df.sum(numeric_only=True)
checks = [
    (k, "[" + k + "]", v)
    for k, v in zip(
        m,
        [
            s.n,
            s.late,
            s.gmv,
            s.freight,
            s.paid,
            s.late / s.n,
            s.gmv / s.n,
            s.stars / s.reviewed,
            s.transit / s.valid,
            s.err / s.n,
        ],
    )
]
checks.extend(
    [
        (
            "SP",
            'CALCULATE([Orders],Region[state]="SP")'.replace('"', '"'),
            df[df.state == "SP"].n.sum(),
        ),
        (
            "Month",
            "CALCULATE([Prior GMV BRL],'Calendar'[ym]=\"2018-08\")",
            df[df.ym == "2018-07"].gmv.sum(),
        ),
        ("Five percent", "[Interventions]", s.late - int(s.n * 0.05)),
        ("Selector", "[Chosen KPI]", s.n),
    ]
)
Path("DesktopChecks.dax").write_text(
    "EVALUATE\nVAR Checks = UNION(\n"
    + ",\n".join(
        f'ROW("Check","{k}","Actual",{e},"Expected",{v},"Tolerance",0.000001)'
        for k, e, v in checks
    )
    + ')\nRETURN ADDCOLUMNS(Checks,"Result",IF(NOT ISBLANK([Actual]) && ABS([Actual]-[Expected]) <= [Tolerance],"PASS","FAIL"))\nORDER BY [Check]\n'
)
