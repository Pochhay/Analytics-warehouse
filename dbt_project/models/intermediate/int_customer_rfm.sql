WITH delivered_orders AS (
    SELECT
        customer_unique_id,
        order_id,
        order_date,
        order_total_usd,
        review_score
    FROM {{ ref('int_orders_enriched') }}
    WHERE is_delivered
),
rfm_base AS (
    SELECT
        customer_unique_id,
        DATE_DIFF('day', MAX(order_date), DATE '2026-01-01') AS recency_days,
        COUNT(DISTINCT order_id) AS frequency_orders,
        SUM(order_total_usd) AS monetary_usd,
        AVG(CAST(review_score AS DOUBLE)) AS avg_review_score
    FROM delivered_orders
    GROUP BY customer_unique_id
),
scored AS (
    SELECT
        customer_unique_id,
        recency_days,
        frequency_orders,
        monetary_usd,
        avg_review_score,
        -- Invert recency so 5 = most recent buyer
        6 - NTILE(5) OVER (ORDER BY recency_days ASC, customer_unique_id ASC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency_orders ASC, monetary_usd ASC, customer_unique_id ASC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary_usd ASC, customer_unique_id ASC) AS m_score
    FROM rfm_base
)
SELECT
    customer_unique_id,
    recency_days,
    frequency_orders,
    monetary_usd,
    avg_review_score,
    r_score,
    f_score,
    m_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Potential Loyalists'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score = 1 AND f_score <= 2 THEN 'Lost'
        ELSE 'Hibernating'
    END AS rfm_segment
FROM scored
