from pathlib import Path
import json, zipfile, math, xml.etree.ElementTree as et

d = json.loads(Path("web/data.json").read_text())
for key, total in dict(
    n=96470,
    late=6534,
    gmv=13220248.93,
    freight=2198145.90,
    paid=15421082.85,
    reviewed=95824,
).items():
    assert math.isclose(
        sum(x[key] for x in d["periods"]), total, abs_tol=0.00001, rel_tol=0
    ), key
assert sum(r["buyers"] for r in d["rfm"]) == 93350
assert sum(r["initial"] for r in d["cohort"] if r["cohort"] == r["ym"]) == 93350
assert sum(r["n"] for r in d["risk"]["bands"]) == 18603
assert len(d["periods"]) == 556
assert len({(r["ym"], r["state"]) for r in d["periods"]}) == 556
with zipfile.ZipFile("PowerBI.zip") as z:
    assert not z.testzip()
    for p in z.namelist():
        json.loads(z.read(p))
with zipfile.ZipFile("Olist-Management.xlsx") as z:
    assert not z.testzip()
    assert any("pivotTable.xml" in k for k in z.namelist())
    sheet = et.fromstring(z.read("xl/worksheets/sheet1.xml"))
    assert not sheet.findall(".//{*}c[@t='e']")
    for cell, v in [("C7", 96470), ("C8", 6534), ("C10", 13220248.93), ("C21", 1711)]:
        assert (
            abs(float(sheet.find(".//{*}c[@r='" + cell + "']/{*}v").text) - v) < 0.001
        )
print("Data, cohort, risk population, PBIP structure and Excel controls passed")
