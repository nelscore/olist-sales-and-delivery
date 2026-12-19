import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs";
const d = JSON.parse(fs.readFileSync("web/data.json")),
  wb = Workbook.create({ defaultFont: "Calibri" }),
  navy = "#143451",
  teal = "#096B65",
  pale = "#E6F4F2",
  cash = '"R$" #,##0.00',
  pct = "0.00%",
  num = "#,##0",
  r = (s, a) => s.getRange(a),
  val = (s, a, x) => (r(s, a).values = [[x]]),
  formula = (s, a, x) => (r(s, a).formulas = [["=" + x]]),
  fmt = (s, a, x) => r(s, a).setNumberFormat(x);
function band(s, a) {
  r(s, a).format = {
    fill: navy,
    font: { bold: true, color: "#FFFFFF" },
    rowHeight: 23,
    verticalAlignment: "center",
  };
}
function sheet(name, title, sub, cols) {
  let s = wb.worksheets.add(name);
  s.showGridLines = false;
  r(s, "A1:A6").format.columnWidth = 2.83;
  cols.forEach(
    (x, i) => (r(s, String.fromCharCode(66 + i) + "1").format.columnWidth = x),
  );
  val(s, "B2", title);
  r(s, "B2:H2").format = {
    font: { bold: true, size: 17, color: navy },
    rowHeight: 32,
    borders: { bottom: { style: "thin", color: teal } },
  };
  val(s, "B3", name + "   /   " + sub);
  r(s, "B3").format.font = { color: teal, italic: true };
  val(s, "A5", "x");
  r(s, "A5").format.font = { color: "#E5E9EE" };
  s.freezePanes.freezeRows(5);
  return s;
}
let c = sheet(
    "Control",
    "Olist   /   Commercial review",
    "Brazil  •  Historical eligible purchases  •  Edit yellow cells",
    [28, 19, 19, 19, 19, 19, 19, 19],
  ),
  m = sheet(
    "Trend",
    "Monthly performance",
    "All states  /  Observed purchase months only",
    [19, 19, 18, 18, 17, 18, 19, 19],
  ),
  s = sheet(
    "Source",
    "Marketplace balances",
    "Order aggregates from PostgreSQL  •  State × month  •  Missing paid value contributes zero",
    [16, 12, 13, 12, 19, 19, 19, 13, 15],
  ),
  p = sheet(
    "Pivot",
    "State mix",
    "Refresh PivotTable after updating Source",
    [16, 24, 24, 24, 22, 19, 19],
  );
let rows = d.periods.map((x) => [
    x.ym,
    x.state,
    x.n,
    x.late,
    x.gmv,
    x.freight,
    x.paid,
    x.reviewed,
    x.stars,
  ]),
  z = rows.length + 5;
r(s, "B5:J" + z).values = [
  [
    "Period",
    "State",
    "Orders",
    "Late",
    "GMV",
    "Freight",
    "Paid",
    "Reviewed",
    "Stars",
  ],
  ...rows,
];
band(s, "B5:J5");
fmt(s, "F6:H" + z, cash);
fmt(s, "J6:J" + z, "0.00");
let source = (k) => "Source!$" + k + "$6:$" + k + "$" + z;
let months = [...new Set(rows.map((x) => x[0]))],
  last = months.length + 5;
r(m, "B5:I5").values = [
  ["Period", "GMV", "Orders", "Late", "Late rate", "Basket", "Freight", "Paid"],
];
band(m, "B5:I5");
months.forEach((v, i) => {
  let j = i + 6;
  val(m, "B" + j, v);
  for (let [k, b] of Object.entries({ C: "F", D: "D", E: "E", H: "G", I: "H" }))
    formula(
      m,
      k + j,
      "SUMIF(" + source("B") + ",B" + j + "," + source(b) + ")",
    );
  formula(m, "F" + j, 'IFERROR(E' + j + "/D" + j + ',"n.a.")');
  formula(m, "G" + j, "C" + j + "/D" + j);
});
fmt(m, "C6:C" + last, cash);
fmt(m, "G6:I" + last, cash);
fmt(m, "F6:F" + last, pct);
val(c, "B5", "State selection");
val(c, "C5", "All");
val(c, "D5", "All or two-letter code");
let states = [...new Set(rows.map((x) => x[1]))].sort();
r(c, "C5").dataValidation = {
  rule: { type: "list", values: ["All", ...states] },
};
for (let [i, [name, k, format]] of [
  ["Eligible orders", "D", num],
  ["Late orders", "E", num],
  ["Late share", '=IFERROR(C8/C7,"n.a.")', pct],
  ["Item GMV", "F", cash],
  ["Average basket", "=C10/C7", cash],
  ["Billed freight", "G", cash],
  ["Recorded payments", "H", cash],
  ["Reviewed orders", "I", num],
  ["Order-weighted score", "J", "0.00"],
].entries()) {
  let j = 7 + i;
  val(c, "B" + j, name);
  formula(
    c,
    "C" + j,
    k.startsWith("=")
      ? k.slice(1)
      : 'IF(C5="All",SUM(' +
          source(k) +
          "),SUMIF(" +
          source("C") +
          ",C5," +
          source(k) +
          "))" +
          (k == "J" ? "/C14" : ""),
  );
  fmt(c, "C" + j, format);
}
val(c, "B6", "Scope");
val(c, "C6", "Result");
band(c, "B6:C6");
val(c, "B17", "SLA scenario");
val(c, "C17", "Inputs / output");
band(c, "B17:C17");
for (let [j, label, x, style] of [
  [18, "Target late rate", 0.05, pct],
  [19, "Contact cost (BRL)", 8, cash],
  [20, "Assumed success", 0.3, pct],
  [21, "Needed on time", "MAX(0,C8-INT(C7*C18))", num],
  [22, "Required contacts", 'IF(C20>0,ROUNDUP(C21/C20,0),"Check input")', num],
  [23, "Spend within capacity", "MIN(C8,C22)*C19", cash],
  [
    24,
    "One contact per late order",
    'IF(C22>C8,"Infeasible","Feasible")',
    "General",
  ],
]) {
  val(c, "B" + j, label);
  if (typeof x == "number") val(c, "C" + j, x);
  else formula(c, "C" + j, x);
  fmt(c, "C" + j, style);
}
for (let a of ["C5", "C18:C20"])
  r(c, a).format = { fill: "#FFF2C9", font: { color: "#1652AE", bold: true } };
for (let a of ["C18", "C20"])
  r(c, a).dataValidation = {
    rule: {
      type: "decimal",
      operator: "between",
      formula1: 0.001,
      formula2: 1,
    },
  };
r(c, "C19").dataValidation = {
  rule: { type: "decimal", operator: "greaterThanOrEqual", formula1: 0 },
};
val(c, "E17", "Portfolio checks");
val(c, "F17", "SQL reference");
val(c, "G17", "Workbook");
val(c, "H17", "Tolerance 0.01");
band(c, "E17:H17");
for (let [i, [name, k, v]] of [
  ["Orders", "D", 96470],
  ["Late", "E", 6534],
  ["Merchandise", "F", 13220248.93],
  ["Freight", "G", 2198145.9],
  ["Paid", "H", 15421082.85],
].entries()) {
  let j = 18 + i;
  val(c, "E" + j, name);
  val(c, "F" + j, v);
  formula(c, "G" + j, "SUM(" + source(k) + ")");
  formula(c, "H" + j, "IF(ABS(G" + j + "-F" + j + ')<0.01,"PASS","FAIL")');
  fmt(c, "F" + j + ":G" + j, i > 1 ? cash : num);
}
r(c, "H18:H22").format.fill = pale;
r(c,"H18:H22").format.horizontalAlignment="center";
val(
  c,
  "E24",
  "Fees and profit are unknown. Contact costs and success rates are assumptions.",
);
val(
  c,
  "B26",
  "Source  •  Olist Brazilian E-Commerce Public Dataset on Kaggle  /  CC BY-NC-SA 4.0  /  Sep 2016 – Aug 2018",
);
let chart = c.charts.add("line", r(m, "B5:C" + last));
chart.title = "All states   /   Monthly GMV (BRL)";
chart.hasLegend = false;
chart.setPosition("E5", "I15");
let pivot = p.pivotTables.add("StateTrade", r(s, "B5:J" + z), r(p, "B5"));
pivot.rowHierarchies.add(pivot.hierarchies.getItem("State"));
for (let a of ["Orders", "Late", "GMV", "Freight"]) {
  let v = pivot.dataHierarchies.add(pivot.hierarchies.getItem(a));
  v.summarizeBy = "Sum";
  v.name = "Total " + a;
  v.numberFormat = ["Orders", "Late"].includes(a) ? num : cash;
}
pivot.layout.layoutType = "Tabular";
wb.recalculate();
console.log(
  r(c, "C7:C15").values,
  r(c, "H18:H22").values,
  r(p, "B5:F7").values,
);
await (await SpreadsheetFile.exportXlsx(wb)).save("Olist-Management.xlsx");
fs.writeFileSync(
  "proof/excel.png",
  new Uint8Array(
    await (
      await wb.render({
        sheetName: "Control",
        range: "A1:I26",
        scale: 1,
        format: "png",
      })
    ).arrayBuffer(),
  ),
);
