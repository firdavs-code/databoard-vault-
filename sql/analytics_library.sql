-- ============================================================
-- Analytics SQL Library
-- Advanced queries for real-world data analysis
-- ============================================================


-- ── RFM Segmentation in SQL ────────────────────────────────

WITH rfm_base AS (
    SELECT
        customer_id,
        DATEDIFF(day, MAX(order_date), '2024-01-01')    AS recency,
        COUNT(DISTINCT order_id)                         AS frequency,
        SUM(amount)                                      AS monetary
    FROM orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
rfm_scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency DESC)            AS r_score,
        NTILE(5) OVER (ORDER BY frequency)               AS f_score,
        NTILE(5) OVER (ORDER BY monetary)                AS m_score
    FROM rfm_base
),
rfm_segmented AS (
    SELECT *,
        r_score + f_score + m_score AS rfm_total,
        CASE
            WHEN r_score + f_score + m_score >= 13 THEN 'Champions'
            WHEN r_score + f_score + m_score >= 10 THEN 'Loyal'
            WHEN r_score + f_score + m_score >= 7  THEN 'Potential'
            WHEN r_score + f_score + m_score >= 5  THEN 'At Risk'
            ELSE 'Lost'
        END AS segment
    FROM rfm_scored
)
SELECT
    segment,
    COUNT(*)                    AS customers,
    ROUND(AVG(recency), 1)      AS avg_recency_days,
    ROUND(AVG(frequency), 1)    AS avg_orders,
    ROUND(AVG(monetary), 2)     AS avg_spend,
    ROUND(SUM(monetary), 2)     AS total_revenue
FROM rfm_segmented
GROUP BY segment
ORDER BY total_revenue DESC;


-- ── Monthly Cohort Retention ───────────────────────────────

WITH first_purchase AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(order_date)) AS cohort_month
    FROM orders
    GROUP BY customer_id
),
monthly_orders AS (
    SELECT
        o.customer_id,
        DATE_TRUNC('month', o.order_date) AS order_month,
        fp.cohort_month,
        EXTRACT(EPOCH FROM (
            DATE_TRUNC('month', o.order_date) - fp.cohort_month
        )) / 2592000 AS months_since_first
    FROM orders o
    JOIN first_purchase fp ON o.customer_id = fp.customer_id
)
SELECT
    cohort_month,
    months_since_first,
    COUNT(DISTINCT customer_id) AS active_customers,
    ROUND(
        100.0 * COUNT(DISTINCT customer_id)
        / FIRST_VALUE(COUNT(DISTINCT customer_id))
          OVER (PARTITION BY cohort_month ORDER BY months_since_first),
        1
    ) AS retention_rate
FROM monthly_orders
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;


-- ── Revenue Attribution (First Touch vs Last Touch) ────────

WITH customer_journeys AS (
    SELECT
        customer_id,
        channel,
        event_date,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY event_date)        AS touch_order,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY event_date DESC)   AS reverse_order,
        COUNT(*) OVER (PARTITION BY customer_id)                                AS total_touches
    FROM marketing_touchpoints
),
attributed AS (
    SELECT
        c.customer_id,
        first_touch.channel  AS first_touch_channel,
        last_touch.channel   AS last_touch_channel,
        o.amount
    FROM (SELECT DISTINCT customer_id FROM customer_journeys) c
    JOIN customer_journeys first_touch ON c.customer_id = first_touch.customer_id
        AND first_touch.touch_order = 1
    JOIN customer_journeys last_touch ON c.customer_id = last_touch.customer_id
        AND last_touch.reverse_order = 1
    JOIN orders o ON c.customer_id = o.customer_id
)
SELECT
    first_touch_channel,
    COUNT(DISTINCT customer_id)         AS customers,
    ROUND(SUM(amount), 2)               AS first_touch_revenue,
    ROUND(AVG(amount), 2)               AS avg_order_value
FROM attributed
GROUP BY first_touch_channel
ORDER BY first_touch_revenue DESC;


-- ── Running 7-Day Revenue with Anomaly Flag ────────────────

WITH daily AS (
    SELECT
        DATE(order_date)        AS day,
        SUM(amount)             AS daily_revenue,
        COUNT(order_id)         AS orders
    FROM orders
    WHERE status = 'completed'
    GROUP BY DATE(order_date)
),
stats AS (
    SELECT *,
        AVG(daily_revenue) OVER (
            ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS rolling_7d_avg,
        STDDEV(daily_revenue) OVER (
            ORDER BY day ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS rolling_30d_std,
        AVG(daily_revenue) OVER (
            ORDER BY day ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS rolling_30d_avg
    FROM daily
)
SELECT *,
    ROUND((daily_revenue - rolling_30d_avg) / NULLIF(rolling_30d_std, 0), 2) AS z_score,
    CASE
        WHEN ABS((daily_revenue - rolling_30d_avg) / NULLIF(rolling_30d_std, 0)) > 2.5
        THEN 'ANOMALY'
        ELSE 'normal'
    END AS flag
FROM stats
ORDER BY day;


-- ── Product ABC Analysis ───────────────────────────────────

WITH product_revenue AS (
    SELECT
        p.product_id,
        p.name,
        p.category,
        SUM(oi.quantity * oi.unit_price)    AS total_revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY p.product_id, p.name, p.category
),
ranked AS (
    SELECT *,
        SUM(total_revenue) OVER ()                          AS grand_total,
        SUM(total_revenue) OVER (ORDER BY total_revenue DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_revenue
    FROM product_revenue
)
SELECT *,
    ROUND(total_revenue / grand_total * 100, 2)         AS revenue_pct,
    ROUND(cumulative_revenue / grand_total * 100, 2)    AS cumulative_pct,
    CASE
        WHEN cumulative_revenue / grand_total <= 0.80 THEN 'A'
        WHEN cumulative_revenue / grand_total <= 0.95 THEN 'B'
        ELSE 'C'
    END AS abc_class
FROM ranked
ORDER BY total_revenue DESC;
