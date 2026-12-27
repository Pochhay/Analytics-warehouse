-- Fails if any cohort retention % falls outside [0, 100] or if Month 0 is not exactly 100.0%.
SELECT
    cohort_month,
    months_since_first_order,
    cohort_size_customers,
    active_customers,
    retention_pct
FROM {{ ref('mart_cohort_retention') }}
WHERE retention_pct < 0
   OR retention_pct > 100
   OR (months_since_first_order = 0 AND retention_pct <> 100.0)
   OR (active_customers > cohort_size_customers)
