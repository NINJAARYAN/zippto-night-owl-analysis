-- =========================================================
-- Zippto Night Owl: Data Cleaning & 12 Business Questions
-- =========================================================

-- Q11: Raw rows stamped in UTC
SELECT COUNT(*) AS raw_utc_rows
FROM orders_raw
WHERE created_at LIKE '%Z';

-- Cleaning CTE: Convert UTC->IST, normalize city, deduplicate on order_id,
-- remove test/cancelled orders, and join '-R' refund rows
WITH standardized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
        CASE LOWER(TRIM(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
        END AS city_clean,
        source_system,
        status,
        gmv,
        discount,
        delivery_fee,
        promised_minutes,
        delivered_minutes,
        is_test,
        CASE
            WHEN created_at LIKE '%Z'
                THEN CAST(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', '') AS TIMESTAMP) + INTERVAL '5 hours 30 minutes'
            ELSE CAST(created_at AS TIMESTAMP)
        END AS created_at_ist
    FROM orders_raw
),
deduped AS (
    SELECT *
    FROM (
        SELECT *,
               ROW_NUMBER() OVER (
                   PARTITION BY order_id
                   ORDER BY CASE WHEN source_system = 'app' THEN 0 ELSE 1 END
               ) AS rn
        FROM standardized
    ) t
    WHERE rn = 1 AND is_test = FALSE
),
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS base_order_id,
        SUM(-gmv) AS refund_gmv
    FROM deduped
    WHERE status = 'REFUNDED'
    GROUP BY REPLACE(order_id, '-R', '')
),
delivered_orders AS (
    SELECT
        d.*,
        EXTRACT(HOUR FROM d.created_at_ist) AS order_hour,
        CASE WHEN EXTRACT(HOUR FROM d.created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS is_night,
        CASE WHEN d.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS since_launch,
        COALESCE(r.refund_gmv, 0) AS refund_gmv,
        d.gmv - COALESCE(r.refund_gmv, 0) AS net_gmv,
        CASE WHEN d.delivered_minutes <= d.promised_minutes THEN 1 ELSE 0 END AS on_time,
        (0.22 * (d.gmv - d.discount) + d.delivery_fee) AS net_revenue
    FROM deduped d
    LEFT JOIN refunds r ON d.order_id = r.base_order_id
    WHERE d.status = 'DELIVERED'
)

-- Q1: Total delivered orders (all 16 weeks)
SELECT COUNT(*) AS delivered_orders_16wks
FROM delivered_orders;

-- Q2: Net GMV by city since launch (ranked)
SELECT city_clean, ROUND(SUM(net_gmv), 2) AS net_gmv
FROM delivered_orders
WHERE since_launch = 1
GROUP BY city_clean
ORDER BY net_gmv DESC;

-- Q3: Share of orders since launch that are night (%)
SELECT ROUND(100.0 * AVG(is_night), 2) AS night_order_share_pct
FROM delivered_orders
WHERE since_launch = 1;

-- Q4: Average Order Value (GMV) for night and day since launch
SELECT is_night, ROUND(AVG(gmv), 2) AS aov_gmv
FROM delivered_orders
WHERE since_launch = 1
GROUP BY is_night;

-- Q5: On-time % for night and day since launch
SELECT is_night, ROUND(100.0 * AVG(on_time), 2) AS on_time_pct
FROM delivered_orders
WHERE since_launch = 1
GROUP BY is_night;

-- Q6 & Q7: Contribution Margin per order (night vs day, and by city for night)
-- (Includes fixed night store cost: 16 stores * 56 nights * 2300 INR = 2,060,800 INR total;
--  515,200 INR per city for 4 night-enabled stores)
SELECT
    d.city_clean,
    COUNT(*) AS night_orders,
    ROUND(
        (SUM(d.net_revenue - rc.rider_cost_per_order - 7.0) - 515200.0) / COUNT(*),
        2
    ) AS cm_per_night_order
FROM delivered_orders d
JOIN cost_rider_by_hour rc ON d.order_hour = rc.hour
WHERE d.since_launch = 1 AND d.is_night = 1
GROUP BY d.city_clean
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate (% of night customers with >= 2 orders since launch)
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT ROUND(100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END), 2) AS night_repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch
SELECT is_night, ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
FROM delivered_orders
WHERE since_launch = 1
GROUP BY is_night;

-- Q10: Duplicate order rows removed
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM orders_raw;

-- Q12: Experiment night orders per assigned user & % lift
WITH user_night AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(d.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN delivered_orders d
        ON e.customer_id = d.customer_id
        AND d.since_launch = 1
        AND d.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
)
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(night_orders) AS total_night_orders,
    ROUND(AVG(night_orders), 4) AS night_orders_per_user
FROM user_night
GROUP BY experiment_group;
