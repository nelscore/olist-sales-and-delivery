SET LOCAL search_path=ob_dw,ob_stage,ob_mart,public;
DO $$ BEGIN
 IF (select count(*) from fact_order)<>(select count(*) from orders) OR (select count(*) from fact_payment)<>(select count(*) from tenders) OR (select count(*) from fact_review)<>(select count(*) from responses) OR (select count(*) from fact_item)<>(select count(*) from lines) THEN RAISE EXCEPTION 'Lost or multiplied facts'; END IF;
 IF (select sum(price) from fact_item)<>(select sum(price::numeric) from lines) OR (select sum(paid) from fact_payment)<>(select sum(payment_value::numeric) from tenders) THEN RAISE EXCEPTION 'Financial totals differ'; END IF;
 IF (select count(*)<>96470 or sum(late)<>6534 or count(distinct order_key)<>96470 from delivered) THEN RAISE EXCEPTION 'Snapshot SLA mismatch'; END IF;
 IF (select sum(gmv) from months)<>(select sum(price::numeric) from lines join orders using(order_id) where order_status='delivered' and order_delivered_customer_date is not null and order_estimated_delivery_date is not null) THEN RAISE EXCEPTION 'Monthly reconciliation'; END IF;
 IF (select count(*) from lanes)<>(select count(distinct (order_key,seller_key)) from fact_item join delivered using(order_key)) THEN RAISE EXCEPTION 'Seller attribution'; END IF;
 IF (select sum(paid) from months)<>(select sum(payment_value::numeric) from tenders join orders using(order_id) where order_status='delivered' and order_delivered_customer_date is not null and order_estimated_delivery_date is not null) THEN RAISE EXCEPTION 'Payments'; END IF;
END $$;
