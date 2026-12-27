"""
Dual-mode DuckDB data access layer for the AngkorMart Commerce BI Dashboard.

- Locally: connects read-only to `data/warehouse.duckdb` (`marts.*`).
- Cloud (Streamlit Community Cloud): transparently mounts `exports/parquet/*.parquet`
  inside an in-memory DuckDB instance as `marts.*` views with zero code change.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse.duckdb"
PARQUET_DIR = ROOT / "exports" / "parquet"

MART_TABLES = [
    "dim_date",
    "dim_customers",
    "dim_products",
    "dim_sellers",
    "fact_orders",
    "fact_order_items",
    "mart_cohort_retention",
    "mart_rfm_segments",
    "mart_delivery_sla_impact",
]


def get_data_source_label() -> str:
    if DB_PATH.exists():
        return "DuckDB Warehouse (read-only)"
    if PARQUET_DIR.exists() and (PARQUET_DIR / "fact_orders.parquet").exists():
        return "Parquet Marts (in-memory DuckDB)"
    return "Unavailable"


@st.cache_resource(show_spinner=False)
def _get_connection() -> tuple[duckdb.DuckDBPyConnection, str]:
    if DB_PATH.exists():
        con = duckdb.connect(str(DB_PATH), read_only=True)
        return con, "duckdb"
    if PARQUET_DIR.exists() and (PARQUET_DIR / "fact_orders.parquet").exists():
        con = duckdb.connect(":memory:")
        con.execute("CREATE SCHEMA marts;")
        for tbl in MART_TABLES:
            p = (PARQUET_DIR / f"{tbl}.parquet").as_posix()
            con.execute(f"CREATE VIEW marts.{tbl} AS SELECT * FROM read_parquet('{p}');")
        return con, "parquet"
    raise FileNotFoundError(
        "Neither data/warehouse.duckdb nor exports/parquet/*.parquet found. "
        "Run .\\run_pipeline.ps1 first."
    )


@st.cache_data(show_spinner=False, ttl=600)
def load_all_marts() -> dict[str, pd.DataFrame]:
    """Load clean star-schema & mart tables into memory for snappy client filtering."""
    con, mode = _get_connection()
    data: dict[str, pd.DataFrame] = {}
    for tbl in MART_TABLES:
        data[tbl] = con.execute(f"SELECT * FROM marts.{tbl}").fetchdf()
    # Normalize date columns to datetime64 for consistent filtering
    data["dim_date"]["full_date"] = pd.to_datetime(data["dim_date"]["full_date"])
    data["fact_orders"]["order_date"] = pd.to_datetime(data["fact_orders"]["order_date"])
    data["fact_order_items"]["order_date"] = pd.to_datetime(data["fact_order_items"]["order_date"])
    data["mart_cohort_retention"]["cohort_date"] = pd.to_datetime(
        data["mart_cohort_retention"]["cohort_date"]
    )
    data["_mode"] = mode
    return data
