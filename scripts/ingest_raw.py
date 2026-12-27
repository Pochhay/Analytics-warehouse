"""
Raw CSV ingestion and automated data profiling for AngkorMart Commerce.

Loads all 9 raw CSV files into DuckDB schema `raw` (preserving messy strings so
cleaning happens transparently in dbt staging), then executes profiling queries
and writes docs/DATA_PROFILING_REPORT.md.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "warehouse.duckdb"
REPORT_PATH = ROOT / "docs" / "DATA_PROFILING_REPORT.md"

TABLES = [
    "raw_fx_rates",
    "raw_category_mapping",
    "raw_products",
    "raw_sellers",
    "raw_customers",
    "raw_orders",
    "raw_order_items",
    "raw_order_payments",
    "raw_order_reviews",
]


def ingest_raw_tables(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("DROP SCHEMA IF EXISTS raw CASCADE;")
    con.execute("CREATE SCHEMA raw;")
    for table in TABLES:
        csv_path = (RAW_DIR / f"{table}.csv").as_posix()
        # Keep raw columns as VARCHAR (all_varchar=true) so dirty timestamps/strings never fail ingestion
        con.execute(
            f"""
            CREATE TABLE raw.{table} AS
            SELECT * FROM read_csv_auto(
                '{csv_path}',
                header = true,
                all_varchar = true,
                ignore_errors = false
            );
            """
        )
        cnt = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
        print(f"  Loaded raw.{table}: {cnt:,} rows")


def generate_profiling_report(con: duckdb.DuckDBPyConnection) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "# Raw Data Profiling Report — AngkorMart Commerce",
        "",
        f"> **Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  ",
        "> **Source:** Synthetic Cambodian Multi-Branch Retail Benchmark (`seed=20260413`, 2024-01-01 to 2025-12-31)  ",
        "> **Disclosure:** All tables in `raw.*` are synthetically generated and transparently labeled for analytics engineering showcase.",
        "",
        "## 1. Table Row Counts & Key Null Audit",
        "",
        "| Table | Row Count | Columns | Key Null Highlights |",
        "| --- | ---: | ---: | --- |",
    ]

    for table in TABLES:
        row_cnt = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
        cols = [r[0] for r in con.execute(f"DESCRIBE raw.{table}").fetchall()]
        null_notes = []
        for col in cols:
            n_null = con.execute(
                f"SELECT COUNT(*) FROM raw.{table} WHERE {col} IS NULL OR TRIM({col}) = ''"
            ).fetchone()[0]
            if n_null > 0:
                pct = 100.0 * n_null / row_cnt if row_cnt else 0.0
                null_notes.append(f"`{col}`: {n_null:,} ({pct:.1f}%)")
        note_str = ", ".join(null_notes) if null_notes else "None"
        lines.append(f"| `raw.{table}` | {row_cnt:,} | {len(cols)} | {note_str} |")

    # Duplicate rows check
    dup_orders = con.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw.raw_orders"
    ).fetchone()[0]
    dup_reviews = con.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT review_id) FROM raw.raw_order_reviews"
    ).fetchone()[0]
    total_orders_raw = con.execute("SELECT COUNT(*) FROM raw.raw_orders").fetchone()[0]
    total_reviews_raw = con.execute("SELECT COUNT(*) FROM raw.raw_order_reviews").fetchone()[0]

    # Identity resolution check
    acct_cnt, uniq_cnt = con.execute(
        "SELECT COUNT(DISTINCT customer_account_id), COUNT(DISTINCT customer_unique_id) FROM raw.raw_customers"
    ).fetchone()
    acct_ratio = acct_cnt / uniq_cnt if uniq_cnt else 0.0

    # FX gaps check
    fx_days, total_cal_days = con.execute(
        """
        SELECT
            (SELECT COUNT(DISTINCT rate_date) FROM raw.raw_fx_rates WHERE rate_date >= '2024-01-01'),
            DATE_DIFF('day', DATE '2024-01-01', DATE '2025-12-31') + 1
        """
    ).fetchone()
    fx_missing_days = total_cal_days - fx_days

    # Dirty variants
    curr_variants = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT currency_code FROM raw.raw_order_items ORDER BY 1"
        ).fetchall()
    ]
    dirty_cat_cnt = con.execute(
        """
        SELECT COUNT(*) FROM raw.raw_products
        WHERE category_raw <> LOWER(TRIM(category_raw))
        """
    ).fetchone()[0]

    # Quantified naive fan-out inflation bug!
    # Comparing clean deduped item-level USD revenue vs naive raw_orders x raw_order_items x raw_order_payments join
    true_rev_usd, naive_rev_usd, split_orders_cnt = con.execute(
        """
        WITH fx AS (
            SELECT
                CAST(d AS DATE) AS full_date,
                COALESCE(
                    LAST_VALUE(CAST(r.nbc_mid_rate_khr AS DOUBLE) IGNORE NULLS)
                        OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
                    FIRST_VALUE(CAST(r.nbc_mid_rate_khr AS DOUBLE) IGNORE NULLS)
                        OVER (ORDER BY d ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING)
                ) AS fx_rate
            FROM generate_series(DATE '2024-01-01', DATE '2025-12-31', INTERVAL 1 DAY) AS t(d)
            LEFT JOIN (
                SELECT CAST(rate_date AS DATE) AS rate_date, MAX(nbc_mid_rate_khr) AS nbc_mid_rate_khr
                FROM raw.raw_fx_rates
                GROUP BY 1
            ) r ON CAST(t.d AS DATE) = r.rate_date
        ),
        dedup_orders AS (
            SELECT DISTINCT
                order_id,
                CAST(REPLACE(SUBSTR(order_purchase_ts, 1, 10), '/', '-') AS DATE) AS order_date
            FROM raw.raw_orders
        ),
        items_norm AS (
            SELECT
                oi.order_id,
                CASE
                    WHEN UPPER(TRIM(oi.currency_code)) IN ('KHR', 'RIEL')
                        THEN (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                              - CAST(oi.item_discount_native AS DOUBLE)
                              + CAST(oi.freight_native AS DOUBLE)) / fx.fx_rate
                    ELSE (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                          - CAST(oi.item_discount_native AS DOUBLE)
                          + CAST(oi.freight_native AS DOUBLE))
                END AS line_total_usd
            FROM raw.raw_order_items oi
            JOIN dedup_orders o ON oi.order_id = o.order_id
            JOIN fx ON o.order_date = fx.full_date
        ),
        naive_join AS (
            SELECT
                CASE
                    WHEN UPPER(TRIM(oi.currency_code)) IN ('KHR', 'RIEL')
                        THEN (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                              - CAST(oi.item_discount_native AS DOUBLE)
                              + CAST(oi.freight_native AS DOUBLE)) / fx.fx_rate
                    ELSE (CAST(oi.unit_price_native AS DOUBLE) * CAST(oi.quantity AS DOUBLE)
                          - CAST(oi.item_discount_native AS DOUBLE)
                          + CAST(oi.freight_native AS DOUBLE))
                END AS line_total_usd
            FROM raw.raw_orders o
            JOIN raw.raw_order_items oi ON o.order_id = oi.order_id
            JOIN raw.raw_order_payments op ON o.order_id = op.order_id
            JOIN fx ON CAST(REPLACE(SUBSTR(o.order_purchase_ts, 1, 10), '/', '-') AS DATE) = fx.full_date
        ),
        splits AS (
            SELECT COUNT(*) AS cnt
            FROM (
                SELECT order_id FROM raw.raw_order_payments GROUP BY order_id HAVING COUNT(*) > 1
            )
        )
        SELECT
            (SELECT SUM(line_total_usd) FROM items_norm),
            (SELECT SUM(line_total_usd) FROM naive_join),
            (SELECT cnt FROM splits);
        """
    ).fetchone()

    fanout_diff = naive_rev_usd - true_rev_usd
    fanout_pct = 100.0 * fanout_diff / true_rev_usd if true_rev_usd else 0.0

    # Timestamp format inconsistency count
    slash_ts_cnt = con.execute(
        "SELECT COUNT(*) FROM raw.raw_orders WHERE order_purchase_ts LIKE '%/%'"
    ).fetchone()[0]
    ws_status_cnt = con.execute(
        "SELECT COUNT(*) FROM raw.raw_orders WHERE order_status <> TRIM(order_status)"
    ).fetchone()[0]

    lines.extend(
        [
            "",
            "## 2. Diagnosed Data-Quality Issues & Engineering Traps",
            "",
            "| Issue | Observed Metric | Impact if Ignored | dbt Fix Layer |",
            "| --- | --- | --- | --- |",
            f"| Exact duplicate orders | **{dup_orders:,}** / {total_orders_raw:,} rows ({100.0*dup_orders/total_orders_raw:.2f}%) | Inflates order volume & GMV | `stg_orders` (`QUALIFY ROW_NUMBER()`) |",
            f"| Exact duplicate reviews | **{dup_reviews:,}** / {total_reviews_raw:,} rows ({100.0*dup_reviews/total_reviews_raw:.2f}%) | Skews avg rating & 1-star counts | `stg_order_reviews` |",
            f"| Identity split (`account_id` vs `unique_id`) | **{acct_cnt:,}** accounts for **{uniq_cnt:,}** unique customers (**{acct_ratio:.2f}×** ratio) | Understates repeat purchase rate & splits LTV | `stg_customers` → `dim_customers` |",
            f"| Split-payment fan-out trap | **{split_orders_cnt:,}** multi-leg orders → **${fanout_diff:,.2f}** (**+{fanout_pct:.2f}%**) overstatement | Severe revenue double-counting | `int_order_payments_agg` (1 row/order) |",
            f"| Weekday-only NBC FX calendar | **{fx_missing_days}** of {total_cal_days} days missing (weekends + holidays) | Drops ~31% of orders on inner join | `int_fx_calendar_daily` (LOCF spine) |",
            f"| Dirty currency labels | `{', '.join(curr_variants)}` | Silent FX conversion failures | `stg_order_items` normalization |",
            f"| Messy category casing/spaces | **{dirty_cat_cnt:,}** product rows | Duplicate categories in BI charts | `stg_category_mapping` + `stg_products` |",
            f"| Mixed timestamp formats (`/` vs `-`) | **{slash_ts_cnt:,}** order rows with `/` dates | Cast errors across SQL engines | `stg_orders` (`REPLACE`) |",
            f"| Status whitespace | **{ws_status_cnt:,}** order rows | Breaks `accepted_values` & KPI filters | `stg_orders` (`LOWER(TRIM())`) |",
            "",
            "## 3. Fan-Out Inflation Proof (Raw vs. Clean Grain)",
            "",
            "| Metric | Value (USD) |",
            "| --- | ---: |",
            f"| True deduplicated item + freight total (all orders) | ${true_rev_usd:,.2f} |",
            f"| Naive `raw_orders × raw_order_items × raw_order_payments` join | ${naive_rev_usd:,.2f} |",
            f"| **Phantom Overstatement Avoided** | **+${fanout_diff:,.2f} (+{fanout_pct:.2f}%)** |",
            "",
            "This reconciliation benchmark is enforced continuously by `dbt test` (`assert_order_items_reconcile_with_raw.sql`).",
            "",
        ]
    )

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote profiling report: {REPORT_PATH}")
    print(f"  Fan-out avoided: +${fanout_diff:,.2f} (+{fanout_pct:.2f}%) | Duplicate orders: {dup_orders:,}")


def main() -> None:
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw directory missing: {RAW_DIR}. Run scripts/fetch_data.py first.")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Remove stale WAL/DB cleanly for full reproducible rebuild
    for p in (DB_PATH, DB_PATH.with_suffix(".duckdb.wal")):
        if p.exists():
            p.unlink()

    print(f"Ingesting raw CSVs into DuckDB: {DB_PATH}")
    con = duckdb.connect(str(DB_PATH))
    try:
        ingest_raw_tables(con)
        generate_profiling_report(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
