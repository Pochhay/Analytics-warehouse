WITH cleaned AS (
    SELECT
        TRIM(customer_account_id) AS customer_account_id,
        TRIM(customer_unique_id) AS customer_unique_id,
        REGEXP_REPLACE(TRIM(phone_raw), '[^0-9]', '', 'g') AS phone_digits,
        TRIM(customer_city) AS customer_city_raw,
        TRIM(customer_province) AS customer_province,
        TRIM(loyalty_tier) AS loyalty_tier,
        CAST(TRIM(signup_date) AS DATE) AS signup_date
    FROM {{ source('raw', 'raw_customers') }}
),
city_norm AS (
    SELECT
        customer_account_id,
        customer_unique_id,
        CASE
            WHEN LEFT(phone_digits, 3) = '855' THEN '+855 ' || SUBSTR(phone_digits, 4)
            WHEN LEFT(phone_digits, 1) = '0' THEN '+855 ' || SUBSTR(phone_digits, 2)
            ELSE '+855 ' || phone_digits
        END AS phone_normalized,
        CASE LOWER(customer_city_raw)
            WHEN 'phnom penh' THEN 'Phnom Penh'
            WHEN 'kandal' THEN 'Kandal'
            WHEN 'kampong speu' THEN 'Kampong Speu'
            WHEN 'siem reap' THEN 'Siem Reap'
            WHEN 'battambang' THEN 'Battambang'
            WHEN 'sihanoukville' THEN 'Sihanoukville'
            WHEN 'kampot' THEN 'Kampot'
            ELSE customer_city_raw
        END AS customer_city,
        customer_province,
        loyalty_tier,
        signup_date
    FROM cleaned
)
SELECT
    customer_account_id,
    customer_unique_id,
    phone_normalized,
    customer_city,
    customer_province,
    loyalty_tier,
    signup_date
FROM city_norm
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_account_id ORDER BY signup_date ASC) = 1
