# Olist ER Diagram - Dimensional Model

## Overview
Star schema dimensional model for analytical queries on the Olist Brazilian e-commerce dataset.

## Fact Table: `fact_orders`

| Column | Type | Description |
|--------|------|-------------|
| `order_id` | VARCHAR(36) | FK to `olist.orders` |
| `order_item_id` | VARCHAR(50) | FK to `olist.order_items` |
| `seller_id` | VARCHAR(36) | FK to `olist.sellers` |
| `product_id` | VARCHAR(36) | FK to `olist.products` |
| `customer_id` | VARCHAR(36) | FK to `olist.customers` |
| `price` | DECIMAL(10,2) | Item price in BRL |
| `freight_value` | DECIMAL(10,2) | Shipping freight cost |
| `order_purchase_timestamp` | TIMESTAMP | When the order was placed |
| `order_status` | VARCHAR(50) | Order status (delivered, cancelled, etc.) |

**Primary Key:** `(order_id, order_item_id)`

## Dimension Tables

### `dim_date`
- `date_key` DATE PK
- `full_date` DATE
- `year` INTEGER
- `quarter` INTEGER
- `month` INTEGER
- `month_name` VARCHAR
- `day` INTEGER
- `day_name` VARCHAR
- `week` INTEGER
- `is_weekend` BOOLEAN
- `is_holiday` BOOLEAN

### `dim_customer`
- `customer_id` VARCHAR(36) PK
- `customer_unique_id` VARCHAR(36)
- `customer_city` VARCHAR(100)
- `customer_state` VARCHAR(50)
- `customer_segment` VARCHAR(50)
- `total_orders` INTEGER
- `total_spent` DECIMAL(12,2)
- `average_order_value` DECIMAL(10,2)
- `last_order_date` DATE

### `dim_product`
- `product_id` VARCHAR(36) PK
- `product_category_name` VARCHAR(100)
- `product_category_name_english` VARCHAR(100)
- `product_weight_g` DECIMAL(10,2)
- `product_photos_qty` INTEGER

### `dim_seller`
- `seller_id` VARCHAR(36) PK
- `seller_city` VARCHAR(100)
- `seller_state` VARCHAR(50)
- `total_orders` INTEGER
- `total_revenue` DECIMAL(12,2)
- `late_order_count` INTEGER
- `late_rate` DECIMAL(5,4)

## Relationships

```
fact_orders ||--|{ dim_date : (fact_orders.order_purchase_timestamp = dim_date.date_key)
fact_orders ||--|{ dim_customer : (fact_orders.customer_id = dim_customer.customer_id)
fact_orders ||--|{ dim_product : (fact_orders.product_id = dim_product.product_id)
fact_orders ||--|{ dim_seller : (fact_orders.seller_id = dim_seller.seller_id)
```

## Key Analytical Queries Enabled

### 1. Monthly Sales Growth
```sql
WITH monthly AS (
    SELECT
        d.year,
        d.month,
        COUNT(DISTINCT f.order_id) AS orders,
        SUM(f.price) AS revenue
    FROM olist.fact_orders f
    JOIN olist.dim_date d ON DATE_TRUNC('month', f.order_purchase_timestamp) = d.date_key
    GROUP BY d.year, d.month
),
growth AS (
    SELECT
        year, month, orders, revenue,
        LAG(revenue) OVER (ORDER BY year, month) AS prior_revenue
    FROM monthly
)
SELECT
    year, month, orders, revenue,
    ROUND((revenue - prior_revenue) / NULLIF(prior_revenue, 0) * 100, 2) AS growth_pct
FROM growth
ORDER BY year, month;
```

### 2. Customer Cohort Retention
```sql
WITH first_order AS (
    SELECT customer_id, MIN(order_purchase_timestamp) AS first_date
    FROM olist.fact_orders
    GROUP BY customer_id
),
cohort AS (
    SELECT
        EXTRACT(MONTH FROM first_date) AS cohort_month,
        customer_id,
        DATE_TRUNC('month', order_purchase_timestamp) AS purchase_month,
        DATE_PART('month', age(DATE_TRUNC('month', order_purchase_timestamp), DATE_TRUNC('month', first_date))) AS months_since_first
    FROM olist.fact_orders
    JOIN first_order USING (customer_id)
)
SELECT
    cohort_month,
    COUNT(DISTINCT cohort_month || '-' || customer_id) AS cohort_size,
    COUNT(months_since_first) AS active,
    ROUND(COUNT(months_since_first)::DECIMAL / cohort_size * 100, 2) AS retention_pct
FROM cohort
WHERE months_since_first IS NOT NULL
GROUP BY cohort_month
ORDER BY cohort_month;
```

### 3. Seller Late-Order Rate
```sql
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT f.order_id) AS total_orders,
    ROUND(1.0 * SUM(CASE WHEN d.late = 1 THEN 1 ELSE 0 END) / COUNT(DISTINCT f.order_id), 4) AS late_rate
FROM olist.dim_seller s
JOIN olist.order_items f ON s.seller_id = f.seller_id
JOIN olist.delivery d ON f.order_id = d.order_id
GROUP BY s.seller_id, s.seller_city, s.seller_state
HAVING COUNT(DISTINCT f.order_id) >= 50
ORDER BY late_rate DESC;
```

### 4. Category Contribution (Pareto/80/20)
```sql
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name, 'Unclassified') AS category,
    ROUND(SUM(f.price)::DECIMAL, 2) AS total_revenue,
    ROUND(100 * SUM(f.price)::DECIMAL / SUM(SUM(f.price)) OVER (), 2) AS revenue_share
FROM olist.fact_orders f
LEFT JOIN olist.products p ON f.product_id = p.product_id
LEFT JOIN olist.product_translation t ON p.product_category_name = t.product_category_name
GROUP BY category
ORDER BY total_revenue DESC;
```

## Usage Notes

- The dimensional model is intentionally denormalized for read performance in BI tools.
- `fact_orders` grain is one row per order-item (same as the original `olist.order_items`).
- `dim_date` should be populated for the full date range of the dataset (2016-2018 approximately).
- All foreign keys are validated against the normalized schema (`olist.orders`, `olist.customers`, etc.).
- The model supports both direct SQL queries and Power BI import via the `olist.*` schema.