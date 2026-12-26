-- Input tables: raw_orders, stores, customers, experiment, rider_cost, params
DROP TABLE IF EXISTS stg;
CREATE TABLE stg AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  -- 'Z' suffix = UTC (legacy_pos): add 5h30m. Others are already IST.
  CASE WHEN created_at LIKE '%Z' THEN datetime(replace(replace(created_at,'T',' '),'Z',''),'+330 minutes')
       ELSE datetime(created_at) END AS ts,
  status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test
FROM raw_orders;

-- One row per order_id (copies differ only in city spelling / time-zone format)
DROP TABLE IF EXISTS dedup;
CREATE TABLE dedup AS SELECT * FROM stg WHERE rowid IN (SELECT MIN(rowid) FROM stg GROUP BY order_id);

-- Refund rows are '<order_id>-R'
DROP TABLE IF EXISTS refunds;
CREATE TABLE refunds AS
SELECT substr(order_id,1,length(order_id)-2) AS order_id, -SUM(gmv) AS refund_gmv
FROM dedup WHERE status='REFUNDED' AND is_test=0 GROUP BY 1;
CREATE INDEX ix_ref ON refunds(order_id);

-- Delivered, non-test orders. Refunds take the PARENT order's time, so night/day is consistent.
DROP TABLE IF EXISTS orders;
CREATE TABLE orders AS
SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts,
  CAST(strftime('%H',d.ts) AS INTEGER) AS hour,
  CAST(strftime('%H',d.ts) AS INTEGER) < 4 AS is_night,
  d.ts >= '2026-09-28 00:00:00' AS post,
  CAST((julianday(date(d.ts))-julianday('2026-08-03'))/7 AS INTEGER)+1 AS week,
  e.experiment_group AS grp,
  d.gmv, d.discount, d.delivery_fee, COALESCE(r.refund_gmv,0) AS refund_gmv,
  d.delivered_minutes <= d.promised_minutes AS on_time,
  p.margin*(d.gmv-d.discount)+d.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost, p.packaging AS packaging_cost
FROM dedup d
CROSS JOIN params p
JOIN rider_cost c ON c.hour = CAST(strftime('%H',d.ts) AS INTEGER)
LEFT JOIN refunds r ON r.order_id=d.order_id
LEFT JOIN experiment e ON e.customer_id=d.customer_id
WHERE d.status='DELIVERED' AND d.is_test=0;

-- Night store cost: EVERY night-enabled store x EVERY night since launch (with or without orders)
DROP TABLE IF EXISTS store_nights;
CREATE TABLE store_nights AS
WITH RECURSIVE n(night) AS (SELECT '2026-09-28' UNION ALL SELECT date(night,'+1 day') FROM n WHERE night<'2026-11-22')
SELECT s.store_id, s.city, n.night,
  CAST((julianday(n.night)-julianday('2026-08-03'))/7 AS INTEGER)+1 AS week, p.store_night AS cost
FROM stores s CROSS JOIN n CROSS JOIN params p WHERE s.night_enabled=1;
