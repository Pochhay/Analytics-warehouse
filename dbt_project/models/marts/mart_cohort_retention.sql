WITH delivered AS (
    SELECT
        customer_unique_id,
        DATE_TRUNC('month', order_date)::DATE AS order_month,
        DATE_TRUNC('month', first_delivered_order_date)::DATE AS cohort_date,
        order_id,
        order_total_usd
    FROM {{ ref('fact_orders') }}
    WHERE is_delivered
      AND first_delivered_order_date IS NOT NULL
),
cohort_sizes AS (
    SELECT
        cohort_date,
        COUNT(DISTINCT customer_unique_id) AS cohort_size_customers
    FROM delivered
    GROUP BY cohort_date
),
activity AS (
    SELECT
        d.cohort_date,
        DATE_DIFF('month', d.cohort_date, d.order_month) AS months_since_first_order,
        COUNT(DISTINCT d.customer_unique_id) AS active_customers,
        COUNT(DISTINCT d.order_id) AS cohort_orders,
        ROUND(SUM(d.order_total_usd), 2) AS cohort_revenue_usd
    FROM delivered d
    WHERE DATE_DIFF('month', d.cohort_date, d.order_month) BETWEEN 0 AND 12
    GROUP BY d.cohort_date, DATE_DIFF('month', d.cohort_date, d.order_month)
)
SELECT
    STRFTIME(a.cohort_date, '%Y-%m') AS cohort_month,
    a.cohort_date,
    a.months_since_first_order,
    cs.cohort_size_customers,
    a.active_customers,
    ROUND(100.0 * a.active_customers / NULLIF(cs.cohort_size_customers, 0), 2) AS retention_pct,
    a.cohort_orders,
    a.cohort_revenue_usd,
    ROUND(a.cohort_revenue_usd / NULLIF(cs.cohort_size_customers, 0), 2) AS revenue_per_cohort_customer_usd
FROM activity a
INNER JOIN cohort_sizes cs
    ON a.cohort_date = cs.cohort_date
ORDER BY a.cohort_date, a.months_since_first_order
