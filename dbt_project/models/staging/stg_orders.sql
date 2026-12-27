WITH cleaned AS (
    SELECT
        TRIM(order_id) AS order_id,
        TRIM(customer_account_id) AS customer_account_id,
        TRIM(branch_id) AS branch_id,
        TRIM(branch_city) AS branch_city,
        TRIM(channel) AS channel,
        LOWER(TRIM(order_status)) AS order_status,
        TRY_CAST(REPLACE(NULLIF(TRIM(order_purchase_ts), ''), '/', '-') AS TIMESTAMP) AS order_purchase_ts,
        TRY_CAST(REPLACE(NULLIF(TRIM(order_shipped_ts), ''), '/', '-') AS TIMESTAMP) AS order_shipped_ts,
        TRY_CAST(REPLACE(NULLIF(TRIM(order_delivered_ts), ''), '/', '-') AS TIMESTAMP) AS order_delivered_ts,
        TRY_CAST(NULLIF(TRIM(order_estimated_delivery_date), '') AS DATE) AS order_estimated_delivery_date
    FROM {{ source('raw', 'raw_orders') }}
)
SELECT
    order_id,
    customer_account_id,
    branch_id,
    branch_city,
    channel,
    order_status,
    order_purchase_ts,
    CAST(order_purchase_ts AS DATE) AS order_date,
    order_shipped_ts,
    order_delivered_ts,
    order_estimated_delivery_date
FROM cleaned
WHERE order_id IS NOT NULL
  AND order_purchase_ts IS NOT NULL
-- Deduplicate exact POS/webhook retry duplicates
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY order_purchase_ts ASC, order_delivered_ts DESC NULLS LAST
) = 1
