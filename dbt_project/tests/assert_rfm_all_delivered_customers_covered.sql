-- Fails if mart_rfm_segments does not cover 100% of customers with at least one delivered order.
WITH rfm_total AS (
    SELECT SUM(customer_count) AS rfm_customers
    FROM {{ ref('mart_rfm_segments') }}
),
delivered_cust AS (
    SELECT COUNT(DISTINCT customer_unique_id) AS delivered_customers
    FROM {{ ref('fact_orders') }}
    WHERE is_delivered
)
SELECT
    r.rfm_customers,
    d.delivered_customers,
    r.rfm_customers - d.delivered_customers AS diff
FROM rfm_total r
CROSS JOIN delivered_cust d
WHERE r.rfm_customers <> d.delivered_customers
