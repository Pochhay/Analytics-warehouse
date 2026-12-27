WITH products AS (
    SELECT
        TRIM(product_id) AS product_id,
        UPPER(TRIM(sku_code)) AS sku_code,
        LOWER(TRIM(category_raw)) AS category_key,
        TRIM(product_name_en) AS product_name_en,
        CAST(TRIM(unit_cost_usd) AS DOUBLE) AS unit_cost_usd,
        CAST(TRIM(weight_g) AS INTEGER) AS weight_g,
        CAST(TRIM(list_price_usd) AS DOUBLE) AS list_price_usd
    FROM {{ source('raw', 'raw_products') }}
)
SELECT
    p.product_id,
    p.sku_code,
    p.product_name_en,
    COALESCE(cm.category_en, 'Uncategorized') AS category_en,
    COALESCE(cm.department_en, 'Other') AS department_en,
    p.list_price_usd,
    p.unit_cost_usd,
    ROUND((p.list_price_usd - p.unit_cost_usd) / NULLIF(p.list_price_usd, 0) * 100.0, 2) AS gross_margin_pct,
    p.weight_g,
    CASE
        WHEN p.list_price_usd < 12 THEN 'Budget (<$12)'
        WHEN p.list_price_usd < 30 THEN 'Mid-Range ($12-$29)'
        WHEN p.list_price_usd < 60 THEN 'Premium ($30-$59)'
        ELSE 'High-Ticket ($60+)'
    END AS price_tier
FROM products p
LEFT JOIN {{ ref('stg_category_mapping') }} cm
    ON p.category_key = cm.category_key
QUALIFY ROW_NUMBER() OVER (PARTITION BY p.product_id ORDER BY p.sku_code) = 1
