WITH online_delivered AS (
    SELECT
        sla_bucket,
        order_id,
        order_total_usd,
        days_late,
        review_score,
        is_one_star_review,
        has_subsequent_order
    FROM {{ ref('fact_orders') }}
    WHERE is_delivered
      AND channel = 'Online Delivery'
      AND sla_bucket <> 'Not Delivered'
),
totals AS (
    SELECT COUNT(*) AS total_online_delivered
    FROM online_delivered
),
bucket_order AS (
    SELECT * FROM (VALUES
        ('On Time / Early', 1),
        ('1-3 Days Late', 2),
        ('4-6 Days Late', 3),
        ('7+ Days Late', 4)
    ) AS t(sla_bucket, sla_sort_order)
)
SELECT
    bo.sla_sort_order,
    od.sla_bucket,
    COUNT(*) AS delivered_orders,
    ROUND(100.0 * COUNT(*) / NULLIF(MAX(t.total_online_delivered), 0), 2) AS order_share_pct,
    ROUND(SUM(od.order_total_usd), 2) AS total_revenue_usd,
    ROUND(AVG(CAST(od.days_late AS DOUBLE)), 2) AS avg_days_late,
    COUNT(od.review_score) AS reviewed_orders,
    ROUND(AVG(CAST(od.review_score AS DOUBLE)), 2) AS avg_review_score,
    SUM(CASE WHEN od.review_score = 1 THEN 1 ELSE 0 END) AS one_star_orders,
    ROUND(
        100.0 * SUM(CASE WHEN od.review_score = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(od.review_score), 0),
        2
    ) AS one_star_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN od.has_subsequent_order THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0),
        2
    ) AS subsequent_repeat_rate_pct
FROM online_delivered od
INNER JOIN bucket_order bo
    ON od.sla_bucket = bo.sla_bucket
CROSS JOIN totals t
GROUP BY bo.sla_sort_order, od.sla_bucket
ORDER BY bo.sla_sort_order
