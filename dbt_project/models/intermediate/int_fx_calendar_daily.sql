WITH date_spine AS (
    SELECT CAST(d AS DATE) AS full_date
    FROM generate_series(DATE '2024-01-01', DATE '2025-12-31', INTERVAL 1 DAY) AS t(d)
),
fx_with_prior AS (
    SELECT
        ds.full_date,
        fx.nbc_mid_rate_khr AS raw_rate,
        -- LOCF over the full published feed (includes 2023-12-29 seed rate)
        LAST_VALUE(fx.nbc_mid_rate_khr IGNORE NULLS) OVER (
            ORDER BY ds.full_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS locf_rate,
        -- Fallback for any leading gap if 2024-01-01 has no prior row
        FIRST_VALUE(fx.nbc_mid_rate_khr IGNORE NULLS) OVER (
            ORDER BY ds.full_date
            ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING
        ) AS next_rate
    FROM date_spine ds
    LEFT JOIN {{ ref('stg_fx_rates') }} fx
        ON ds.full_date = fx.rate_date
),
pre_2024_seed AS (
    SELECT nbc_mid_rate_khr AS seed_rate
    FROM {{ ref('stg_fx_rates') }}
    WHERE rate_date < DATE '2024-01-01'
    ORDER BY rate_date DESC
    LIMIT 1
)
SELECT
    f.full_date,
    CAST(STRFTIME(f.full_date, '%Y%m%d') AS INTEGER) AS date_key,
    COALESCE(f.locf_rate, s.seed_rate, f.next_rate) AS fx_rate_khr_per_usd,
    (f.raw_rate IS NOT NULL) AS is_fx_published_day,
    (
        f.full_date BETWEEN DATE '2024-04-06' AND DATE '2024-04-16'
        OR f.full_date BETWEEN DATE '2025-04-06' AND DATE '2025-04-16'
    ) AS is_khmer_new_year,
    (
        f.full_date BETWEEN DATE '2024-09-24' AND DATE '2024-10-03'
        OR f.full_date BETWEEN DATE '2025-09-14' AND DATE '2025-09-23'
    ) AS is_pchum_ben,
    (
        f.full_date BETWEEN DATE '2024-11-10' AND DATE '2024-11-16'
        OR f.full_date BETWEEN DATE '2025-10-31' AND DATE '2025-11-06'
    ) AS is_water_festival,
    CASE
        WHEN f.full_date BETWEEN DATE '2024-04-06' AND DATE '2024-04-16'
          OR f.full_date BETWEEN DATE '2025-04-06' AND DATE '2025-04-16' THEN 'Khmer New Year'
        WHEN f.full_date BETWEEN DATE '2024-09-24' AND DATE '2024-10-03'
          OR f.full_date BETWEEN DATE '2025-09-14' AND DATE '2025-09-23' THEN 'Pchum Ben'
        WHEN f.full_date BETWEEN DATE '2024-11-10' AND DATE '2024-11-16'
          OR f.full_date BETWEEN DATE '2025-10-31' AND DATE '2025-11-06' THEN 'Water Festival'
        ELSE 'Regular Period'
    END AS holiday_period
FROM fx_with_prior f
CROSS JOIN pre_2024_seed s
