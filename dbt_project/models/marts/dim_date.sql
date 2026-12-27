SELECT
    date_key,
    full_date,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    'Q' || EXTRACT(QUARTER FROM full_date)::VARCHAR || ' ' || EXTRACT(YEAR FROM full_date)::VARCHAR AS quarter_label,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    STRFTIME(full_date, '%B') AS month_name,
    STRFTIME(full_date, '%b') AS month_short,
    STRFTIME(full_date, '%Y-%m') AS year_month,
    EXTRACT(WEEK FROM full_date)::INTEGER AS week_of_year,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week,
    STRFTIME(full_date, '%A') AS day_name,
    (EXTRACT(ISODOW FROM full_date) IN (6, 7)) AS is_weekend,
    is_khmer_new_year,
    is_pchum_ben,
    is_water_festival,
    holiday_period,
    is_fx_published_day,
    ROUND(fx_rate_khr_per_usd, 2) AS fx_rate_khr_per_usd
FROM {{ ref('int_fx_calendar_daily') }}
ORDER BY full_date
