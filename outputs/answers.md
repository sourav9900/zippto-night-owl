# Answer table

## Q1

| delivered_orders |
|---|
| 316,981 |

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

## Q2

| city | gmv | refunds | net_gmv |
|---|---|---|---|
| Bengaluru | 32,768,928.7 | 645,156.96 | 32,123,771.74 |
| Mumbai | 29,750,190.0 | 586,162.51 | 29,164,027.49 |
| Gurugram | 17,351,666.92 | 334,294.26 | 17,017,372.66 |
| Hyderabad | 17,133,019.82 | 317,167.3 | 16,815,852.52 |

```sql
SELECT city, ROUND(SUM(gmv),2) AS gmv, ROUND(SUM(refund_gmv),2) AS refunds, ROUND(SUM(gmv-refund_gmv),2) AS net_gmv
FROM orders WHERE post GROUP BY city ORDER BY net_gmv DESC;
```

## Q3

| night_share_pct | night_orders | orders |
|---|---|---|
| 16.89 | 29,343 | 173,726 |

```sql
SELECT ROUND(100.0*SUM(is_night)/COUNT(*),2) AS night_share_pct, SUM(is_night) AS night_orders, COUNT(*) AS orders FROM orders WHERE post;
```

## Q4

| period | aov |
|---|---|
| night | 475.08 |
| day | 575.3 |

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
```

## Q5

| period | on_time_pct |
|---|---|
| night | 80.31 |
| day | 66.58 |

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
```

## Q6

| period | cm_per_order |
|---|---|
| night | -21.52 |
| day | 97.17 |

```sql
WITH v AS (SELECT is_night, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM orders WHERE post GROUP BY is_night),
s AS (SELECT SUM(cost) c FROM store_nights)
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period,
  ROUND((m - CASE is_night WHEN 1 THEN c ELSE 0 END)/n,2) AS cm_per_order FROM v, s ORDER BY is_night DESC;
```

## Q7

| city | night_orders | cm_per_night_order |
|---|---|---|
| Hyderabad | 5,061 | -52.14 |
| Gurugram | 5,239 | -50.65 |
| Mumbai | 8,973 | -9.41 |
| Bengaluru | 10,070 | -1.77 |

```sql
WITH v AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) m FROM orders WHERE post AND is_night GROUP BY city),
s AS (SELECT city, SUM(cost) c FROM store_nights GROUP BY city)
SELECT city, n AS night_orders, ROUND((m-c)/n,2) AS cm_per_night_order FROM v JOIN s USING(city) ORDER BY cm_per_night_order;
```

## Q8

| repeat_pct | repeaters | night_customers |
|---|---|---|
| 85.72 | 7,687 | 8,968 |

```sql
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct, SUM(n>=2) AS repeaters, COUNT(*) AS night_customers
FROM (SELECT customer_id, COUNT(*) n FROM orders WHERE post AND is_night GROUP BY customer_id);
```

## Q9

| period | refund_rate_pct |
|---|---|
| night | 2.719 |
| day | 1.81 |

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund_gmv)/SUM(gmv),3) AS refund_rate_pct
FROM orders WHERE post GROUP BY is_night ORDER BY is_night DESC;
```

## Q10

| duplicate_rows_removed |
|---|
| 3,702 |

```sql
SELECT (SELECT COUNT(*) FROM stg)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11

| utc_raw_rows |
|---|
| 102,224 |

```sql
SELECT COUNT(*) AS utc_raw_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

## Q12

| free_users | free_orders | free_per_user | control_users | control_orders | control_per_user | lift_pct |
|---|---|---|---|---|---|---|
| 21,098 | 15,754 | 0.7467 | 20,902 | 13,589 | 0.6501 | 14.85 |

```sql
WITH a AS (SELECT experiment_group g, COUNT(*) users FROM experiment GROUP BY 1),
o AS (SELECT grp g, COUNT(*) orders FROM orders WHERE post AND is_night GROUP BY 1),
t AS (SELECT g, users, orders, 1.0*orders/users AS per_user FROM a JOIN o USING(g))
SELECT f.users AS free_users, f.orders AS free_orders, ROUND(f.per_user,4) AS free_per_user,
  c.users AS control_users, c.orders AS control_orders, ROUND(c.per_user,4) AS control_per_user,
  ROUND(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM t f, t c WHERE f.g='free_delivery' AND c.g='control';
```