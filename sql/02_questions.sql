-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, ROUND(SUM(gmv),2) AS gmv, ROUND(SUM(refund_gmv),2) AS refunds, ROUND(SUM(gmv-refund_gmv),2) AS net_gmv
FROM orders WHERE post GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100.0*SUM(is_night)/COUNT(*),2) AS night_share_pct, SUM(is_night) AS night_orders, COUNT(*) AS orders FROM orders WHERE post;
-- Q4
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
-- Q5
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
-- Q6
WITH v AS (SELECT is_night, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM orders WHERE post GROUP BY is_night),
s AS (SELECT SUM(cost) c FROM store_nights)
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period,
  ROUND((m - CASE is_night WHEN 1 THEN c ELSE 0 END)/n,2) AS cm_per_order FROM v, s ORDER BY is_night DESC;
-- Q7
WITH v AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM orders WHERE post AND is_night GROUP BY city),
s AS (SELECT city, SUM(cost) c FROM store_nights GROUP BY city)
SELECT city, n AS night_orders, ROUND((m-c)/n,2) AS cm_per_night_order FROM v JOIN s USING(city) ORDER BY cm_per_night_order;
-- Q8
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct, SUM(n>=2) AS repeaters, COUNT(*) AS night_customers
FROM (SELECT customer_id, COUNT(*) n FROM orders WHERE post AND is_night GROUP BY customer_id);
-- Q9
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund_gmv)/SUM(gmv),3) AS refund_rate_pct
FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
-- Q10
SELECT (SELECT COUNT(*) FROM stg)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT COUNT(*) AS utc_raw_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12
WITH a AS (SELECT experiment_group g, COUNT(*) users FROM experiment GROUP BY 1),
o AS (SELECT grp g, COUNT(*) orders FROM orders WHERE post AND is_night GROUP BY 1),
t AS (SELECT g, users, orders, 1.0*orders/users AS per_user FROM a JOIN o USING(g))
SELECT f.users AS free_users, f.orders AS free_orders, ROUND(f.per_user,4) AS free_per_user,
  c.users AS control_users, c.orders AS control_orders, ROUND(c.per_user,4) AS control_per_user,
  ROUND(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM t f, t c WHERE f.g='free_delivery' AND c.g='control';
