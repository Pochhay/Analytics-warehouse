WITH account_rollup AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT customer_account_id) AS account_count,
        MIN(customer_city) AS customer_city,
        MIN(customer_province) AS customer_province,
        MIN(loyalty_tier) AS loyalty_tier,
        MIN(signup_date) AS signup_date
    FROM {{ ref('stg_customers') }}
    GROUP BY customer_unique_id
),
order_rollup AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id) AS lifetime_orders,
        COUNT(DISTINCT CASE WHEN is_delivered THEN order_id END) AS delivered_orders,
        MIN(order_date) AS first_order_date,
        MAX(order_date) AS last_order_date,
        MIN(CASE WHEN is_delivered THEN order_date END) AS first_delivered_order_date,
        COALESCE(SUM(CASE WHEN is_delivered THEN order_total_usd ELSE 0 END), 0.0) AS lifetime_spend_usd,
        AVG(CASE WHEN is_delivered THEN order_total_usd END) AS avg_order_value_usd,
        MODE(branch_city) AS primary_branch_city,
        MODE(primary_payment_method) AS preferred_payment_method
    FROM {{ ref('int_orders_enriched') }}
    GROUP BY customer_unique_id
)
SELECT
    a.customer_unique_id,
    a.account_count,
    a.customer_city,
    a.customer_province,
    COALESCE(o.primary_branch_city, 'Unknown') AS primary_branch_city,
    a.loyalty_tier,
    a.signup_date,
    o.first_order_date,
    o.last_order_date,
    o.first_delivered_order_date,
    STRFTIME(COALESCE(o.first_delivered_order_date, o.first_order_date), '%Y-%m') AS cohort_month,
    COALESCE(o.lifetime_orders, 0) AS lifetime_orders,
    COALESCE(o.delivered_orders, 0) AS delivered_orders,
    ROUND(COALESCE(o.lifetime_spend_usd, 0.0), 2) AS lifetime_spend_usd,
    ROUND(COALESCE(o.avg_order_value_usd, 0.0), 2) AS avg_order_value_usd,
    (COALESCE(o.delivered_orders, 0) > 1) AS is_repeat_customer,
    COALESCE(o.preferred_payment_method, 'Unknown') AS preferred_payment_method,
    r.recency_days,
    r.r_score,
    r.f_score,
    r.m_score,
    COALESCE(r.rfm_segment, 'No Delivered Orders') AS rfm_segment
FROM account_rollup a
LEFT JOIN order_rollup o
    ON a.customer_unique_id = o.customer_unique_id
LEFT JOIN {{ ref('int_customer_rfm') }} r
    ON a.customer_unique_id = r.customer_unique_id
