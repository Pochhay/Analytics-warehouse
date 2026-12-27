"""
Export all Star Schema & Analytical Mart tables from DuckDB to Parquet & CSV
for Power BI ingestion and zero-config Streamlit Community Cloud deployment.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse.duckdb"
PARQUET_DIR = ROOT / "exports" / "parquet"
CSV_DIR = ROOT / "exports" / "csv"
MANIFEST_PATH = ROOT / "exports" / "export_manifest.json"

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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Warehouse DB not found at {DB_PATH}. Run dbt build first.")

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH), read_only=True)
    manifest_tables: dict[str, dict] = {}
    total_parquet_bytes = 0
    try:
        print("Exporting marts.* tables to Parquet (Snappy) and CSV (UTF-8)...")
        for tbl in MART_TABLES:
            pq_path = PARQUET_DIR / f"{tbl}.parquet"
            csv_path = CSV_DIR / f"{tbl}.csv"

            con.execute(
                f"COPY marts.{tbl} TO '{pq_path.as_posix()}' (FORMAT PARQUET, COMPRESSION SNAPPY);"
            )
            con.execute(
                f"COPY marts.{tbl} TO '{csv_path.as_posix()}' (FORMAT CSV, HEADER true);"
            )

            row_cnt = con.execute(f"SELECT COUNT(*) FROM marts.{tbl}").fetchone()[0]
            pq_bytes = pq_path.stat().st_size
            csv_bytes = csv_path.stat().st_size
            total_parquet_bytes += pq_bytes

            manifest_tables[tbl] = {
                "row_count": int(row_cnt),
                "parquet_bytes": int(pq_bytes),
                "csv_bytes": int(csv_bytes),
                "parquet_sha256": sha256_file(pq_path),
            }
            print(
                f"  marts.{tbl:<26} {row_cnt:>8,} rows | "
                f"parquet {pq_bytes / 1024:>7.1f} KB | csv {csv_bytes / 1024:>8.1f} KB"
            )
    finally:
        con.close()

    total_pq_mb = total_parquet_bytes / (1024 * 1024)
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "synthetic": True,
        "dataset": "AngkorMart Commerce (Cambodian Multi-Branch Retail Benchmark)",
        "total_parquet_bytes": int(total_parquet_bytes),
        "total_parquet_mb": round(total_pq_mb, 2),
        "tables": manifest_tables,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Total Parquet bundle: {total_pq_mb:.2f} MB | Manifest: {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
