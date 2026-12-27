WITH cleaned AS (
    SELECT
        TRIM(order_id) || '-' || TRIM(order_item_id) AS order_item_sk,
        TRIM(order_id) AS order_id,
        CAST(TRIM(order_item_id) AS INTEGER) AS order_item_id,
        TRIM(product_id) AS product_id,
        TRIM(seller_id) AS seller_id,
        CAST(TRIM(quantity) AS INTEGER) AS quantity,
        CAST(TRIM(unit_price_native) AS DOUBLE) AS unit_price_native,
        CAST(TRIM(item_discount_native) AS DOUBLE) AS item_discount_native,
        CAST(TRIM(freight_native) AS DOUBLE) AS freight_native,
        CASE
            WHEN UPPER(TRIM(currency_code)) IN ('KHR', 'RIEL') THEN 'KHR'
            WHEN UPPER(TRIM(currency_code)) IN ('USD', 'US$') THEN 'USD'
            ELSE UPPER(TRIM(currency_code))
        END AS currency_native
    FROM {{ source('raw', 'raw_order_items') }}
)
SELECT *
FROM cleaned
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_item_sk ORDER BY order_id) = 1
