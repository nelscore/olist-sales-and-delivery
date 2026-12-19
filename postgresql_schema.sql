-- LEGACY design only. Use warehouse/model.sql and warehouse/report.py for corrected buyer cohorts and order-seller attribution.
-- PostgreSQL schema for Olist Brazilian E-Commerce Analysis
-- Based on the Brazilian E-Commerce Public Dataset by Olist (CC BY-NC-SA 4.0)
-- Raw CSVs kept externally; this schema imports and transforms the data.

-- ============================================================
-- Stage 1: Raw table imports (from CSV)
-- ============================================================

-- Create the schema
CREATE SCHEMA IF NOT EXISTS olist;
SET search_path TO olist;

-- ============================================================
-- orders table
-- ============================================================
-- One row per order.
-- Grains: order_id (unique)
-- Fields sourced from olist_orders_dataset.csv

DROP TABLE IF EXISTS olist.orders CASCADE;
CREATE TABLE olist.orders (
    order_id VARCHAR(36) PRIMARY KEY,
    order_status VARCHAR(50),
    order_purchase_timestamp TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP
);

-- Index for fast date-range queries
CREATE INDEX idx_orders_purchase_ts ON olist.orders (order_purchase_timestamp);
CREATE INDEX idx_orders_delivered_ts ON olist.orders (order_delivered_customer_date);

-- ============================================================
-- customers table
-- ============================================================
-- One row per customer.
-- Grains: customer_id (unique)

DROP TABLE IF EXISTS olist.customers CASCADE;
CREATE TABLE olist.customers (
    customer_id VARCHAR(36) PRIMARY KEY,
    customer_unique_id VARCHAR(36),
    customer_prefix VARCHAR(10),
    customer_name VARCHAR(200),
    customer_last_name VARCHAR(200),
    customer_city VARCHAR(100),
    customer_state VARCHAR(50),
    customer_zip_code_prefix VARCHAR(10),
    customer_country VARCHAR(50),
    customer_segment VARCHAR(50)
);

-- ============================================================
-- sellers table
-- ============================================================
-- One row per seller.
-- Grains: seller_id (unique)

DROP TABLE IF EXISTS olist.sellers CASCADE;
CREATE TABLE olist.sellers (
    seller_id VARCHAR(36) PRIMARY KEY,
    seller_id_prefix VARCHAR(10),
    seller_city VARCHAR(100),
    seller_state VARCHAR(50),
    seller_zip_code_prefix VARCHAR(10),
    seller_country VARCHAR(50)
);

-- ============================================================
-- products table
-- ============================================================
-- One row per product.
-- Grains: product_id (unique)

DROP TABLE IF EXISTS olist.products CASCADE;
CREATE TABLE olist.products (
    product_id VARCHAR(36) PRIMARY KEY,
    product_category_name VARCHAR(100),
    product_name_lenght INTEGER,
    product_name_length_unit VARCHAR(20),
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g DECIMAL(10,2),
    product_length_cm DECIMAL(10,2),
    product_height_cm DECIMAL(10,2),
    product_width_cm DECIMAL(10,2)
);

-- ============================================================
-- product_category_name_translation table
-- ============================================================
-- Maps Portuguese category names to English.

DROP TABLE IF EXISTS olist.product_translation CASCADE;
CREATE TABLE olist.product_translation (
    product_category_name VARCHAR(100) PRIMARY KEY,
    product_category_name_english VARCHAR(100)
);

-- ============================================================
-- order_items table (denormalized from CSV)
-- ============================================================
-- One row per order-line item.
-- Grains: order_id + order_item_id (composite unique)
-- NOTE: seller_id can appear multiple times per order (multi-seller orders).

DROP TABLE IF EXISTS olist.order_items CASCADE;
CREATE TABLE olist.order_items (
    order_item_id VARCHAR(50),
    order_id VARCHAR(36) NOT NULL,
    seller_id VARCHAR(36) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    freight_value DECIMAL(10,2),
    PRIMARY KEY (order_id, order_item_id)
);

-- Indexes for join performance
CREATE INDEX idx_items_order_id ON olist.order_items (order_id);
CREATE INDEX idx_items_seller_id ON olist.order_items (seller_id);
CREATE INDEX idx_items_product ON olist.order_items (product_id);

-- ============================================================
-- Stage 2: Derived / Analytical views
-- ============================================================

-- ============================================================
-- delivery view
-- ============================================================
-- One row per delivered order.
-- Grain: order_id
-- late = 1 if delivered after estimated date, 0 otherwise.

DROP VIEW IF EXISTS olist.delivery CASCADE;
CREATE VIEW olist.delivery AS
SELECT
    o.order_id,
    DATE_TRUNC('month', o.order_purchase_timestamp) AS purchase_month,
    CASE WHEN
        o.order_delivered_customer_date > o.order_estimated_delivery_date
    THEN 1 ELSE 0 END AS late
FROM olist.orders o
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL;

-- ============================================================
-- order_reviews view
-- ============================================================
-- One row per order with average review score.

DROP VIEW IF EXISTS olist.order_reviews CASCADE;
CREATE VIEW olist.order_reviews AS
SELECT
    order_id,
    AVG(review_score) AS score
FROM olist.reviews
GROUP BY order_id;

-- ============================================================
-- delivery_summary view
-- ============================================================
-- Aggregate delivery performance.

DROP VIEW IF EXISTS olist.delivery_summary CASCADE;
CREATE VIEW olist.delivery_summary AS
SELECT
    d.late,
    COUNT(*) AS delivered_orders,
    COUNT(r.score) AS reviewed_orders,
    AVG(r.score) AS average_review
FROM olist.delivery d
LEFT JOIN olist.order_reviews r ON d.order_id = r.order_id
GROUP BY d.late;

-- ============================================================
-- seller_delivery view
-- ============================================================
-- Seller-level late-order rates.
-- NOTE: uses DISTINCT order_id, seller_id to attribute once per seller per order.

DROP VIEW IF EXISTS olist.seller_delivery CASCADE;
CREATE VIEW olist.seller_delivery AS
SELECT
    s.seller_id,
    COUNT(*) AS delivered_orders,
    SUM(d.late) AS late_orders,
    1.0 * SUM(d.late) / COUNT(*) AS late_rate
FROM (SELECT DISTINCT order_id, seller_id FROM olist.order_items) s
JOIN olist.delivery d ON s.order_id = d.order_id
GROUP BY s.seller_id
HAVING COUNT(*) >= 50;

-- ============================================================
-- monthly_sales view
-- ============================================================
-- Monthly merchandise sales in BRL.

DROP VIEW IF EXISTS olist.monthly_sales CASCADE;
CREATE VIEW olist.monthly_sales AS
SELECT
    d.purchase_month,
    COUNT(DISTINCT d.order_id) AS itemized_delivered_orders,
    SUM(i.price) AS item_value_brl,
    SUM(i.price) / COUNT(DISTINCT d.order_id) AS item_value_per_order_brl
FROM olist.delivery d
JOIN olist.order_items i ON d.order_id = i.order_id
GROUP BY d.purchase_month;

-- ============================================================
-- category_sales view
-- ============================================================
-- Category-level sales in BRL.

DROP VIEW IF EXISTS olist.category_sales CASCADE;
CREATE VIEW olist.category_sales AS
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name, 'Unclassified') AS category,
    SUM(i.price) AS item_value_brl,
    COUNT(*) AS item_lines
FROM olist.delivery d
JOIN olist.order_items i ON d.order_id = i.order_id
LEFT JOIN olist.products p ON i.product_id = p.product_id
LEFT JOIN olist.product_translation t ON p.product_category_name = t.product_category_name
GROUP BY COALESCE(t.product_category_name_english, p.product_category_name, 'Unclassified');

-- ============================================================
-- Stage 3: Dimensional Model (Star Schema)
-- ============================================================

-- ============================================================
-- Fact table: fact_orders
-- ============================================================
-- Grain: one row per order-item (same grain as olist.order_items)
-- This is the central fact table for analytical queries.

DROP TABLE IF EXISTS olist.fact_orders CASCADE;
CREATE TABLE olist.fact_orders (
    order_id VARCHAR(36) NOT NULL,
    order_item_id VARCHAR(50) NOT NULL,
    seller_id VARCHAR(36) NOT NULL,
    product_id VARCHAR(36) NOT NULL,
    customer_id VARCHAR(36) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    freight_value DECIMAL(10,2),
    order_purchase_timestamp TIMESTAMP NOT NULL,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    order_status VARCHAR(50),

    -- Foreign keys
    CONSTRAINT fk_fact_order FOREIGN KEY (order_id) REFERENCES olist.orders (order_id),
    CONSTRAINT fk_fact_item FOREIGN KEY (order_item_id) REFERENCES olist.order_items (order_item_id),
    CONSTRAINT fk_fact_seller FOREIGN KEY (seller_id) REFERENCES olist.sellers (seller_id),
    CONSTRAINT fk_fact_product FOREIGN KEY (product_id) REFERENCES olist.products (product_id),
    CONSTRAINT fk_fact_customer FOREIGN KEY (customer_id) REFERENCES olist.customers (customer_id),

-- Indexes
    CONSTRAINT pk_fact_orders PRIMARY KEY (order_id, order_item_id)
);

-- Performance indexes
CREATE INDEX idx_fact_orders_purchase ON olist.fact_orders (order_purchase_timestamp);
CREATE INDEX idx_fact_orders_delivered ON olist.fact_orders (order_delivered_customer_date);
CREATE INDEX idx_fact_orders_seller ON olist.fact_orders (seller_id);
CREATE INDEX idx_fact_orders_product ON olist.fact_orders (product_id);

-- ============================================================
-- Dimension: date_dimension
-- ============================================================
-- Calendar dimension for time-intelligence queries.

DROP TABLE IF EXISTS olist.dim_date CASCADE;
CREATE TABLE olist.dim_date (
    date_key DATE PRIMARY KEY,
    full_date DATE NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20),
    day INTEGER NOT NULL,
    day_name VARCHAR(20),
    week INTEGER NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_holiday BOOLEAN NOT NULL DEFAULT FALSE
);

-- Populate date dimension (2016-2018 range based on dataset)
-- This is a sample populate; extend as needed for your analysis window.
INSERT INTO olist.dim_date (date_key, full_date, year, quarter, month, month_name, day, day_name, week, is_weekend, is_holiday)
SELECT
    d::DATE AS date_key,
    d::DATE AS full_date,
    EXTRACT(YEAR FROM d) AS year,
    EXTRACT(QUARTER FROM d) AS quarter,
    EXTRACT(MONTH FROM d) AS month,
    TO_CHAR(d, 'Month') AS month_name,
    EXTRACT(DAY FROM d) AS day,
    TO_CHAR(d, 'Day') AS day_name,
    EXTRACT(WEEK FROM d) AS week,
    CASE WHEN EXTRACT(ISODOW FROM d) IN (6,7) THEN TRUE ELSE FALSE END AS is_weekend,
    FALSE AS is_holiday
FROM generate_series(
    '2016-01-01'::TIMESTAMP,
    '2018-12-31'::TIMESTAMP,
    '1 day'::INTERVAL
) AS gs(d)
ON CONFLICT (date_key) DO NOTHING;

-- ============================================================
-- Dimension: dim_customer
-- ============================================================

DROP TABLE IF EXISTS olist.dim_customer CASCADE;
CREATE TABLE olist.dim_customer (
    customer_id VARCHAR(36) PRIMARY KEY,
    customer_unique_id VARCHAR(36),
    customer_city VARCHAR(100),
    customer_state VARCHAR(50),
    customer_segment VARCHAR(50),
    -- Pre-computed metrics
    total_orders INTEGER DEFAULT 0,
    total_spent DECIMAL(12,2) DEFAULT 0,
    average_order_value DECIMAL(10,2) DEFAULT 0,
    last_order_date DATE
);

-- ============================================================
-- Dimension: dim_product
-- ============================================================

DROP TABLE IF EXISTS olist.dim_product CASCADE;
CREATE TABLE olist.dim_product (
    product_id VARCHAR(36) PRIMARY KEY,
    product_category_name VARCHAR(100),
    product_category_name_english VARCHAR(100),
    product_weight_g DECIMAL(10,2),
    product_size_lenght_cm DECIMAL(10,2),
    product_photos_qty INTEGER DEFAULT 0
);

-- ============================================================
-- Dimension: dim_seller
-- ============================================================

DROP TABLE IF EXISTS olist.dim_seller CASCADE;
CREATE TABLE olist.dim_seller (
    seller_id VARCHAR(36) PRIMARY KEY,
    seller_city VARCHAR(100),
    seller_state VARCHAR(50),
    total_orders INTEGER DEFAULT 0,
    total_revenue DECIMAL(12,2) DEFAULT 0,
    late_order_count INTEGER DEFAULT 0,
    late_rate DECIMAL(5,4) DEFAULT 0
);

-- ============================================================
-- Analytical views using the dimensional model
-- ============================================================

-- ============================================================
-- customer_cohort view
-- ============================================================
-- Customer cohort analysis: percentage of customers who repurchase within N months.

DROP VIEW IF EXISTS olist.customer_cohort CASCADE;
CREATE VIEW olist.customer_cohort AS
WITH customer_first_order AS (
    SELECT
        customer_id,
        MIN(order_purchase_timestamp) AS first_order_date
    FROM olist.fact_orders
    GROUP BY customer_id
),
customer_subsequent_orders AS (
    SELECT
        f.customer_id,
        f.order_purchase_timestamp AS subsequent_date,
        DATE_TRUNC('month', f.order_purchase_timestamp) AS cohort_month,
        DATE_TRUNC('month', cfo.first_order_date) AS cohort_start_month
    FROM olist.fact_orders f
    JOIN customer_first_order cfo ON f.customer_id = cfo.customer_id
),
cohort_assignment AS (
    SELECT
        customer_id,
        cohort_month AS cohort,
        subsequent_date,
        CASE
            WHEN subsequent_date IS NULL THEN NULL
            ELSE DATE_PART('month', age(subsequent_date, cohort_start_month))
        END AS months_since_first_purchase
    FROM customer_subsequent_orders
)
SELECT
    cohort,
    COUNT(DISTINCT customer_id) AS cohort_size,
    COUNT(customer_id) AS active_customers,
    COUNT(months_since_first_purchase) AS total_orders,
    ROUND(COUNT(months_since_first_purchase)::DECIMAL / NULLIF(cohort_size, 0) * 100, 2) AS retention_rate
FROM cohort_assignment
WHERE months_since_first_purchase IS NOT NULL
GROUP BY cohort
ORDER BY cohort;

-- ============================================================
-- seller_performance view
-- ============================================================
-- Aggregated seller performance metrics.

DROP VIEW IF EXISTS olist.seller_performance CASCADE;
CREATE VIEW olist.seller_performance AS
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT f.order_id) AS total_orders,
    COALESCE(SUM(f.price), 0) AS total_revenue,
    COALESCE(SUM(CASE WHEN d.late = 1 THEN 1 ELSE 0 END), 0) AS late_order_count,
    ROUND(
        1.0 * COALESCE(SUM(CASE WHEN d.late = 1 THEN 1 ELSE 0 END), 0) / NULLIF(COUNT(DISTINCT f.order_id), 0),
        4
    ) AS late_rate
FROM olist.dim_seller s
LEFT JOIN olist.order_items f ON s.seller_id = f.seller_id
LEFT JOIN olist.delivery d ON f.order_id = d.order_id
GROUP BY s.seller_id, s.seller_city, s.seller_state
ORDER BY total_revenue DESC;

-- ============================================================
-- delivery_stages view (enhanced with dimension joins)
-- ============================================================

DROP VIEW IF EXISTS olist.delivery_stages_v2 CASCADE;
CREATE VIEW olist.delivery_stages_v2 AS
WITH stages AS (
    SELECT
        d.late,
        f.order_purchase_timestamp,
        f.order_delivered_carrier_date,
        f.order_delivered_customer_date,
        -- Calculate stage durations in days
        EXTRACT(EPOCH FROM (f.order_delivered_carrier_date - f.order_purchase_timestamp)) / 86400.0 AS purchase_to_carrier_days,
        EXTRACT(EPOCH FROM (f.order_delivered_customer_date - f.order_delivered_carrier_date)) / 86400.0 AS carrier_to_customer_days
    FROM olist.delivery d
    JOIN olist.fact_orders f ON d.order_id = f.order_id
    WHERE d.late = 0 OR d.late = 1  -- all delivered orders
)
SELECT
    late,
    COUNT(*) AS eligible_orders,
    COUNT(purchase_to_carrier_days) AS usable_orders,
    ROUND(MEDIAN(purchase_to_carrier_days)::NUMERIC, 2) AS median_purchase_to_carrier_days,
    ROUND(MEDIAN(carrier_to_customer_days)::NUMERIC, 2) AS median_carrier_to_customer_days
FROM stages
GROUP BY late
ORDER BY late;

-- Helper median function (PostgreSQL 9.4+ doesn't have built-in MEDIAN, use this pattern)
CREATE OR REPLACE FUNCTION olist.median(numeric) RETURNS numeric AS $$
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY $1) FROM unnest($1) AS s;
$$ LANGUAGE SQL IMMUTABLE;

-- GRANT permissions (adjust as needed for your environment)
GRANT SELECT ON ALL TABLES IN SCHEMA olist TO public;
GRANT USAGE ON SCHEMA olist TO public;