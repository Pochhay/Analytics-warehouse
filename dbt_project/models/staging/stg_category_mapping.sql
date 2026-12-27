SELECT
    LOWER(TRIM(category_raw)) AS category_key,
    TRIM(category_en) AS category_en,
    TRIM(department_en) AS department_en
FROM {{ source('raw', 'raw_category_mapping') }}
QUALIFY ROW_NUMBER() OVER (PARTITION BY LOWER(TRIM(category_raw)) ORDER BY category_en) = 1
