# Power BI Report Implementation Specification
## Olist Late Deliveries and Customer Reviews

**Note:** Power BI Desktop was unavailable for this rebuild. This specification provides the complete semantic model, DAX measures, Power Query transformations, and report layout for implementation in Power BI Desktop.

---

## 1. Data Model

### 1.1 Source Tables (imported from PostgreSQL view or direct CSV)

| Table | Source | Row Count | Key Columns |
|-------|--------|-----------|-------------|
| `DimDate` | Generated calendar | ~1,100 | date_key, year, quarter, month, month_name, day, day_name, week, is_weekend |
| `DimCustomer` | From `olist.customers` + aggregation | ~100K | customer_id, segment, city, state |
| `DimProduct` | From `olist.products` + translation | ~50K | product_id, category, weight_g |
| `DimSeller` | Aggregated from `order_items` | ~5K | seller_id, city, state, late_rate |
| `FactOrders` | From `olist.fact_orders` | ~100K | order_id, item_id, price, freight, timestamps |

### 1.2 Relationships (many-to-one, cross-filter direction: single)

- `DimDate.date_key` → `FactOrders.order_purchase_timestamp` (month granularity)
- `DimCustomer.customer_id` → `FactOrders.customer_id`
- `DimProduct.product_id` → `FactOrders.product_id`
- `DimSeller.seller_id` → `FactOrders.seller_id`

**Note:** The fact table grain is one row per order-item. Customer/Seller dimensions are many-to-one from fact.

### 1.3 Calendar Table (DimDate)

Populate with a generate series for the analysis period. Key columns:

| Column | Data Type | Description |
|--------|-----------|-------------|
| `date_key` | DATE (PK) | Unique date identifier |
| `full_date` | DATE | The actual date |
| `year` | INTEGER | Calendar year (2016-2018) |
| `quarter` | INTEGER | Quarter of year (1-4) |
| `month` | INTEGER | Month number (1-12) |
| `month_name` | STRING | "January", "February", etc. |
| `day` | INTEGER | Day of month (1-31) |
| `day_name` | STRING | "Monday", "Tuesday", etc. |
| `week` | INTEGER | ISO week number |
| `is_weekend` | BOOLEAN | TRUE if Saturday or Sunday |
| `is_holiday` | BOOLEAN | FALSE by default (can be extended) |

DAX calculated column for month name:
```DAX
Month Name = FORMAT('DimDate'[full_date], "MMMM")
```

DAX calculated column for day name:
```DAX
Day Name = FORMAT('DimDate'[full_date], "dddd")
```

DAX calculated column for is_weekend:
```DAX
Is Weekend = WEEKDAY('DimDate'[full_date], 2) >= 6
```

---

## 2. DAX Measures

### 2.1 Core KPI Measures

```DAX
-- Total Merchandise Sales (BRL)
Total Merchandise Sales = 
SUM(FactOrders[price])

-- Total Orders (distinct)
Total Orders = 
COUNTROWS (VALUES (FactOrders[order_id]))

-- Average Order Value
Average Order Value = 
 DIVIDE ( [Total Merchandise Sales], [Total Orders] )

-- Monthly Sales Growth ( YoY )
Monthly Sales Growth = 
VAR CurrentMonth = MAX ( DimDate[year] ) * 12 + MAX ( DimDate[month] )
VAR PriorMonth = CurrentMonth - 1
RETURN
    DIVIDE (
        CALCULATE ( [Total Merchandise Sales], DimDate[month] = CurrentMonth ),
        CALCULATE ( [Total Merchandise Sales], DimDate[month] = PriorMonth ) - 1
    ) * 100

-- On-Time Delivery Percentage
On-Time Delivery Percentage = 
VAR Total = CALCULATE ( COUNTROWS ( FactOrders ) )
VAR Late = CALCULATE ( 
    COUNTROWS ( FactOrders ), 
    FactOrders[order_estimated_delivery_date] < FactOrders[order_delivered_customer_date]
) -- Note: requires order_delivered_carrier_date logic adjustment
RETURN
    DIVIDE ( Total - Late, Total ) * 100

-- Late Delivery Percentage
Late Delivery Percentage = 
VAR Total = CALCULATE ( COUNTROWS ( FactOrders ) )
VAR Late = CALCULATE ( 
    COUNTROWS ( FactOrders ), 
    FactOrders[order_estimated_delivery_date] < FactOrders[order_delivered_customer_date]
)
RETURN
    DIVIDE ( Late, Total ) * 100

-- Average Review Score
Average Review Score = 
AVERAGEX ( 
    VALUES ( FactOrders[order_id] ), 
    CALCULATE ( AVERAGE ( Reviews[review_score] ) )
)

-- Repeat Customer Percentage
Repeat Customer Percentage = 
VAR TotalCustomers = CALCULATE ( COUNTROWS ( VALUES ( FactOrders[customer_id] ) ) )
VAR RepeatCustomers = 
    CALCULATE (
        COUNTROWS ( VALUES ( FactOrders[customer_id] ) ),
        FactOrders[order_count] > 1
    )
RETURN
    DIVIDE ( RepeatCustomers, TotalCustomers ) * 100

-- Seller Late-Order Rate
Seller Late-Order Rate = 
VAR TotalSellerOrders = 
    CALCULATE ( 
        COUNTROWS ( VALUES ( FactOrders[order_id] ) ),
        ALL ( DimSeller )
    )
VAR LateSellerOrders = 
    CALCULATE ( 
        COUNTROWS ( VALUES ( FactOrders[order_id] ) ),
        FactOrders[late] = 1,
        ALL ( DimSeller )
    )
RETURN
    DIVIDE ( LateSellerOrders, TotalSellerOrders ) * 100
```

### 2.2 Time-Intelligence Measures

```DAX
-- Year-to-Date Sales
YTD Sales = 
CALCULATE ( 
    [Total Merchandise Sales], 
    DATESYTD ( DimDate[full_date] )
)

-- Quarter-to-Date Sales
QTD Sales = 
CALCULATE ( 
    [Total Merchandise Sales], 
    DATESQTD ( DimDate[full_date] )
)

-- Rolling 3-Month Moving Average
3-Month Moving Average = 
VAR CurrentMonth = MAX ( DimDate[year] ) * 12 + MAX ( DimDate[month] )
RETURN
    CALCULATE (
        [Total Merchandise Sales],
        FILTER (
            ALLSELECTED ( DimDate ),
            DimDate[year] * 12 + DimDate[month] IN 
                { CurrentMonth - 2, CurrentMonth - 1, CurrentMonth }
        )
    ) / 3
```

### 2.3 Drill-Through Measures

```DAX
-- Drill-through: Orders with late delivery
Late Delivery Orders = 
FILTER ( 
    FactOrders, 
    FactOrders[late] = 1 
)

-- Drill-through: Seller performance
Seller Performance = 
TOPN ( 
    10, 
    VALUES ( DimSeller[seller_id] ), 
    [Seller Late-Order Rate], 
    DESC
)
```

---

## 3. Power Query Transformations

### 3.1 DimDate Generation (Power Query M script)

```m
let
    Source = List.Dates(
        #date(2016, 1, 1),
        1096,  -- 3 years * 365 days (approx); adjust for actual dataset range
        #duration(1,0,0,0)
    ),
    #"Converted to Table" = Table.fromList(
        Source,
        {{"full_date"}}
    ),
    #"Added Year" = Table.AddColumn(
        #"Converted to Table",
        "year",
        each Date.Year ([full_date]),
        type integer
    ),
    #"Added Quarter" = Table.AddColumn(
        #"Added Year",
        "quarter",
        each Date.QuarterOfYear ([full_date]),
        type integer
    ),
    #"Added Month" = Table.AddColumn(
        #"Added Quarter",
        "month",
        each Date.Month ([full_date]),
        type integer
    ),
    #"Added Month Name" = Table.AddColumn(
        #"Added Month",
        "month_name",
        each Date.ToText ([full_date], "MMMM"),
        type text
    ),
    #"Added Day" = Table.AddColumn(
        #"Added Month Name",
        "day",
        each Date.Day ([full_date]),
        type integer
    ),
    #"Added Day Name" = Table.AddColumn(
        #"Added Day Name",
        "day_name",
        each Date.ToText ([full_date], "dddd"),
        type text
    ),
    #"Added Week" = Table.AddColumn(
        #"Added Day Name",
        "week",
        each Date.WeekOfYear ([full_date], 1),
        type integer
    ),
    #"Added Is Weekend" = Table.AddColumn(
        #"Added Week",
        "is_weekend",
        each Date.DayOfWeek ([full_date]) >= 5,
        type logical
    ),
    #"Removed Columns" = Table.RemoveColumns(
        #"Added Is Weekend",
        {"full_date"}
    ),
    Renamed = Table.RenameColumns(
        #"Removed Columns",
        {{"year", "Year"}, {"quarter", "Quarter"}, {"month", "Month"}, {"month_name", "Month Name"}, 
         {"day", "Day"}, {"day_name", "Day Name"}, {"week", "Week"}, {"is_weekend", "Is Weekend"}}
    )
in
    Renamed
```

### 3.2 Fact Orders from CSV (Power Query M)

Key steps:
1. Import all five CSV files: `olist_orders_dataset.csv`, `olist_order_items_dataset.csv`, `olist_customers_dataset.csv`, `olist_products_dataset.csv`, `olist_order_reviews_dataset.csv`.
2. Trim whitespace from join keys (`order_id`, `seller_id`, `product_id`, `customer_id`).
3. Convert date columns to `datetime` type.
4. Calculate `late` flag: `if [order_delivered_customer_date] > [order_estimated_delivery_date] then 1 else 0`.
5. Merge queries for reviews (group by order_id, average review_score).
6. Merge queries for sellers (distinct order_id, seller_id from items).
7. Remove rows where `order_status != 'delivered'` from the fact table (or keep all and filter in measures).

### 3.3 Sample Power Query Code for Late Flag

```m
let
    Source = Csv.Document(File.Contents("C:\\path\\to\\olist\\orders.csv"), [Encoding=1252]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllHeaders=true]),
    #"Changed Type" = Table.TransformColumnTypes(
        #"Promoted Headers",
        {
            {"order_id", type text},
            {"order_customer_id", type text},
            {"order_status", type text},
            {"order_purchase_timestamp", type datetime},
            {"order_delivered_customer_date", type datetime},
            {"order_estimated_delivery_date", type datetime},
            {"order_delivered_carrier_date", type datetime}
        }
    ),
    #"Added Late Flag" = Table.AddColumn(
        #"Changed Type",
        "late",
        each if [order_delivered_customer_date] > [order_estimated_delivery_date] then 1 else 0,
        type integer
    )
in
    #"Added Late Flag"
```

---

## 4. Report Page Layout

### Page 1: Executive Overview
- **Top KPIs (card visuals):**
  - Total Merchandise Sales (currency format, BRL)
  - Total Orders (integer)
  - Average Order Value (currency)
  - On-Time Delivery % (percentage)
  - Late Delivery % (percentage)
  - Average Review Score (1 decimal)
  - Repeat Customer % (percentage)
  - Seller Late-Order Rate (percentage)
- **Chart: Monthly Sales Trend** - Line chart with DimDate on axis, Total Merchandise Sales as value. Include slicer for year selection.
- **Chart: Sales by Category** - Donut chart with DimProduct[category] on legend, Total Merchandise Sales as value.
- **Chart: Top 10 Sellers by Late Rate** - Bar chart sorted descending, DimSeller[seller_id] on axis, [Seller Late-Order Rate] as value.

### Page 2: Customer and Cohort Analytics
- **Table: Customer Cohort Retention** - Rows: cohort_month, cohort_size, active_customers, retention_pct.
- **Slicer: Cohort Year** - Filter by year of first purchase.
- **Chart: Repeat Purchase Rate by Segment** - Bar chart, DimCustomer[segment] on axis, Repeat Customer % as value.
- **Chart: Customer Lifetime Value Distribution** - Histogram or column chart.

### Page 3: Delivery and Logistics Performance
- **Chart: Delivery Timing Comparison** - Grouped column chart:
  - X-axis: On-time vs Late
  - Y-axis: Median purchase-to-carrier days, Median carrier-to-customer days
  - Series: Purchase-to-Carrier Days (median), Carrier-to-Customer Days (median)
- **Table: Monthly Delivery Metrics** - Rows: purchase_month, eligible_orders, usable_orders, median_purchase_to_carrier_days, median_carrier_to_customer_days.
- **Slicer: Month/Year** - Filter the delivery metrics.

### Page 4: Seller and Product Performance
- **Table: Seller Performance Ranking** - Rows: seller_id, seller_city, seller_state, total_orders, total_revenue, late_rate.
  - Top N: 20 (filtered by total_orders >= 50)
- **Chart: Product Category Contribution (Pareto)** - Descending bar chart with cumulative line.
  - X-axis: Category (ordered by total revenue descending).
  - Y-axis left: Total Revenue (BRL).
  - Y-axis right: Cumulative Revenue %.
  - Include Pareto (80/20) line.
- **Chart: Top 10 Products by Revenue** - Column chart, DimProduct[product_name] on axis, SUM(FactOrders[price]) as value.

### Cross-Page Interactions
- All pages use the same slicers: Year, Month, Quarter.
- Drill-through on seller_id or product_id opens a custom page showing detailed metrics for the selected item.
- Report tooltips on visuals show supplementary data (e.g., hovering over a seller shows their order volume and late rate summary).

---

## 5. DAX Measure Dictionary

| Measure Name | Description | Category |
|--------------|-------------|----------|
| Total Merchandise Sales | SUM(FactOrders[price]) | Sales |
| Total Orders | COUNTROWS(VALUES(FactOrders[order_id])) | Sales |
| Average Order Value | DIVIDE([Total Merchandise Sales], [Total Orders]) | Sales |
| On-Time Delivery % | DIVIDE(Total - Late, Total) * 100 | Delivery |
| Late Delivery % | DIVIDE(Late, Total) * 100 | Delivery |
| Average Review Score | AVERAGEX(VALUES(FactOrders[order_id]), CALCULATE(AVERAGE(Reviews[review_score]))) | Reviews |
| Repeat Customer % | DIVIDE(RepeatCustomers, TotalCustomers) * 100 | Customers |
| Seller Late-Order Rate | DIVIDE(LateSellerOrders, TotalSellerOrders) * 100 | Sellers |
| YTD Sales | CALCULATE([Total Merchandise Sales], DATESYTD(DimDate[full_date])) | Time |
| 3-Month Moving Avg | See DAX definition above | Time |
| Monthly Sales Growth | See DAX definition above | Time |

---

## 6. Limitations and Assumptions

- The delivery date is order-level; it does not identify which seller or carrier caused a delay.
- Review scores are missing for some orders; they remain in the denominator for AVERAGE calculations.
- The dataset is a snapshot (2016-2018); trends outside this range are unavailable.
- Multi-seller orders attribute the order outcome once to each participating seller (using DISTINCT order_id, seller_id from items).
- Calendar dimension covers the analysis period; extend `generate_series` or the Power Query date range as needed.
- All monetary values are in BRL (Brazilian Real); convert to other currencies if presenting to a different audience.

---

## 7. Implementation Checklist

- [ ] Import the five raw CSV files into Power BI Desktop.
- [ ] Run the Power Query scripts to generate DimDate, clean join keys, and calculate the `late` flag.
- [ ] Create the relational model with the four dimension tables and FactOrders.
- [ ] Implement the DAX measures from the dictionary.
- [ ] Build the four report pages using the layout specified above.
- [ ] Add global slicers: Year, Quarter, Month.
- [ ] Configure drill-through pages on seller_id and product_id.
- [ ] Test report with sample data; verify KPI totals reconcile with SQL outputs.
- [ ] Export the .pbix file or provide a step-by-step implementation guide if Power BI Desktop is unavailable.