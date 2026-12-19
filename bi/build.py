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
write(r / "report.json", meta("report", themeCollection={}, settings={"useEnhancedTooltips": True}))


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
                        for m in a.get("measures", [])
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


# Two alternative axes on the comparison chart. A composite key links the
# displayed name to the fully qualified field required by Desktop.
def parameter_column(label, ordinal, dtype, **kw):
    return dict(
        type="calculatedTableColumn",
        name=label,
        dataType=dtype,
        isNameInferred=False,
        sourceColumn=f"[Value{ordinal}]",
        summarizeBy="none",
        **kw,
    )


tables.append(
    dict(
        name="Breakdown",
        columns=[
            parameter_column(
                "Axis",
                1,
                "string",
                sortByColumn="Sort",
                relatedColumnDetails={
                    "groupByColumns": [{"groupingColumn": "Axis Fields"}]
                },
            ),
            parameter_column(
                "Axis Fields",
                2,
                "string",
                isHidden=True,
                sortByColumn="Sort",
                extendedProperties=[
                    dict(
                        type="json",
                        name="ParameterMetadata",
                        value={"version": 3, "kind": 2},
                    )
                ],
            ),
            parameter_column("Sort", 3, "int64", isHidden=True),
        ],
        partitions=[
            dict(
                name="Breakdown",
                mode="import",
                source=dict(
                    type="calculated",
                    expression="""{("Destination",NAMEOF('Region'[state]),0),("Purchase month",NAMEOF('Calendar'[ym]),1)}""",
                ),
            )
        ],
    )
)
tables[0]["measures"].append(
    dict(
        name="SLA colour",
        expression='IF([Late rate]>DIVIDE(SELECTEDVALUE(Target[pct],5),100),"#B84924","#00766C")',
    )
)


def lit(v):
    return {"expr": {"Literal": {"Value": "'" + v + "'"}}}


def config(**kw):
    return [{"properties": kw}]


def get_visual(page, i):
    return r / "pages" / uid(page) / "visuals" / uid(10 * page + i) / "visual.json"


def read(p):
    return json.loads((root / p).read_text())


def title_style(v, label):
    v.setdefault("visualContainerObjects", {})["title"] = config(
        show={"expr": {"Literal": {"Value": "true"}}}, text=lit(label)
    )


# Standard, visible drill-through page with a bound destination filter.
j = 4
path = r / "pages" / uid(j)


def bound_page(j, label, kind, w, h):
    state = field("Region.state")["field"]
    binding = dict(
        name=uid(800 + j),
        type=kind,
        parameters=[dict(name=uid(700 + j), boundFilter=uid(600 + j), fieldExpr=state)],
    )
    write(
        r / "pages" / uid(j) / "page.json",
        meta(
            "page",
            name=uid(j),
            displayName=label,
            displayOption="FitToPage",
            type=kind,
            height=h,
            width=w,
            pageBinding=binding,
            filterConfig=dict(
                filters=[
                    dict(
                        name=uid(600 + j),
                        field=state,
                        type="Categorical",
                        howCreated="Drillthrough",
                    )
                ]
            ),
        ),
    )


bound_page(4, "Destination detail", "Drillthrough", 1280, 720)
visual(1, "slicer", (12, 14, 185, 335), Values=["Region.state"])
visual(
    2,
    "clusteredColumnChart",
    (215, 14, 1052, 331),
    Category=["Region.state", "Calendar.ym"],
    Y=["Trade.GMV BRL"],
)
visual(
    3,
    "tableEx",
    (215, 359, 1052, 348),
    Values=[
        "Calendar.ym",
        "Trade.Orders",
        "Trade.Late rate",
        "Trade.Review mean",
        "Trade.Transit days",
        "Trade.GMV BRL",
    ],
)
visual(4, "slicer", (12, 365, 185, 280), Values=["Breakdown.Axis"])
v = read(get_visual(4, 2))
v["visual"]["query"]["queryState"]["Category"]["fieldParameters"] = [
    {"parameterExpr": field("Breakdown.Axis")["field"], "index": 0, "length": 2}
]
title_style(v["visual"], "Item GMV  /  choose a breakdown")
write(get_visual(4, 2), v)
j = 5
path = r / "pages" / uid(j)
# An explicit tooltip target receives the hovered category as context.
# A drill-through binding here can suppress the page on hover.
write(
    path / "page.json",
    meta("page", name=uid(5), displayName="Lane tooltip",
         displayOption="FitToPage", type="Tooltip", height=165, width=480,
         visibility="HiddenInViewMode",
         pageBinding=dict(name=uid(805), type="Default", parameters=[])),
)
visual(
    1,
    "tableEx",
    (5, 6, 470, 153),
    Values=[
        "Region.state",
        "Trade.Orders",
        "Trade.Late rate",
        "Trade.Transit days",
        "Trade.Review mean",
    ],
)
tip_path = get_visual(5, 1)
tip = read(tip_path)
title_style(tip["visual"], "Delivery profile by destination")
write(tip_path, tip)
for page, label in enumerate(
    [
        "Commercial trend  /  selected KPI",
        "Late share  /  right-click a state for details",
        "Orders to recover  /  selected SLA",
    ],
    1,
):
    p = get_visual(page, 2)
    v = read(p)
    chart = v["visual"]
    title_style(chart, label)
    if page in (2, 3):
        chart["visualContainerObjects"]["visualTooltip"] = config(
            section=lit(uid(5))
        )
        chart["objects"] = {
            "dataPoint": [
                {
                    "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]},
                    "properties": {
                        "fill": {
                            "solid": {
                                "color": {"expr": field("Trade.SLA colour")["field"]}
                            }
                        }
                    }
                }
            ]
        }
    write(p, v)
books = []
for page, label in enumerate(
    ["Commerce", "Service", "SLA scenario", "Destination detail"], 1
):
    key = uid(500 + page)
    books.append(dict(name=key))
    write(
        r / "bookmarks" / (key + ".bookmark.json"),
        meta(
            "bookmark",
            name=key,
            displayName=label,
            options=dict(suppressData=True, suppressDisplay=True),
            explorationState=dict(
                version="1.3",
                activeSection=uid(page),
                sections={uid(page): dict(visualContainers={})},
            ),
        ),
    )
write(
    r / "bookmarks" / "bookmarks.json", meta("bookmarksMetadata", "1.0.0", items=books)
)
# Native bookmark navigator inside each visible page
for j in range(1, 5):
    path = r / "pages" / uid(j)
    for i in (1, 4):
        p = get_visual(j, i)
        if (root / p).exists():
            obj = read(p)
            obj["position"]["height"] = 265 if i == 1 else 190
            if i == 4:
                obj["position"]["y"] = 292
            write(p, obj)
    name = uid(j * 10 + 5)
    write(
        get_visual(j, 5),
        meta(
            "visualContainer",
            "2.1.0",
            name=name,
            position=dict(x=16, y=488, width=182, height=214, z=5, tabOrder=5),
            visual=dict(
                visualType="bookmarkNavigator",
                objects={"gridLayout": config(orientation=lit("Vertical"))},
            ),
        ),
    )

write(
    r / "pages/pages.json",
    meta(
        "pagesMetadata",
        "1.0.0",
        pageOrder=list(map(uid, range(1, 6))),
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
