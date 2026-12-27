WITH item_rollup AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(quantity) AS total_units,
        SUM(item_revenue_usd) AS gross_merchandise_value_usd,
        SUM(freight_usd) AS freight_usd,
        SUM(item_cogs_usd) AS order_cogs_usd,
        SUM(item_gross_margin_usd) AS order_margin_usd,
        SUM(item_revenue_usd + freight_usd) AS order_total_usd
    FROM {{ ref('int_order_items_enriched') }}
    GROUP BY order_id
),
base AS (
    SELECT
        o.order_id,
        fx.date_key AS order_date_key,
        o.order_date,
        o.order_purchase_ts,
        o.order_shipped_ts,
        o.order_delivered_ts,
        o.order_estimated_delivery_date,
        c.customer_unique_id,
        o.customer_account_id,
        o.branch_id,
        o.branch_city,
        o.channel,
        o.order_status,
        (o.order_status = 'delivered') AS is_delivered,
        (o.order_status = 'cancelled') AS is_cancelled,
        (o.order_status = 'returned') AS is_returned,
        fx.fx_rate_khr_per_usd,
        fx.holiday_period,
        ir.item_count,
        ir.total_units,
        ir.gross_merchandise_value_usd,
        ir.freight_usd,
        ir.order_cogs_usd,
        ir.order_margin_usd,
        ir.order_total_usd,
        pay.payment_total_usd,
        pay.payment_count,
        pay.primary_payment_method,
        pay.primary_payment_currency,
        pay.has_khqr,
        pay.has_cash,
        pay.has_voucher,
        rev.review_score,
        rev.review_comment,
        CASE WHEN rev.review_score = 1 THEN 1 ELSE 0 END AS is_one_star_review,
        CASE
            WHEN o.order_status = 'delivered' AND o.order_delivered_ts IS NOT NULL
                THEN DATE_DIFF('day', o.order_date, CAST(o.order_delivered_ts AS DATE))
            ELSE NULL
        END AS delivery_days,
        CASE
            WHEN o.channel = 'Online Delivery' AND o.order_status = 'delivered' AND o.order_estimated_delivery_date IS NOT NULL
                THEN DATE_DIFF('day', o.order_date, o.order_estimated_delivery_date)
            WHEN o.order_status = 'delivered' THEN 0
            ELSE NULL
        END AS estimated_delivery_days,
        CASE
            WHEN o.channel = 'Online Delivery' AND o.order_status = 'delivered' AND o.order_delivered_ts IS NOT NULL
                THEN DATE_DIFF('day', o.order_estimated_delivery_date, CAST(o.order_delivered_ts AS DATE))
            WHEN o.order_status = 'delivered' THEN 0
            ELSE NULL
        END AS days_late
    FROM {{ ref('stg_orders') }} o
    INNER JOIN {{ ref('stg_customers') }} c
        ON o.customer_account_id = c.customer_account_id
    INNER JOIN {{ ref('int_fx_calendar_daily') }} fx
        ON o.order_date = fx.full_date
    INNER JOIN item_rollup ir
        ON o.order_id = ir.order_id
    INNER JOIN {{ ref('int_order_payments_agg') }} pay
        ON o.order_id = pay.order_id
    LEFT JOIN {{ ref('stg_order_reviews') }} rev
        ON o.order_id = rev.order_id
),
with_sla AS (
    SELECT
        *,
        CASE
            WHEN is_delivered AND days_late <= 0 THEN TRUE
            WHEN is_delivered THEN FALSE
            ELSE NULL
        END AS is_on_time_delivery,
        CASE
            WHEN NOT is_delivered OR days_late IS NULL THEN 'Not Delivered'
            WHEN days_late <= 0 THEN 'On Time / Early'
            WHEN days_late <= 3 THEN '1-3 Days Late'
            WHEN days_late <= 6 THEN '4-6 Days Late'
            ELSE '7+ Days Late'
        END AS sla_bucket
    FROM base
),
-- Compute customer lifecycle metrics strictly on delivered orders for repeat & SLA impact
delivered_seq AS (
    SELECT
        order_id,
        ROW_NUMBER() OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_ts ASC, order_id ASC
        ) AS delivered_order_number,
        MIN(order_date) OVER (PARTITION BY customer_unique_id) AS first_delivered_order_date,
        LEAD(order_date) OVER (
            PARTITION BY customer_unique_id
            ORDER BY order_purchase_ts ASC, order_id ASC
        ) AS next_delivered_order_date
    FROM with_sla
    WHERE is_delivered
)
SELECT
    w.*,
    COALESCE(ds.delivered_order_number, NULL) AS delivered_order_number,
    ROW_NUMBER() OVER (
        PARTITION BY w.customer_unique_id
        ORDER BY w.order_purchase_ts ASC, w.order_id ASC
    ) AS customer_order_number,
    MIN(w.order_date) OVER (PARTITION BY w.customer_unique_id) AS first_order_date,
    ds.first_delivered_order_date,
    CASE
        WHEN w.is_delivered THEN (ds.delivered_order_number > 1)
        ELSE (ROW_NUMBER() OVER (PARTITION BY w.customer_unique_id ORDER BY w.order_purchase_ts ASC, w.order_id ASC) > 1)
    END AS is_repeat_order,
    ds.next_delivered_order_date AS next_order_date,
    (ds.next_delivered_order_date IS NOT NULL) AS has_subsequent_order
FROM with_sla w
LEFT JOIN delivered_seq ds
    ON w.order_id = ds.order_id
