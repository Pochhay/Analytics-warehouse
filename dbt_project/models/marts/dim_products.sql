SELECT
    product_id,
    sku_code,
    product_name_en,
    category_en,
    department_en,
    list_price_usd,
    unit_cost_usd,
    gross_margin_pct,
    weight_g,
    price_tier
FROM {{ ref('stg_products') }}
ORDER BY product_id
