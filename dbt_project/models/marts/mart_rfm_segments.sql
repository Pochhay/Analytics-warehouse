WITH totals AS (
    SELECT
        COUNT(*) AS all_customers,
        SUM(monetary_usd) AS all_revenue_usd
    FROM {{ ref('int_customer_rfm') }}
),
segment_order AS (
    SELECT * FROM (VALUES
        ('Champions', 1),
        ('Loyal', 2),
        ('Potential Loyalists', 3),
        ('At Risk', 4),
        ('Hibernating', 5),
        ('Lost', 6)
    ) AS t(rfm_segment, segment_sort_order)
)
SELECT
    so.segment_sort_order,
    r.rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / NULLIF(MAX(t.all_customers), 0), 2) AS customer_share_pct,
    SUM(r.frequency_orders) AS total_delivered_orders,
    ROUND(SUM(r.monetary_usd), 2) AS total_revenue_usd,
    ROUND(100.0 * SUM(r.monetary_usd) / NULLIF(MAX(t.all_revenue_usd), 0), 2) AS revenue_share_pct,
    ROUND(AVG(r.recency_days), 1) AS avg_recency_days,
    ROUND(AVG(r.frequency_orders), 2) AS avg_frequency_orders,
    ROUND(AVG(r.monetary_usd), 2) AS avg_monetary_usd,
    ROUND(AVG(r.avg_review_score), 2) AS avg_review_score
FROM {{ ref('int_customer_rfm') }} r
INNER JOIN segment_order so
    ON r.rfm_segment = so.rfm_segment
CROSS JOIN totals t
GROUP BY so.segment_sort_order, r.rfm_segment
ORDER BY so.segment_sort_order
