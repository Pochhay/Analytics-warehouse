-- Fails if any order or line item carries negative revenue, negative freight, or non-positive payment total.
SELECT
    'fact_orders' AS table_name,
    order_id AS record_key,
    gross_merchandise_value_usd AS checked_value
FROM {{ ref('fact_orders') }}
WHERE gross_merchandise_value_usd <= 0
   OR freight_usd < 0
   OR order_total_usd <= 0
   OR payment_total_usd <= 0

UNION ALL

SELECT
    'fact_order_items' AS table_name,
    order_item_sk AS record_key,
    item_revenue_usd AS checked_value
FROM {{ ref('fact_order_items') }}
WHERE item_revenue_usd <= 0
   OR freight_usd < 0
   OR quantity <= 0
