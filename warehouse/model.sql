-- Isolated rebuild inside the loader transaction. Use a dedicated database.
CREATE SCHEMA IF NOT EXISTS ob_dw;
CREATE SCHEMA IF NOT EXISTS ob_mart;
SET LOCAL search_path=ob_dw,ob_stage,public;
DROP MATERIALIZED VIEW IF EXISTS ob_mart.months;
DROP VIEW IF EXISTS ob_mart.cohort,ob_mart.rfm,ob_mart.lanes,ob_mart.delivered;
DROP TABLE IF EXISTS fact_review,fact_payment,fact_item,fact_order,dim_customer,dim_product,dim_seller,dim_date,dim_geo;

CREATE TABLE dim_geo AS
WITH centers AS (
 SELECT geolocation_zip_code_prefix zip,geolocation_state state,
 percentile_cont(.5) WITHIN GROUP(ORDER BY geolocation_lat::float) lat,
 percentile_cont(.5) WITHIN GROUP(ORDER BY geolocation_lng::float) lon
 FROM places WHERE geolocation_lat::float BETWEEN -34 AND 6 AND geolocation_lng::float BETWEEN -74 AND -34 GROUP BY 1,2
), keys AS (SELECT customer_zip_code_prefix zip,customer_state state FROM buyers UNION SELECT seller_zip_code_prefix,seller_state FROM sellers)
SELECT row_number() OVER(ORDER BY state,zip)::int geo_key,* FROM keys LEFT JOIN centers USING(zip,state);
ALTER TABLE dim_geo ADD PRIMARY KEY(geo_key), ADD UNIQUE(zip,state);
CREATE TABLE dim_date AS
SELECT d::date AS day,to_char(d,'YYYY-MM') ym,extract(year from d)::int yr,extract(month from d)::int mo,extract(isodow from d)::int dow
FROM generate_series('2016-01-01'::timestamp,'2019-12-31','1 day') d;
ALTER TABLE dim_date ADD PRIMARY KEY(day);
CREATE TABLE dim_customer AS SELECT row_number() OVER(ORDER BY customer_unique_id)::int buyer_key, customer_unique_id buyer FROM (SELECT DISTINCT customer_unique_id FROM buyers) u;
ALTER TABLE dim_customer ADD PRIMARY KEY(buyer_key), ADD UNIQUE(buyer);
CREATE TABLE dim_seller AS SELECT row_number() over(order by seller_id)::int seller_key,seller_id,geo_key FROM sellers JOIN dim_geo ON (seller_state,seller_zip_code_prefix)=(state,zip);
ALTER TABLE dim_seller ADD PRIMARY KEY(seller_key),ADD UNIQUE(seller_id),ADD FOREIGN KEY(geo_key) REFERENCES dim_geo;
CREATE TABLE dim_product AS SELECT row_number() over(order by product_id)::int product_key,product_id,coalesce(product_category_name_english,product_category_name,'Unclassified') category,product_weight_g::int grams FROM products LEFT JOIN translation USING(product_category_name);
ALTER TABLE dim_product ADD PRIMARY KEY(product_key),ADD UNIQUE(product_id);
CREATE TABLE fact_order AS
SELECT row_number() over(order by order_id)::int order_key,order_id,order_status status,buyer_key,geo_key,
order_purchase_timestamp::timestamp purchased,order_purchase_timestamp::date AS day,order_approved_at::timestamp approved,order_delivered_carrier_date::timestamp handoff,order_delivered_customer_date::timestamp arrived,order_estimated_delivery_date::date promise
FROM orders JOIN buyers USING(customer_id) JOIN dim_customer ON buyer=customer_unique_id JOIN dim_geo ON (state,zip)=(customer_state,customer_zip_code_prefix);
ALTER TABLE fact_order ADD PRIMARY KEY(order_key),ADD UNIQUE(order_id),ADD FOREIGN KEY(buyer_key) REFERENCES dim_customer,ADD FOREIGN KEY(geo_key) REFERENCES dim_geo,ADD FOREIGN KEY(day) REFERENCES dim_date;
CREATE TABLE fact_item AS SELECT order_key,order_item_id::int line,product_key,seller_key,price::numeric(14,2) price,freight_value::numeric(14,2) freight FROM lines JOIN fact_order USING(order_id) JOIN dim_product USING(product_id) JOIN dim_seller USING(seller_id);
ALTER TABLE fact_item ADD PRIMARY KEY(order_key,line),ADD FOREIGN KEY(order_key) REFERENCES fact_order,ADD FOREIGN KEY(product_key) REFERENCES dim_product,ADD FOREIGN KEY(seller_key) REFERENCES dim_seller,ADD CHECK(price>=0 and freight>=0);
CREATE TABLE fact_payment AS SELECT order_key,payment_sequential::int seq,payment_type method,payment_installments::int installments,payment_value::numeric(14,2) paid FROM tenders JOIN fact_order USING(order_id);
ALTER TABLE fact_payment ADD PRIMARY KEY(order_key,seq),ADD FOREIGN KEY(order_key) REFERENCES fact_order;
CREATE TABLE fact_review AS SELECT order_key,review_id,review_score::int score,review_comment_message body,review_answer_timestamp::timestamp answered FROM responses JOIN fact_order USING(order_id);
ALTER TABLE fact_review ADD PRIMARY KEY(order_key,review_id),ADD FOREIGN KEY(order_key) REFERENCES fact_order,ADD CHECK(score between 1 and 5);
CREATE INDEX ON fact_order(buyer_key,day);
CREATE INDEX ON fact_item(seller_key,order_key);
CREATE INDEX ON fact_item(product_key);

CREATE VIEW ob_mart.delivered AS
WITH i AS (SELECT order_key,sum(price) gmv,sum(freight) freight,count(*) units,count(distinct seller_key) sellers FROM fact_item GROUP BY 1),
p AS (SELECT order_key,sum(paid) paid FROM fact_payment GROUP BY 1),
r AS (SELECT order_key,avg(score) rating FROM fact_review GROUP BY 1)
SELECT o.*,g.state,g.lat,g.lon,i.gmv,i.freight,i.units,i.sellers,p.paid,r.rating,arrived::date-promise delay,
(arrived::date>promise)::int late, to_char(day,'YYYY-MM') ym,
CASE WHEN purchased<=handoff AND handoff<=arrived THEN extract(epoch from handoff-purchased)/86400 END dispatch_days,
CASE WHEN purchased<=handoff AND handoff<=arrived THEN extract(epoch from arrived-handoff)/86400 END transit_days
FROM fact_order o JOIN dim_geo g USING(geo_key) LEFT JOIN i USING(order_key) LEFT JOIN r USING(order_key) LEFT JOIN p USING(order_key)
WHERE status='delivered' AND arrived IS NOT NULL AND promise IS NOT NULL;

CREATE VIEW ob_mart.lanes AS
WITH pairs AS (SELECT order_key,seller_key,sum(price) value,sum(freight) charge FROM fact_item GROUP BY 1,2)
SELECT d.order_key,d.ym,d.state,s.seller_key,s.seller_id,g.state origin,d.late,d.delay,d.rating,d.transit_days,d.dispatch_days,d.sellers,p.value,p.charge,
6371*2*asin(sqrt(power(sin(radians(d.lat-g.lat)/2),2)+cos(radians(d.lat))*cos(radians(g.lat))*power(sin(radians(d.lon-g.lon)/2),2))) km
FROM pairs p JOIN ob_mart.delivered d USING(order_key) JOIN dim_seller s USING(seller_key) JOIN dim_geo g ON g.geo_key=s.geo_key;

CREATE MATERIALIZED VIEW ob_mart.months AS
WITH m AS (SELECT ym,count(*) orders,sum(gmv) gmv,sum(freight) freight,sum(late) late,count(rating) reviewed,sum(rating) stars,sum(paid) paid FROM ob_mart.delivered GROUP BY ym)
SELECT *,sum(gmv) over(order by ym) cumulative_gmv,avg(gmv) over(order by ym rows between 2 preceding and current row) rolling_3_observed FROM m;
CREATE UNIQUE INDEX ON ob_mart.months(ym);
CREATE OR REPLACE PROCEDURE ob_mart.refresh_summary() LANGUAGE plpgsql AS $$ BEGIN REFRESH MATERIALIZED VIEW ob_mart.months; END $$;

CREATE VIEW ob_mart.rfm AS
WITH life AS (SELECT buyer_key,min(day) first_day,max(day) last_day,count(*) frequency,sum(gmv) monetary FROM ob_mart.delivered GROUP BY 1),
r AS (SELECT *, max(last_day) over()-last_day recency FROM life)
SELECT *,CASE WHEN frequency>1 and monetary>=300 THEN 'Repeat high value' WHEN frequency>1 THEN 'Repeat other' WHEN recency<=90 THEN 'Recent single' WHEN monetary>=300 THEN 'High value single' ELSE 'Other single' END segment FROM r;
CREATE VIEW ob_mart.cohort AS
WITH a AS (SELECT buyer_key,ym,min(ym) over(partition by buyer_key) cohort FROM (SELECT distinct buyer_key,ym FROM ob_mart.delivered) q),
b AS (SELECT cohort,ym,count(*) buyers FROM a GROUP BY 1,2)
SELECT *,first_value(buyers) over(partition by cohort order by ym) initial FROM b;

