-- Proves zero fan-out inflation: marts.fact_order_items and marts.fact_orders
-- must reconcile within $0.50 against deduplicated raw.raw_order_items normalized
-- with the daily NBC FX spine.
WITH dedup_raw_orders AS (
    SELECT
        TRIM(order_id) AS order_id,
        TRY_CAST(REPLACE(NULLIF(TRIM(order_purchase_ts), ''), '/', '-') AS DATE) AS order_date
    FROM {{ source('raw', 'raw_orders') }}
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY TRIM(order_id)
        ORDER BY TRY_CAST(REPLACE(NULLIF(TRIM(order_purchase_ts), ''), '/', '-') AS TIMESTAMP) ASC
    ) = 1
),
raw_norm AS (
    SELECT
        SUM(
            CASE
                WHEN UPPER(TRIM(oi.currency_code)) IN ('KHR', 'RIEL')
                    THEN (
                        CAST(TRIM(oi.unit_price_native) AS DOUBLE) * CAST(TRIM(oi.quantity) AS DOUBLE)
                        - CAST(TRIM(oi.item_discount_native) AS DOUBLE)
                        + CAST(TRIM(oi.freight_native) AS DOUBLE)
                    ) / fx.fx_rate_khr_per_usd
                ELSE (
                    CAST(TRIM(oi.unit_price_native) AS DOUBLE) * CAST(TRIM(oi.quantity) AS DOUBLE)
                    - CAST(TRIM(oi.item_discount_native) AS DOUBLE)
                    + CAST(TRIM(oi.freight_native) AS DOUBLE)
                )
            END
        ) AS raw_total_usd
    FROM {{ source('raw', 'raw_order_items') }} oi
    INNER JOIN dedup_raw_orders o
        ON TRIM(oi.order_id) = o.order_id
    INNER JOIN {{ ref('int_fx_calendar_daily') }} fx
        ON o.order_date = fx.full_date
),
mart_items AS (
    SELECT SUM(line_total_usd) AS items_total_usd
    FROM {{ ref('fact_order_items') }}
),
mart_orders AS (
    SELECT SUM(order_total_usd) AS orders_total_usd
    FROM {{ ref('fact_orders') }}
)
SELECT
    r.raw_total_usd,
    i.items_total_usd,
    o.orders_total_usd,
    ABS(r.raw_total_usd - i.items_total_usd) AS items_diff_usd,
    ABS(r.raw_total_usd - o.orders_total_usd) AS orders_diff_usd
FROM raw_norm r
CROSS JOIN mart_items i
CROSS JOIN mart_orders o
WHERE ABS(r.raw_total_usd - i.items_total_usd) > 0.50
   OR ABS(r.raw_total_usd - o.orders_total_usd) > 0.50
