SELECT
    TRIM(seller_id) AS seller_id,
    TRIM(seller_name) AS seller_name,
    TRIM(branch_id) AS branch_id,
    TRIM(branch_city) AS branch_city,
    TRIM(seller_province) AS seller_province,
    TRIM(seller_type) AS seller_type,
    CAST(TRIM(sla_target_days) AS INTEGER) AS sla_target_days
FROM {{ source('raw', 'raw_sellers') }}
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRIM(seller_id) ORDER BY seller_name) = 1
