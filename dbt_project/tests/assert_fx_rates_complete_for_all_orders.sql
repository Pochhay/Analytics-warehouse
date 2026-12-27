-- Fails if any date in dim_date or any order in fact_orders is missing a valid NBC FX rate.
SELECT
    'dim_date' AS source_table,
    CAST(full_date AS VARCHAR) AS key_val,
    fx_rate_khr_per_usd
FROM {{ ref('dim_date') }}
WHERE fx_rate_khr_per_usd IS NULL
   OR fx_rate_khr_per_usd < 3900
   OR fx_rate_khr_per_usd > 4300

UNION ALL

SELECT
    'fact_orders' AS source_table,
    order_id AS key_val,
    fx_rate_khr_per_usd
FROM {{ ref('fact_orders') }}
WHERE fx_rate_khr_per_usd IS NULL
   OR fx_rate_khr_per_usd < 3900
   OR fx_rate_khr_per_usd > 4300
