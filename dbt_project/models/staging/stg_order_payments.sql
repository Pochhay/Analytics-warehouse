WITH cleaned AS (
    SELECT
        TRIM(order_id) || '-' || TRIM(payment_sequential) AS payment_sk,
        TRIM(order_id) AS order_id,
        CAST(TRIM(payment_sequential) AS INTEGER) AS payment_sequential,
        CASE LOWER(TRIM(payment_method))
            WHEN 'khqr' THEN 'KHQR'
            WHEN 'cash' THEN 'Cash'
            WHEN 'card' THEN 'Card'
            WHEN 'wing' THEN 'Wing'
            WHEN 'voucher' THEN 'Voucher'
            ELSE TRIM(payment_method)
        END AS payment_method,
        CASE
            WHEN UPPER(TRIM(payment_currency)) IN ('KHR', 'RIEL') THEN 'KHR'
            WHEN UPPER(TRIM(payment_currency)) IN ('USD', 'US$') THEN 'USD'
            ELSE UPPER(TRIM(payment_currency))
        END AS payment_currency,
        CAST(TRIM(payment_amount_native) AS DOUBLE) AS payment_amount_native,
        CAST(TRIM(installments) AS INTEGER) AS installments
    FROM {{ source('raw', 'raw_order_payments') }}
)
SELECT *
FROM cleaned
QUALIFY ROW_NUMBER() OVER (PARTITION BY payment_sk ORDER BY order_id) = 1
