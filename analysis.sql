-- One row per order. Olist's estimated deadline is a calendar date.
CREATE VIEW delivery AS
SELECT order_id, substr(order_purchase_timestamp, 1, 7) AS purchase_month,
       CASE WHEN substr(order_delivered_customer_date,1,10) >
                      substr(order_estimated_delivery_date,1,10) THEN 1 ELSE 0 END AS late
FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL
AND order_estimated_delivery_date IS NOT NULL;

-- Weight each reviewed order equally even when it has several survey responses.
CREATE VIEW order_reviews AS
SELECT order_id, AVG(review_score) AS score FROM reviews GROUP BY order_id;

CREATE VIEW delivery_summary AS
SELECT d.late, COUNT(*) AS delivered_orders, COUNT(r.score) AS reviewed_orders,
       AVG(r.score) AS average_review
FROM delivery d LEFT JOIN order_reviews r ON d.order_id=r.order_id GROUP BY d.late;

-- Attribute the order outcome once to each participating seller.
CREATE VIEW seller_delivery AS
SELECT s.seller_id, COUNT(*) AS delivered_orders, SUM(d.late) AS late_orders,
       1.0 * SUM(d.late) / COUNT(*) AS late_rate
FROM (SELECT DISTINCT order_id, seller_id FROM items) s JOIN delivery d ON s.order_id=d.order_id
GROUP BY s.seller_id HAVING COUNT(*) >= 50;

CREATE VIEW monthly_sales AS
SELECT d.purchase_month, COUNT(DISTINCT d.order_id) AS itemized_delivered_orders,
       SUM(i.price) AS item_value_brl, SUM(i.price)/COUNT(DISTINCT d.order_id) AS item_value_per_order_brl
FROM delivery d JOIN items i ON d.order_id=i.order_id GROUP BY d.purchase_month;

CREATE VIEW category_sales AS
SELECT COALESCE(t.product_category_name_english,p.product_category_name,'Unclassified') AS category,
       SUM(i.price) AS item_value_brl, COUNT(*) AS item_lines
FROM delivery d JOIN items i ON d.order_id=i.order_id LEFT JOIN products p ON i.product_id=p.product_id
LEFT JOIN translation t ON p.product_category_name=t.product_category_name
GROUP BY COALESCE(t.product_category_name_english,p.product_category_name,'Unclassified');
