const names = [
    "Executive overview",
    "Sales & commercial",
    "Customer intelligence",
    "Supply chain",
    "Seller intelligence",
    "Product performance",
    "Geography",
    "Delivery risk",
    "Financial scenarios",
    "Quality & governance",
  ],
  $ = (id) => document.querySelector(id),
  n = (x) => x.toLocaleString("en-US"),
  f = (x) => (!Number.isFinite(x) ? "—" : x.toFixed(2)),
  pct = (x) => (Number.isFinite(x) ? f(x * 100) + "%" : "—"),
  br = (x) =>
    "R$ " +
    x.toLocaleString("en-US", {
      maximumFractionDigits: 2,
      minimumFractionDigits: 2,
    }),
  money = (x) =>
    x >= 1e6
      ? "R$ " + f(x / 1e6) + "M"
      : x >= 10000
        ? "R$ " + f(x / 1000) + "k"
        : br(x),
  sum = (a, k) => a.reduce((s, x) => s + x[k], 0),
  uniq = (a, k) => [...new Set(a.map((x) => x[k]))].sort(),
  ids = names.map((s) => s.split(" ")[0].toLowerCase()),
  link = (i, label) => '<a href="#' + ids[i] + '">' + label + " ↗</a>",
  table = (headers, rows) =>
    '<div class="scroll"><table><thead><tr>' +
    headers
      .split("|")
      .map((h) => "<th>" + h + "</th>")
      .join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (a) => "<tr>" + a.map((v) => "<td>" + v + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>",
  panel = (h, p, v = "") =>
    "<section><h2>" + h + "</h2><p>" + p + "</p>" + v + "</section>",
  grid = (a, b) => '<div class="grid">' + a + b + "</div>",
  note = (t) => '<div class="notice">' + t + "</div>",
  cards = (...a) =>
    '<div class="cards">' +
    a
      .map(
        ([k, v, t]) =>
          "<article><span>" +
          k +
          "</span><strong>" +
          v +
          "</strong><i>" +
          t +
          "</i></article>",
      )
      .join("") +
    "</div>",
  select = (id, a, s) =>
    '<select aria-label="' +
    id +
    '" id="' +
    id +
    '">' +
    a
      .map(
        (k) => "<option " + (k === s ? "selected" : "") + ">" + k + "</option>",
      )
      .join("") +
    "</select>",
  bars = (a, k, v, fmt = n, col = "#10877e") =>
    '<div class="bars">' +
    a
      .map(
        (r) =>
          '<div class="bar" title="' +
          r[k] +
          " • " +
          fmt(r[v]) +
          '"><span>' +
          r[k] +
          '</span><div class="track"><div style="width:' +
          (100 * r[v]) / Math.max(...a.map((x) => x[v]), 0.00001) +
          "%;background:" +
          col +
          '"></div></div><b>' +
          fmt(r[v]) +
          "</b></div>",
      )
      .join("") +
    "</div>";
function trend(a, k, fmt) {
  let max = Math.max(...a.map((x) => x[k]), 1),
    X = (i) => 65 + (i * 490) / Math.max(a.length - 1, 1),
    Y = (r) => 215 - (r[k] / max) * 190,
    points = a.map((r, i) => X(i) + "," + Y(r)).join(" ");
  return (
    '<svg class="chart" viewBox="0 0 590 255" role="img" aria-label="Observed monthly trend">' +
    [0, 0.5, 1]
      .map(
        (t) =>
          '<path d="M65 ' +
          (215 - t * 190) +
          'h492" stroke="#dae4eb" stroke-dasharray="4 4"/><text x="0" y="' +
          (219 - t * 190) +
          '">' +
          (k == "rate"
            ? pct(t * max)
            : Intl.NumberFormat("en", { notation: "compact" }).format(
                t * max,
              )) +
          "</text>",
      )
      .join("") +
    '<polygon fill="#17a39419" points="65,215 ' +
    points +
    " " +
    X(a.length - 1) +
    ',215"/><polyline fill="none" stroke="#07847a" stroke-width="3" points="' +
    points +
    '"/>' +
    a
      .map(
        (r, i) =>
          '<circle cx="' +
          X(i) +
          '" cy="' +
          Y(r) +
          '" r="4.5" fill="#07847a"><title>' +
          r.ym +
          " • " +
          fmt(r[k]) +
          "</title></circle>" +
          (i % Math.ceil(a.length / 5) == 0
            ? '<text text-anchor="middle" x="' +
              X(i) +
              '" y="244">' +
              r.ym +
              "</text>"
            : ""),
      )
      .join("") +
    "</svg>"
  );
}
function group(a, key) {
  return uniq(a, key).map((v) => {
    let b = a.filter((r) => r[key] == v),
      t = Object.fromEntries(
        [
          "n",
          "late",
          "gmv",
          "freight",
          "paid",
          "stars",
          "reviewed",
          "transit",
          "valid",
          "dispatch",
          "err",
        ].map((k) => [k, sum(b, k)]),
      );
    return { ...t, [key]: v, rate: t.late / t.n };
  });
}
let D,
  state = "All states",
  year = "All years",
  metric = "GMV",
  scenario = [5, 12, 8, 30];
function draw() {
  let i = Math.max(0, ids.indexOf(location.hash.slice(1))),
    A = D.audit[0],
    R = D.risk,
    global = [0, 1, 3, 6, 8].includes(i),
    base = D.periods.filter(
      (r) => year == "All years" || r.ym.startsWith(year),
    ),
    a = base.filter((r) => state == "All states" || r.state == state),
    m = group(a, "ym"),
    regions = group(base, "state").sort((x, y) => y.gmv - x.gmv),
    tot = (k) => sum(a, k),
    N = tot("n"),
    L = tot("late"),
    G = tot("gmv"),
    F = tot("freight"),
    S = tot("stars") / tot("reviewed"),
    T = tot("transit") / tot("valid"),
    out = "",
    chart = () =>
      panel(
        "Purchase trend",
        "Observed months only · hover over a point for values",
        select("metric", ["GMV", "Orders", "Late share"], metric) +
          trend(
            m,
            ...{
              GMV: ["gmv", br],
              Orders: ["n", n],
              "Late share": ["rate", pct],
            }[metric],
          ),
      ),
    top = () =>
      cards(
        ["Merchandise", money(G), n(N) + " eligible orders"],
        ["Average basket", br(G / N), "Items only"],
        ["Late share", pct(L / N), n(L) + " past promise"],
        [
          "Review score",
          f(S) + " / 5",
          n(tot("reviewed")) + " reviewed orders",
        ],
      );
  $("nav").innerHTML = names
    .map(
      (x, j) =>
        '<a href="#' +
        ids[j] +
        '" class="' +
        (i === j ? "active" : "") +
        '"><b>' +
        String(j + 1).padStart(2, "0") +
        "</b>" +
        x +
        "</a>",
    )
    .join("");
  $("h1").textContent = names[i];
  $("#crumb").textContent =
    "COMMERCE   /   " + (i + 1) + " OF 10     •     HISTORICAL";
  $("#tools").innerHTML = global
    ? select("year", ["All years", "2016", "2017", "2018"], year) +
      select("state", ["All states", ...uniq(base, "state")], state) +
      '<button id="reset">Reset</button>'
    : '<span class="badge">Full historical sample</span>';
  let all = "<b>Full sample</b> · ",
    regionTable = () =>
      table(
        "State|GMV|Orders|Late|Late share|Freight / order|Review",
        regions.map((r) => [
          '<button data-s="' + r.state + '">' + r.state + " ↗</button>",
          br(r.gmv),
          n(r.n),
          n(r.late),
          pct(r.rate),
          br(r.freight / r.n),
          f(r.stars / r.reviewed),
        ]),
      );
  if (i === 0)
    out =
      top() +
      grid(
        chart(),
        panel(
          "Service pressure",
          "Late orders by destination · selected scope",
          bars(
            group(a, "state")
              .sort((x, y) => y.late - x.late)
              .slice(0, 7),
            "state",
            "late",
            n,
            "#dc7c44",
          ) +
            "<p>" +
            link(6, "Inspect state performance") +
            "</p>",
        ),
      ) +
      note(
        "<b>Operations brief</b> &nbsp; " +
          (tot("valid")
            ? "Average transit took " +
              f(T) +
              " days after handoff. Purchase to handoff averaged " +
              f(tot("dispatch") / tot("valid")) +
              " days. "
            : "No usable handoffs here. ") +
          link(3, "Compare routes"),
      ) +
      panel(
        "Monthly control totals",
        "Separate merchandise from billed freight and recorded payments.",
        table(
          "Month|Orders|GMV|Freight|Paid¹|Late share",
          m
            .slice()
            .reverse()
            .map((r) => [
              r.ym,
              n(r.n),
              br(r.gmv),
              br(r.freight),
              br(r.paid),
              pct(r.rate),
            ]),
        ) +
          "<p>¹ Missing payments contribute zero to sums. " +
          link(9, "See exceptions") +
          "</p>",
      );
  if (i === 1)
    out =
      top() +
      grid(
        chart(),
        panel(
          "Payment mix",
          "Full sample · split tenders may span methods",
          bars(D.payments, "method", "gross", money) +
            table(
              "Method|Entries|Orders",
              D.payments.map((r) => [r.method, n(r.entries), n(r.orders)]),
            ),
        ),
      ) +
      panel(
        "Seasonal comparison",
        "GMV by calendar month in the selected scope. Partial years limit comparisons.",
        table(
          "Month|2016|2017|2018",
          Array.from({ length: 12 }, (_, j) => [
            new Date(2020, j, 1).toLocaleString("en", { month: "long" }),
            ...[2016, 2017, 2018].map((y) => {
              let r = m.find(
                (x) => x.ym === y + "-" + String(j + 1).padStart(2, "0"),
              );
              return r ? br(r.gmv) : "—";
            }),
          ]),
        ),
      );
  if (i === 2) {
    let q = D.rfm,
      repeat = sum(
        q.filter((x) => x.segment.startsWith("Repeat")),
        "buyers",
      );
    out =
      cards(
        ["Distinct buyers", n(A.customers), "Unique customer ID"],
        ["Repeat buyers", n(repeat), pct(repeat / A.customers) + " of buyers"],
        [
          "Observed GMV / buyer",
          br(sum(q, "gmv") / A.customers),
          "Censored lifetime proxy",
        ],
        ["Rating gap", f(D.welch.gap), "Late minus on time"],
      ) +
      panel(
        "Recency, frequency & monetary value",
        "Snapshot at last eligible purchase. Repeat first, then recent ≤90 days. High value starts at R$300.",
        table(
          "Segment|Buyers|Orders|GMV|GMV / buyer|Days since last",
          q.map((r) => [
            r.segment,
            n(r.buyers),
            n(r.orders),
            money(r.gmv),
            br(r.observed),
            f(r.days),
          ]),
        ),
      ) +
      panel(
        "Acquisition cohorts",
        "First observed eligible purchase. Each cell shows buyers active again in that calendar month. Dash indicates a month outside coverage.",
        table(
          "Cohort|New buyers|M+1|M+2|M+3|M+6|M+12",
          uniq(D.cohort, "cohort").map((k) => {
            let b = D.cohort.filter((x) => x.cohort == k);
            return [
              k,
              n(b[0].initial),
              ...[1, 2, 3, 6, 12].map((t) => {
                let d = new Date(k + "-01");
                d.setUTCMonth(d.getUTCMonth() + t);
                let z = d.toISOString().slice(0, 7);
                return z > A.last.slice(0, 7)
                  ? "—"
                  : pct((b.find((x) => x.ym == z)?.buyers || 0) / b[0].initial);
              }),
            ];
          }),
        ),
      ) +
      panel(
        "Delivery and feedback",
        "Welch 95% interval for the mean gap [" +
          D.welch.ci.map(f).join(", ") +
          "], p < 0.001. Association only. Portuguese stems “atras” or “demor” flag possible delay mentions. Comments are self-selected.",
        table(
          "Timing|Mean|Reviewed|With text|Flagged",
          D.stages.map((x, j) => [
            j ? "Late" : "On time",
            f(x.score),
            n(x.reviewed),
            n(D.comments[j].comments),
            pct(D.comments[j].mentions / D.comments[j].comments),
          ]),
        ),
      );
  }
  if (i === 3)
    out =
      cards(
        ["On time", pct(1 - L / N), n(N - L) + " orders"],
        [
          "Handoff",
          tot("valid") ? f(tot("dispatch") / tot("valid")) + " d" : "—",
          "From purchase",
        ],
        [
          "Transit",
          tot("valid") ? f(T) + " d" : "—",
          n(tot("valid")) + " usable",
        ],
        ["Promise MAE", f(tot("err") / N) + " d", "Absolute error"],
      ) +
      panel(
        "Distance & service",
        "All years and states · single-seller orders · ZIP centroid distance proxy in km · billed freight per order",
        table(
          "Kilometres|Orders|Freight|Late share|Transit days|Review",
          D.distance.map((r) => [
            r.band,
            n(r.n),
            br(r.freight),
            pct(r.late / r.n),
            f(r.transit),
            f(r.score),
          ]),
        ),
      ) +
      panel(
        "Lane investigation",
        "Selected destination · single seller · ≥100 observed orders per route in full sample. Route detail uses all years.",
        table(
          "Lane|Orders|Late|Late share|Handoff d|Transit d|Freight",
          D.lanes
            .filter((r) => state == "All states" || r.route.endsWith(state))
            .map((r) => [
              r.route,
              n(r.n),
              n(r.late),
              pct(r.late / r.n),
              f(r.dispatch),
              f(r.transit),
              br(r.freight),
            ]),
        ),
      ) +
      note(
        all +
          "Median transit was 26.20 days on late deliveries versus 6.95 on time. Audit carrier scans and route mix before assigning responsibility.",
      );
  if (i === 4) {
    let q = D.sellers.filter((x) => x.n >= 50).sort((a, b) => b.late - a.late),
      p = D.sellers.findIndex((x) => x.share >= 0.8) + 1;
    out =
      note(
        "<b>" +
          p +
          " sellers</b> account for the first 80% of merchandise value when ordered by GMV. Investigate high late volumes alongside rates and order mix.",
      ) +
      panel(
        "Seller scorecards",
        "≥50 eligible orders · one observation per seller and order. Shared orders inherit the same rating and outcome.",
        '<input id="search" placeholder="Find seller by ID" aria-label="Seller ID">' +
          table(
            "Seller ID|Origin|GMV rank|Orders|Late|Late share|GMV|Review|Reviewed|Handoff d",
            q.map((x) => [
              "<details><summary>" +
                x.seller_id.slice(0, 10) +
                "</summary>" +
                x.seller_id +
                "</details>",
              x.origin,
              x.rank,
              n(x.n),
              n(x.late),
              pct(x.late / x.n),
              br(x.gmv),
              f(x.score),
              n(x.reviewed),
              f(x.dispatch),
            ]),
          ),
      );
  }
  if (i === 5) {
    let t = (a) =>
      table(
        "Category / ID|GMV|Items|Orders|Late share|Rating|Reviewed",
        a.map((x) => [
          x.product_id || x.category,
          br(x.gmv),
          n(x.units),
          n(x.n),
          pct(x.late / x.n),
          f(x.score),
          n(x.reviewed),
        ]),
      );
    out =
      grid(
        panel(
          "Category leaders",
          "GMV · top eight",
          bars(D.categories.slice(0, 8), "category", "gmv", money),
        ),
        panel(
          "Merchandise mix",
          "Category GMV adds across lines. Orders can include multiple products. Ratings describe the whole order.",
          select("cat", ["All categories", ...uniq(D.categories, "category")]) +
            "<p>Choose a category to filter both tables below.</p>",
        ),
      ) + '<div id="items"></div>';
    $("#app").innerHTML = out;
    let update = () => {
      let test = (x) =>
        $("#cat").value == "All categories" || x.category == $("#cat").value;
      $("#items").innerHTML =
        panel(
          "Category performance",
          "Eligible purchases",
          t(D.categories.filter(test)),
        ) +
        panel(
          "Product leaders",
          "Top 100 by overall GMV. A category can have no products in this list.",
          t(D.products.filter(test)),
        );
    };
    $("#cat").onchange = update;
    update();
    return;
  }
  if (i === 6)
    out =
      top() +
      panel(
        "Destination comparison",
        "All destinations in the chosen year. Select a state to open its executive summary.",
        regionTable(),
      );
  if (i === 7) {
    const h = R.handoff,
      w = R.rolling,
      v = w.test,
      labels = {
        constant: "Historical rate",
        recent: "Last 28 days",
        remaining: "Days left",
        rule_shift: "Days left · adjusted",
        boost: "Boosting",
        shifted: "Boosting · adjusted",
        expanding: "Historical rate",
        logit: "Logistic",
        adjusted: "Logistic · prior shift",
        centered: "Logistic · centred",
        damped: "Logistic · damped",
      };
    const scores = (a) =>
      table(
        "Approach|Brier ↓|AUC ↑|Avg precision ↑|Mean forecast",
        Object.entries(a)
          .sort((a, b) => a[1].brier - b[1].brier)
          .map(([k, x]) => [
            labels[k],
            x.brier.toFixed(5),
            x.auc.toFixed(3),
            x.ap.toFixed(3),
            pct(x.mean),
          ]),
      );
    const deciles = (a) =>
      table(
        "Decile|Orders|Predicted|Observed|Late",
        a.map((b, j) => [j + 1, n(b.n), pct(b.pred), pct(b.actual), b.late]),
      );
    const folds = h.folds.slice(-3),
      a = h.scores.shifted;
    out =
      note(
        "<b>Decision · pilot only.</b> The adjusted deadline rule gave the lowest Brier score. Boosting ranked cases better than that rule. Neither result establishes savings or future performance.",
      ) +
      cards(
        ["Carrier handoffs", n(h.n), "Jun–Aug 2018 · " + h.late + " late"],
        [
          "Adjusted boosting",
          a.brier.toFixed(5),
          "28-day rate " + h.scores.recent.brier.toFixed(5),
        ],
        ["ROC AUC", a.auc.toFixed(3), "Average precision " + a.ap.toFixed(3)],
        [
          "Top decile recall",
          pct(h.capture),
          h.bands[0].late + " of " + h.late + " late cases",
        ],
      ) +
      panel(
        "At carrier handoff",
        "Only parcels handed over before arrival and by the promised date. The model uses elapsed time and remaining days. Adjusted estimates use prior odds from deadlines in the previous 28 days.",
        scores(h.scores),
      ) +
      grid(
        panel(
          "Monthly comparison",
          "Brier score · lower is better. Each model refits on prior expired promises.",
          table(
            "Month|Orders|Late|28 days|Rule¹|Boost¹",
            folds.map((x) => [
              x.month,
              n(x.n),
              x.late,
              ...["recent", "rule_shift", "shifted"].map((k) =>
                x.scores[k].brier.toFixed(5),
              ),
            ]),
          ) +
            "<p>¹ Adjusted for recent prevalence. These months were previously inspected.</p>",
        ),
        panel(
          "Uncertainty",
          "Paired 95% bootstrap interval for improvement over the 28-day baseline, resampling handoff weeks.",
          "<h2>" +
            h.ci.recent.map((z) => z.toFixed(5)).join(" to ") +
            "</h2><p>Zero falls inside this interval. Keep prospective alerts disabled until a new time window confirms improvement.</p>",
        ),
      ) +
      panel(
        "Where predictions drift",
        "Adjusted boosting · highest score first. Inspect the gap between predicted and observed late shares.",
        deciles(h.bands),
      ) +
      panel(
        "At checkout",
        "Separate population · " +
          n(v.n) +
          " purchases in June–August 2018. January–April validation selected logistic regression. Its ranking improved, while its probabilities still trail the recent-rate baseline.",
        scores(v.scores) +
          "<details><summary>Original frozen model and checkout calibration</summary><p>Original gradient boosting AUC " +
          R.auc.toFixed(3) +
          ", Brier " +
          R.brier.toFixed(5) +
          " versus constant " +
          R.baseline.toFixed(5) +
          ". Top decile recall " +
          pct(R.capture) +
          " versus " +
          pct(v.capture) +
          " for rolling logistic regression.</p>" +
          deciles(v.bands) +
          "</details>",
      ) +
      note(
        "All results use historical completed deliveries. Timing, selection and end-of-sample censoring affect these estimates. The two decision points have different eligible populations.",
      );
  }
  if (i === 8)
    out =
      grid(
        panel(
          "Scenario assumptions",
          "Illustrative only · adjust the sliders to stress-test the selected scope.",
          [
            "Target late share (%)",
            "Assumed fee on GMV (%)",
            "Cost per contact (R$)",
            "Success per contact (%)",
          ]
            .map(
              (s, j) =>
                "<label>" +
                s +
                ' <b id="v' +
                j +
                '"></b><input type="range" min="' +
                (j == 3 ? 1 : 0) +
                '" max="' +
                [20, 30, 50, 100][j] +
                '" value="' +
                scenario[j] +
                '" aria-label="' +
                s +
                '" data-i="' +
                j +
                '"></label>',
            )
            .join(""),
        ),
        panel(
          "Feasibility",
          "One contact per late order at most. Perfect targeting is an optimistic assumption.",
          '<div id="calc"></div>',
        ),
      ) +
      note(
        "The fee is illustrative. No actual marketplace revenue, profit, cost savings or causal intervention effect is observed.",
      );
  if (i === 9)
    out =
      cards(
        [
          "Source orders",
          n(D.sources["olist_orders_dataset.csv"].rows),
          "All statuses",
        ],
        ["Delivered", n(A.delivered), "Status flag"],
        ["Eligible", n(A.delivered - 8), "8 missing dates"],
        ["Stage exclusions", n(A.invalid_stage), "Missing or out of order"],
      ) +
      panel(
        "Data contracts",
        "Delivered status with arrival and promise. Late means arrival date after promise date, using recorded local calendar dates. Review scores average within order before aggregation.",
        table(
          "Input|Rows|SHA-256 prefix",
          Object.entries(D.sources).map(([k, v]) => [
            k,
            n(v.rows),
            v.sha256.slice(0, 16),
          ]),
        ),
      ) +
      panel(
        "Reconciliation exceptions",
        "Payment variances have no assigned cause. One missing payment is excluded from the matched difference. Missing geocodes remain unknown.",
        table("Control|Result", [
          ["No recorded payment", A.missing_paid],
          ["Payments differing from items + freight", A.payment_deltas],
          ["Matched difference", br(A.matched_gap)],
          ["Multi-seller orders", n(A.multi)],
          [
            "Unknown distance / seller-order pairs",
            n(A.missing_km) + " / " + n(A.pairs),
          ],
          [
            "Late lines / late seller-order pairs",
            n(A.late_lines) + " / " + n(A.late_pairs),
          ],
        ]),
      );
  $("#app").innerHTML = out;
  if (global) {
    $("#year").onchange = (e) => {
      year = e.target.value;
      state = "All states";
      draw();
    };
    $("#state").onchange = (e) => {
      state = e.target.value;
      draw();
    };
    $("#reset").onclick = () => {
      year = "All years";
      state = "All states";
      metric = "GMV";
      draw();
    };
  }
  if ($("#metric"))
    $("#metric").onchange = (e) => {
      metric = e.target.value;
      draw();
    };
  document.querySelectorAll("[data-s]").forEach(
    (b) =>
      (b.onclick = () => {
        state = b.dataset.s;
        location.hash = ids[0];
      }),
  );
  if (i === 4)
    $("#search").oninput = (e) =>
      document
        .querySelectorAll("tbody tr")
        .forEach(
          (r) =>
            (r.hidden = !r.cells[0].textContent.includes(
              e.target.value.trim().toLowerCase(),
            )),
        );
  if (i === 8) {
    function calc() {
      scenario.forEach((v, j) => ($("#v" + j).textContent = v));
      let [t, h, c, p] = scenario,
        g = Math.max(0, L - Math.floor((N * t) / 100)),
        u = Math.ceil((g * 100) / p);
      $("#calc").innerHTML =
        table("Scenario|Value", [
          ["Modelled fees", br((G * h) / 100)],
          ["Late orders to prevent", n(g)],
          ["Contacts needed", n(u)],
          ["Spend at feasible volume", br(Math.min(u, L) * c)],
          [
            "Expected remaining late share",
            pct((L - (Math.min(u, L) * p) / 100) / N),
          ],
        ]) +
        '<p class="warn">' +
        (u > L
          ? "Infeasible at assumed success rate"
          : "Within assumed contact capacity") +
        "</p>";
    }
    document.querySelectorAll("input").forEach(
      (e) =>
        (e.oninput = () => {
          scenario[e.dataset.i] = +e.value;
          calc();
        }),
    );
    calc();
  }
}
fetch("data.json")
  .then((r) => r.json())
  .then((x) => {
    D = x;
    draw();
    window.onhashchange = () => {
      draw();
      window.scrollTo(0, 0);
      $("nav .active").scrollIntoView({ block: "nearest", inline: "nearest" });
    };
  })
  .catch((e) => {
    $("#app").textContent =
      "Unable to display report. Serve the web folder over HTTP.";
    console.error(e);
  });
