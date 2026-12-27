WITH source AS (
    SELECT * FROM {{ source('raw', 'raw_fx_rates') }}
),
cleaned AS (
    SELECT
        CAST(TRIM(rate_date) AS DATE) AS rate_date,
        UPPER(TRIM(base_currency)) AS base_currency,
        UPPER(TRIM(quote_currency)) AS quote_currency,
        CAST(TRIM(nbc_mid_rate_khr) AS DOUBLE) AS nbc_mid_rate_khr,
        TRIM(source) AS fx_source
    FROM source
    WHERE rate_date IS NOT NULL
      AND nbc_mid_rate_khr IS NOT NULL
)
SELECT
    rate_date,
    base_currency,
    quote_currency,
    nbc_mid_rate_khr,
    fx_source
FROM cleaned
QUALIFY ROW_NUMBER() OVER (PARTITION BY rate_date ORDER BY fx_source) = 1
