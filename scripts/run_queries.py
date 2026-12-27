"""
Execute all named SQL queries in sql/analysis_queries.sql against DuckDB
and persist verified JSON outputs into docs/verified_metrics.json.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse.duckdb"
SQL_PATH = ROOT / "sql" / "analysis_queries.sql"
OUT_PATH = ROOT / "docs" / "verified_metrics.json"


def json_default(val: Any) -> Any:
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    return str(val)


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    pattern = re.compile(r"^--\s*\[QUERY:\s*([a-zA-Z0-9_]+)\s*\]\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        body = sql_text[start:end].strip().rstrip(";").strip()
        queries.append((name, body))
    return queries


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Warehouse DB missing: {DB_PATH}")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    sql_text = SQL_PATH.read_text(encoding="utf-8")
    queries = parse_named_queries(sql_text)

    con = duckdb.connect(str(DB_PATH), read_only=True)
    results: dict[str, Any] = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "synthetic": True,
        "dataset": "AngkorMart Commerce (Cambodian Multi-Branch Retail Benchmark, seed=20260413)",
        "queries": {},
    }
    try:
        for name, sql in queries:
            rel = con.execute(sql)
            cols = [desc[0] for desc in rel.description]
            rows = [dict(zip(cols, row)) for row in rel.fetchall()]
            results["queries"][name] = rows
            print(f"  Executed [{name}]: {len(rows)} row(s)")
    finally:
        con.close()

    OUT_PATH.write_text(
        json.dumps(results, indent=2, default=json_default),
        encoding="utf-8",
    )
    print(f"Saved verified metrics JSON: {OUT_PATH}")


if __name__ == "__main__":
    main()
