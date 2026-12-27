SELECT
    oi.order_item_sk,
    oi.order_id,
    oi.order_item_id,
    o.order_date,
    fx.date_key AS order_date_key,
    oi.product_id,
    oi.seller_id,
    c.customer_unique_id,
    o.branch_id,
    o.branch_city,
    o.channel,
    o.order_status,
    (o.order_status = 'delivered') AS is_delivered,
    oi.quantity,
    oi.currency_native,
    fx.fx_rate_khr_per_usd,
    -- Convert native USD/KHR prices & freight to normalized USD
    CASE
        WHEN oi.currency_native = 'KHR' THEN oi.unit_price_native / fx.fx_rate_khr_per_usd
        ELSE oi.unit_price_native
    END AS unit_price_usd,
    CASE
        WHEN oi.currency_native = 'KHR' THEN oi.item_discount_native / fx.fx_rate_khr_per_usd
        ELSE oi.item_discount_native
    END AS item_discount_usd,
    CASE
        WHEN oi.currency_native = 'KHR'
            THEN (oi.unit_price_native * oi.quantity - oi.item_discount_native) / fx.fx_rate_khr_per_usd
        ELSE (oi.unit_price_native * oi.quantity - oi.item_discount_native)
    END AS item_revenue_usd,
    CASE
        WHEN oi.currency_native = 'KHR' THEN oi.freight_native / fx.fx_rate_khr_per_usd
        ELSE oi.freight_native
    END AS freight_usd,
    p.unit_cost_usd * oi.quantity AS item_cogs_usd,
    (
        CASE
            WHEN oi.currency_native = 'KHR'
                THEN (oi.unit_price_native * oi.quantity - oi.item_discount_native) / fx.fx_rate_khr_per_usd
            ELSE (oi.unit_price_native * oi.quantity - oi.item_discount_native)
        END
    ) - (p.unit_cost_usd * oi.quantity) AS item_gross_margin_usd
FROM {{ ref('stg_order_items') }} oi
INNER JOIN {{ ref('stg_orders') }} o
    ON oi.order_id = o.order_id
INNER JOIN {{ ref('stg_customers') }} c
    ON o.customer_account_id = c.customer_account_id
INNER JOIN {{ ref('stg_products') }} p
    ON oi.product_id = p.product_id
INNER JOIN {{ ref('int_fx_calendar_daily') }} fx
    ON o.order_date = fx.full_date
