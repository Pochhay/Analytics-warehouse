# Raw Data Profiling Report — AngkorMart Commerce

> **Generated:** 2026-12-27 08:59 UTC  
> **Source:** Synthetic Cambodian Multi-Branch Retail Benchmark (`seed=20260413`, 2024-01-01 to 2025-12-31)  
> **Disclosure:** All tables in `raw.*` are synthetically generated and transparently labeled for analytics engineering showcase.

## 1. Table Row Counts & Key Null Audit

| Table | Row Count | Columns | Key Null Highlights |
| --- | ---: | ---: | --- |
| `raw.raw_fx_rates` | 491 | 5 | None |
| `raw.raw_category_mapping` | 20 | 3 | None |
| `raw.raw_products` | 320 | 7 | None |
| `raw.raw_sellers` | 65 | 7 | None |
| `raw.raw_customers` | 27,276 | 7 | None |
| `raw.raw_orders` | 60,050 | 10 | `order_shipped_ts`: 3,159 (5.3%), `order_delivered_ts`: 4,473 (7.4%) |
| `raw.raw_order_items` | 104,934 | 9 | None |
| `raw.raw_order_payments` | 71,282 | 6 | None |
| `raw.raw_order_reviews` | 48,419 | 5 | `review_comment`: 16,835 (34.8%) |

## 2. Diagnosed Data-Quality Issues & Engineering Traps

| Issue | Observed Metric | Impact if Ignored | dbt Fix Layer |
| --- | --- | --- | --- |
| Exact duplicate orders | **239** / 60,050 rows (0.40%) | Inflates order volume & GMV | `stg_orders` (`QUALIFY ROW_NUMBER()`) |
| Exact duplicate reviews | **192** / 48,419 rows (0.40%) | Skews avg rating & 1-star counts | `stg_order_reviews` |
| Identity split (`account_id` vs `unique_id`) | **27,276** accounts for **24,000** unique customers (**1.14×** ratio) | Understates repeat purchase rate & splits LTV | `stg_customers` → `dim_customers` |
| Split-payment fan-out trap | **9,395** multi-leg orders → **$876,364.48** (**+21.22%**) overstatement | Severe revenue double-counting | `int_order_payments_agg` (1 row/order) |
| Weekday-only NBC FX calendar | **241** of 731 days missing (weekends + holidays) | Drops ~31% of orders on inner join | `int_fx_calendar_daily` (LOCF spine) |
| Dirty currency labels | `KHR, Riel, US$, USD, khr, usd` | Silent FX conversion failures | `stg_order_items` normalization |
| Messy category casing/spaces | **34** product rows | Duplicate categories in BI charts | `stg_category_mapping` + `stg_products` |
| Mixed timestamp formats (`/` vs `-`) | **7,224** order rows with `/` dates | Cast errors across SQL engines | `stg_orders` (`REPLACE`) |
| Status whitespace | **1,739** order rows | Breaks `accepted_values` & KPI filters | `stg_orders` (`LOWER(TRIM())`) |

## 3. Fan-Out Inflation Proof (Raw vs. Clean Grain)

| Metric | Value (USD) |
| --- | ---: |
| True deduplicated item + freight total (all orders) | $4,130,145.65 |
| Naive `raw_orders × raw_order_items × raw_order_payments` join | $5,006,510.13 |
| **Phantom Overstatement Avoided** | **+$876,364.48 (+21.22%)** |

This reconciliation benchmark is enforced continuously by `dbt test` (`assert_order_items_reconcile_with_raw.sql`).
