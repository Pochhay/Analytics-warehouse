-- =============================================================================
-- AngkorMart Commerce — Executive SQL Analysis Showcase (DuckDB ANSI SQL)
-- Dataset: Synthetic Cambodian Multi-Branch Retail Benchmark (seed=20260413)
-- Demonstrates: CTEs, Window Functions, Cohort/Pareto Analytics, Reconciliation
-- =============================================================================

-- [QUERY: kpi_scorecard_yoy]
-- Executive KPI Scorecard by Calendar Year + USD/KHR Native Currency Mix
WITH yearly AS (
    SELECT
        d.year,
        COUNT(*) AS total_orders,
        SUM(CASE WHEN f.is_delivered THEN 1 ELSE 0 END) AS delivered_orders,
        SUM(CASE WHEN f.is_cancelled THEN 1 ELSE 0 END) AS cancelled_orders,
        ROUND(SUM(f.order_total_usd), 2) AS total_gmv_usd,
        ROUND(SUM(CASE WHEN f.is_delivered THEN f.order_total_usd ELSE 0 END), 2) AS delivered_revenue_usd,
        ROUND(SUM(CASE WHEN f.is_delivered THEN f.order_total_usd * f.fx_rate_khr_per_usd ELSE 0 END), 0) AS delivered_revenue_khr,
        ROUND(SUM(CASE WHEN f.is_delivered THEN f.order_margin_usd ELSE 0 END), 2) AS gross_margin_usd,
        ROUND(SUM(CASE WHEN f.is_delivered THEN f.gross_merchandise_value_usd ELSE 0 END), 2) AS delivered_gmv_ex_freight_usd,
        ROUND(AVG(CASE WHEN f.is_delivered THEN f.order_total_usd END), 2) AS aov_usd,
        ROUND(100.0 * SUM(CASE WHEN f.is_cancelled THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancellation_rate_pct,
        ROUND(
            100.0 * SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' AND f.is_on_time_delivery THEN 1 ELSE 0 END)
            / NULLIF(SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' THEN 1 ELSE 0 END), 0),
            2
        ) AS online_ontime_delivery_pct,
        ROUND(AVG(CASE WHEN f.is_delivered THEN CAST(f.review_score AS DOUBLE) END), 2) AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN f.primary_payment_method = 'KHQR' THEN 1 ELSE 0 END) / COUNT(*), 2) AS khqr_order_share_pct,
        ROUND(100.0 * SUM(CASE WHEN f.payment_currency_native = 'KHR' THEN 1 ELSE 0 END) / COUNT(*), 2) AS khr_native_order_share_pct,
        COUNT(DISTINCT CASE WHEN f.is_delivered THEN f.customer_unique_id END) AS unique_delivered_customers
    FROM marts.fact_orders f
    INNER JOIN marts.dim_date d
        ON f.order_date_key = d.date_key
    GROUP BY d.year
)
SELECT
    *,
    ROUND(100.0 * gross_margin_usd / NULLIF(delivered_gmv_ex_freight_usd, 0), 2) AS gross_margin_pct,
    ROUND(
        100.0 * (delivered_revenue_usd - LAG(delivered_revenue_usd) OVER (ORDER BY year))
        / NULLIF(LAG(delivered_revenue_usd) OVER (ORDER BY year), 0),
        2
    ) AS revenue_yoy_pct
FROM yearly
ORDER BY year;

-- [QUERY: fanout_reconciliation_proof]
-- Quantifies exact revenue overstatement caused by naive orders x items x payments join
WITH raw_fx AS (
    SELECT full_date, fx_rate_khr_per_usd
    FROM intermediate.int_fx_calendar_daily
),
naive AS (
    SELECT
        SUM(
            CASE
                WHEN UPPER(TRIM(oi.currency_code)) IN ('KHR', 'RIEL')
                    THEN (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                          - CAST(oi.item_discount_native AS DOUBLE)
                          + CAST(oi.freight_native AS DOUBLE)) / fx.fx_rate_khr_per_usd
                ELSE (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                      - CAST(oi.item_discount_native AS DOUBLE)
                      + CAST(oi.freight_native AS DOUBLE))
            END
        ) AS naive_total_usd,
        COUNT(*) AS naive_row_count
    FROM raw.raw_orders o
    INNER JOIN raw.raw_order_items oi ON TRIM(o.order_id) = TRIM(oi.order_id)
    INNER JOIN raw.raw_order_payments op ON TRIM(o.order_id) = TRIM(op.order_id)
    INNER JOIN raw_fx fx
        ON TRY_CAST(REPLACE(NULLIF(TRIM(o.order_purchase_ts), ''), '/', '-') AS DATE) = fx.full_date
),
clean_items AS (
    SELECT SUM(line_total_usd) AS clean_items_usd, COUNT(*) AS clean_item_rows
    FROM marts.fact_order_items
),
clean_orders AS (
    SELECT SUM(order_total_usd) AS clean_orders_usd, SUM(payment_total_usd) AS clean_payments_usd, COUNT(*) AS clean_order_rows
    FROM marts.fact_orders
)
SELECT
    ROUND(n.naive_total_usd, 2) AS naive_join_total_usd,
    n.naive_row_count,
    ROUND(ci.clean_items_usd, 2) AS mart_items_total_usd,
    ci.clean_item_rows,
    ROUND(co.clean_orders_usd, 2) AS mart_orders_total_usd,
    ROUND(co.clean_payments_usd, 2) AS mart_payments_total_usd,
    co.clean_order_rows,
    ROUND(n.naive_total_usd - co.clean_orders_usd, 2) AS fanout_overstatement_usd,
    ROUND(100.0 * (n.naive_total_usd - co.clean_orders_usd) / NULLIF(co.clean_orders_usd, 0), 2) AS fanout_overstatement_pct,
    ROUND(ABS(ci.clean_items_usd - co.clean_orders_usd), 4) AS items_vs_orders_variance_usd,
    ROUND(ABS(co.clean_orders_usd - co.clean_payments_usd), 2) AS orders_vs_payments_variance_usd
FROM naive n
CROSS JOIN clean_items ci
CROSS JOIN clean_orders co;

-- [QUERY: pareto_customer_concentration]
-- Pareto 80/20 concentration check across delivered customers (deciles)
WITH ranked AS (
    SELECT
        customer_unique_id,
        lifetime_spend_usd,
        NTILE(5) OVER (ORDER BY lifetime_spend_usd DESC, customer_unique_id ASC) AS spend_quintile,
        SUM(lifetime_spend_usd) OVER () AS total_rev_usd,
        COUNT(*) OVER () AS total_cust
    FROM marts.dim_customers
    WHERE delivered_orders > 0
)
SELECT
    spend_quintile,
    CASE spend_quintile
        WHEN 1 THEN 'Top 20% (Q1)'
        WHEN 2 THEN '20%-40% (Q2)'
        WHEN 3 THEN '40%-60% (Q3)'
        WHEN 4 THEN '60%-80% (Q4)'
        ELSE 'Bottom 20% (Q5)'
    END AS customer_tier,
    COUNT(*) AS customer_count,
    ROUND(SUM(lifetime_spend_usd), 2) AS tier_revenue_usd,
    ROUND(100.0 * SUM(lifetime_spend_usd) / MAX(total_rev_usd), 2) AS revenue_share_pct,
    ROUND(
        SUM(100.0 * SUM(lifetime_spend_usd) / MAX(total_rev_usd))
            OVER (ORDER BY spend_quintile ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
        2
    ) AS cumulative_revenue_share_pct,
    ROUND(AVG(lifetime_spend_usd), 2) AS avg_ltv_usd
FROM ranked
GROUP BY spend_quintile
ORDER BY spend_quintile;

-- [QUERY: category_branch_concentration]
-- Category & Branch revenue + gross margin contribution
SELECT
    p.category_en,
    p.department_en,
    COUNT(DISTINCT fi.order_id) AS delivered_orders,
    SUM(fi.quantity) AS units_sold,
    ROUND(SUM(fi.item_revenue_usd), 2) AS item_revenue_usd,
    ROUND(SUM(fi.item_gross_margin_usd), 2) AS gross_margin_usd,
    ROUND(100.0 * SUM(fi.item_gross_margin_usd) / NULLIF(SUM(fi.item_revenue_usd), 0), 2) AS gross_margin_pct,
    ROUND(100.0 * SUM(fi.item_revenue_usd) / SUM(SUM(fi.item_revenue_usd)) OVER (), 2) AS revenue_share_pct
FROM marts.fact_order_items fi
INNER JOIN marts.dim_products p
    ON fi.product_id = p.product_id
WHERE fi.is_delivered
GROUP BY p.category_en, p.department_en
ORDER BY item_revenue_usd DESC;

-- [QUERY: holiday_seasonality_lift]
-- Daily order & revenue lift during Khmer New Year, Pchum Ben, and Water Festival vs Regular Days
WITH daily_stats AS (
    SELECT
        d.full_date,
        d.holiday_period,
        COUNT(f.order_id) AS orders_per_day,
        SUM(CASE WHEN f.is_delivered THEN f.order_total_usd ELSE 0 END) AS delivered_rev_usd,
        SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' AND f.days_late > 0 THEN 1 ELSE 0 END) AS late_online_orders,
        SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' THEN 1 ELSE 0 END) AS total_online_orders
    FROM marts.dim_date d
    LEFT JOIN marts.fact_orders f
        ON d.date_key = f.order_date_key
    GROUP BY d.full_date, d.holiday_period
),
period_agg AS (
    SELECT
        holiday_period,
        COUNT(*) AS calendar_days,
        ROUND(AVG(orders_per_day), 2) AS avg_orders_per_day,
        ROUND(AVG(delivered_rev_usd), 2) AS avg_delivered_rev_per_day_usd,
        ROUND(100.0 * SUM(late_online_orders) / NULLIF(SUM(total_online_orders), 0), 2) AS online_late_rate_pct
    FROM daily_stats
    GROUP BY holiday_period
),
baseline AS (
    SELECT avg_orders_per_day AS base_orders, avg_delivered_rev_per_day_usd AS base_rev
    FROM period_agg
    WHERE holiday_period = 'Regular Period'
)
SELECT
    p.holiday_period,
    p.calendar_days,
    p.avg_orders_per_day,
    ROUND(100.0 * (p.avg_orders_per_day - b.base_orders) / b.base_orders, 1) AS order_volume_lift_pct,
    p.avg_delivered_rev_per_day_usd,
    ROUND(100.0 * (p.avg_delivered_rev_per_day_usd - b.base_rev) / b.base_rev, 1) AS revenue_lift_pct,
    p.online_late_rate_pct
FROM period_agg p
CROSS JOIN baseline b
ORDER BY p.avg_delivered_rev_per_day_usd DESC;

-- [QUERY: payment_rail_economics]
-- KHQR vs Cash (COD) vs Card vs Wing vs Voucher cancellation, repeat & AOV comparison
SELECT
    primary_payment_method,
    COUNT(*) AS total_orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
    SUM(CASE WHEN is_cancelled THEN 1 ELSE 0 END) AS cancelled_orders,
    ROUND(100.0 * SUM(CASE WHEN is_cancelled THEN 1 ELSE 0 END) / COUNT(*), 2) AS overall_cancel_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN channel = 'Online Delivery' AND is_cancelled THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN channel = 'Online Delivery' THEN 1 ELSE 0 END), 0),
        2
    ) AS online_cancel_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN is_delivered AND has_subsequent_order THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN is_delivered THEN 1 ELSE 0 END), 0),
        2
    ) AS repeat_order_rate_pct,
    ROUND(AVG(CASE WHEN is_delivered THEN order_total_usd END), 2) AS delivered_aov_usd,
    ROUND(SUM(CASE WHEN is_cancelled THEN order_total_usd ELSE 0 END), 2) AS cancelled_gmv_usd
FROM marts.fact_orders
GROUP BY primary_payment_method
ORDER BY total_orders DESC;

-- [QUERY: cohort_and_identity_summary]
-- Average retention curve across mature cohorts + identity-resolution proof
WITH retention_avg AS (
    SELECT
        months_since_first_order,
        COUNT(*) AS cohort_count,
        ROUND(SUM(active_customers) * 100.0 / SUM(cohort_size_customers), 2) AS weighted_retention_pct
    FROM marts.mart_cohort_retention
    GROUP BY months_since_first_order
)
SELECT
    months_since_first_order,
    cohort_count,
    weighted_retention_pct
FROM retention_avg
ORDER BY months_since_first_order;

-- [QUERY: rfm_segments_summary]
SELECT * FROM marts.mart_rfm_segments ORDER BY segment_sort_order;

-- [QUERY: delivery_sla_cliff]
SELECT * FROM marts.mart_delivery_sla_impact ORDER BY sla_sort_order;

-- [QUERY: top_10_bottleneck_sellers]
-- Top 10 sellers by late online shipment count (min 150 online delivered orders)
SELECT
    seller_id,
    seller_name,
    branch_id,
    branch_city,
    seller_type,
    online_delivered_orders,
    late_shipment_count,
    late_shipment_rate_pct,
    avg_days_late,
    avg_review_score,
    one_star_rate_pct,
    total_revenue_usd
FROM marts.dim_sellers
WHERE online_delivered_orders >= 150
ORDER BY late_shipment_count DESC
LIMIT 10;

-- [QUERY: branch_performance_summary]
SELECT
    f.branch_city,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN f.is_delivered THEN 1 ELSE 0 END) AS delivered_orders,
    ROUND(SUM(CASE WHEN f.is_delivered THEN f.order_total_usd ELSE 0 END), 2) AS delivered_revenue_usd,
    ROUND(100.0 * SUM(CASE WHEN f.is_delivered THEN f.order_total_usd ELSE 0 END) / SUM(SUM(CASE WHEN f.is_delivered THEN f.order_total_usd ELSE 0 END)) OVER (), 2) AS revenue_share_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' AND f.is_on_time_delivery THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.is_delivered AND f.channel = 'Online Delivery' THEN 1 ELSE 0 END), 0),
        2
    ) AS online_ontime_pct,
    ROUND(AVG(CASE WHEN f.is_delivered THEN CAST(f.review_score AS DOUBLE) END), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN f.primary_payment_method = 'KHQR' THEN 1 ELSE 0 END) / COUNT(*), 2) AS khqr_share_pct
FROM marts.fact_orders f
GROUP BY f.branch_city
ORDER BY delivered_revenue_usd DESC;

-- [QUERY: identity_resolution_impact]
SELECT
    COUNT(*) AS unique_customers,
    SUM(account_count) AS total_customer_accounts,
    SUM(CASE WHEN account_count > 1 THEN 1 ELSE 0 END) AS multi_account_customers,
    ROUND(100.0 * SUM(CASE WHEN account_count > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS multi_account_share_pct,
    SUM(CASE WHEN delivered_orders > 0 THEN 1 ELSE 0 END) AS delivered_customers,
    SUM(CASE WHEN is_repeat_customer THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(
        100.0 * SUM(CASE WHEN is_repeat_customer THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN delivered_orders > 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS repeat_customer_rate_pct
FROM marts.dim_customers;
