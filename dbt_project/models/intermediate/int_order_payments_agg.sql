WITH payments_usd AS (
    SELECT
        p.order_id,
        p.payment_sequential,
        p.payment_method,
        p.payment_currency,
        p.installments,
        CASE
            WHEN p.payment_currency = 'KHR' THEN p.payment_amount_native / fx.fx_rate_khr_per_usd
            ELSE p.payment_amount_native
        END AS payment_amount_usd
    FROM {{ ref('stg_order_payments') }} p
    INNER JOIN {{ ref('stg_orders') }} o
        ON p.order_id = o.order_id
    INNER JOIN {{ ref('int_fx_calendar_daily') }} fx
        ON o.order_date = fx.full_date
),
ranked_primary AS (
    SELECT
        order_id,
        payment_method AS primary_payment_method,
        payment_currency AS primary_payment_currency
    FROM payments_usd
    -- Attribute order to highest-USD non-voucher rail (fallback to highest-USD if voucher-only)
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY order_id
        ORDER BY
            CASE WHEN payment_method = 'Voucher' THEN 1 ELSE 0 END ASC,
            payment_amount_usd DESC,
            payment_sequential ASC
    ) = 1
),
agg AS (
    SELECT
        order_id,
        SUM(payment_amount_usd) AS payment_total_usd,
        COUNT(*) AS payment_count,
        MAX(CASE WHEN payment_method = 'KHQR' THEN 1 ELSE 0 END) = 1 AS has_khqr,
        MAX(CASE WHEN payment_method = 'Cash' THEN 1 ELSE 0 END) = 1 AS has_cash,
        MAX(CASE WHEN payment_method = 'Voucher' THEN 1 ELSE 0 END) = 1 AS has_voucher,
        MAX(installments) AS max_installments
    FROM payments_usd
    GROUP BY order_id
)
SELECT
    a.order_id,
    a.payment_total_usd,
    a.payment_count,
    r.primary_payment_method,
    r.primary_payment_currency,
    a.has_khqr,
    a.has_cash,
    a.has_voucher,
    a.max_installments
FROM agg a
INNER JOIN ranked_primary r
    ON a.order_id = r.order_id
