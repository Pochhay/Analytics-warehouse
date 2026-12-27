# AngkorMart Commerce — End-to-End Analytics Warehouse & Interactive BI Showcase

[![dbt build](https://img.shields.io/badge/dbt%20build-141%2F141%20PASS-10B981?style=flat-square&logo=dbt)](dbt_project/)
[![DuckDB](https://img.shields.io/badge/Warehouse-DuckDB%202.0-FFF000?style=flat-square&logo=duckdb&logoColor=000)](scripts/ingest_raw.py)
[![Power BI](https://img.shields.io/badge/BI-Power%20BI%20Star%20Schema%20%2B%20DAX-F2C811?style=flat-square&logo=powerbi&logoColor=000)](powerbi/)
[![Streamlit](https://img.shields.io/badge/Live%20Web%20BI-Streamlit%20%2B%20Plotly-FF4B4B?style=flat-square&logo=streamlit&logoColor=fff)](dashboard/)
[![Synthetic Benchmark](https://img.shields.io/badge/Dataset-Synthetic%20Cambodia%20(seed%3D20260413)-F59E0B?style=flat-square)](docs/DATA_PROFILING_REPORT.md)

> **Transparency Disclosure:** This showcase uses a deterministic, transparently labeled **synthetic Cambodian multi-branch retail benchmark** (`seed=20260413`, 2024-01-01 to 2025-12-31). Every metric in this README, the executive memo, Power BI DAX pack, and web dashboard is computed directly via verified SQL queries on the built DuckDB warehouse (`docs/verified_metrics.json`). It is **not** real company data.

---

## Overview

This repository ships an end-to-end, reproducible analytics engineering & BI stack demonstrating **dimensional modeling, data reconciliation, dbt testing, and executive storytelling** anchored in Cambodian retail realities:
- **Dual-currency USD / KHR normalization** with weekday-only National Bank of Cambodia (NBC) reference FX rates requiring **Last-Observation-Carried-Forward (LOCF)** calendar spine interpolation.
- **Payment rail economics:** KHQR adoption surge vs. Cash-on-Delivery (COD) cancellation risk & split-payment fan-out protection.
- **Multi-branch regional operations:** Phnom Penh (`PP-BKK1`, `PP-ToulKork`, `PP-SenSok`), Siem Reap (`SR-PubStreet`, `SR-WatBo`), and Sihanoukville (`SHV-Otres`, `SHV-Downtown`).
- **Cambodian holiday seasonality:** Khmer New Year, Pchum Ben, and Water Festival demand & logistics stress.

---

## End-to-End Architecture

```mermaid
flowchart LR
    RAW["9 Raw CSVs<br/>(Untouched + Messy)"] --> ING["scripts/ingest_raw.py<br/>(DuckDB schema: raw)"]
    ING --> STG["dbt staging (9 views)<br/>dedupe · FX/phone/category clean"]
    STG --> INT["dbt intermediate (5 views)<br/>LOCF FX · payment agg · RFM · SLA"]
    INT --> MRT["dbt marts (9 tables)<br/>Star Schema + Analytical Marts"]
    MRT --> TST["118 dbt Tests<br/>(incl. raw-to-mart reconciliation)"]
    MRT --> PBI["Power BI Pack<br/>Parquet · Star Schema · DAX"]
    MRT --> WEB["Streamlit + Plotly<br/>Live 3-Page Web BI App"]
    MRT --> MEM["Executive Insights<br/>SQL-Backed Business Memo"]
```

### Star Schema Dimensional Model

```mermaid
erDiagram
    dim_date ||--o{ fact_orders : "date_key -> order_date_key"
    dim_date ||--o{ fact_order_items : "date_key -> order_date_key"
    dim_customers ||--o{ fact_orders : "customer_unique_id"
    dim_products ||--o{ fact_order_items : "product_id"
    dim_sellers ||--o{ fact_order_items : "seller_id"
```

Strict grain separation eliminates double-counting:
- **`fact_orders`** (1 row = 1 `order_id` — **59,811** deduplicated orders, payments pre-aggregated to 1 row/order)
- **`fact_order_items`** (1 row = 1 `order_item_sk` — **104,934** line items with FX-normalized USD revenue, COGS & margin)
- **Dimensions:** `dim_date` (731 continuous days), `dim_customers` (24,000 resolved unique customers), `dim_products` (320 SKUs), `dim_sellers` (65 hubs & 3P merchants)
- **Analytical Marts:** `mart_cohort_retention` (M0–M12), `mart_rfm_segments` (6 tiers), `mart_delivery_sla_impact` (lateness cliff vs. ratings & repeat rate)

---

## Verified Key Metrics (Warehouse Output)

| Metric | 2024 | 2025 | Highlights |
| --- | ---: | ---: | --- |
| **Delivered Revenue (USD)** | `$1,554,840.87` | `$2,261,221.33` | **+45.43% YoY** |
| **Delivered Revenue (KHR)** | `៛6.32B` | `៛9.18B` | Daily LOCF NBC FX normalized |
| **Total Orders / Delivered** | `24,828` / `23,021` | `34,983` / `32,337` | `59,811` deduplicated orders total |
| **Average Order Value (AOV)** | `$67.54` | `$69.93` | Gross Margin **35.81%–36.10%** |
| **KHQR Order Share** | `44.53%` | `57.97%` | **+13.4 pts** digital rail shift |
| **Cancellation Rate (Overall)** | `5.42%` | `4.40%` | Online COD **15.04%** vs. KHQR **2.63%** (**5.7×**) |
| **Online On-Time SLA** | `76.58%` | `77.18%` | SHV lags at **56.22%** vs. PP **81.75%** |
| **Top 20% Pareto Revenue Share** | — | — | **55.62%** (`$2.12M` from `4,641` customers) |
| **M0 → M1 Cohort Retention** | — | — | **100.0% → 20.80%** (M12: **3.66%**) |

### Data Quality & Reconciliation Proof (`dbt build`: `PASS=141 WARN=0 ERROR=0`)

| Check | Result |
| --- | --- |
| **Split-payment fan-out avoided** (naive join vs. mart) | **+\$876,364.48 (+21.22%)** phantom revenue prevented |
| **`fact_order_items` vs. `fact_orders` variance** | **\$0.0000** |
| **`fact_orders` vs. `payment_total_usd` variance** | **\$0.00** |
| **Duplicate orders & reviews removed** | `239` orders (`0.40%`) · `192` reviews (`0.40%`) |
| **Customer identity resolution** | `27,276` accounts → `24,000` unique (`3,276` multi-account) |
| **NBC FX gaps healed via LOCF spine** | `241` missing weekend/holiday days interpolated (`0` nulls) |

See full audit in [`docs/DATA_PROFILING_REPORT.md`](docs/DATA_PROFILING_REPORT.md) and business memo in [`docs/EXECUTIVE_INSIGHTS.md`](docs/EXECUTIVE_INSIGHTS.md).

---

## Dashboard & dbt Lineage Screenshots

### Executive Overview (Desktop & Mobile)
![Executive Overview Desktop](docs/screenshots/dashboard_overview_desktop.png)

### Cohorts & RFM Retention
![Cohorts and RFM Retention](docs/screenshots/dashboard_cohorts_rfm_desktop.png)

### Delivery SLA & Customer Experience
![Delivery SLA and Customer Experience](docs/screenshots/dashboard_sla_desktop.png)

### dbt Lineage Graph (`raw` → `staging` → `intermediate` → `marts`)
![dbt Lineage DAG](docs/screenshots/dbt_lineage_dag.png)

### Mobile Responsive View
![Dashboard Mobile View](docs/screenshots/dashboard_mobile.png)

---

## Quick Start (1-Command Pipeline on Windows PowerShell)

```powershell
# 1. Create virtual environment & install dependencies (Python 3.13)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Run the full reproducible pipeline:
#    fetch_data -> ingest_raw -> dbt build (141 checks) -> dbt docs -> export Parquet/CSV -> SQL analysis
pwsh -File .\run_pipeline.ps1

# 3. Launch the interactive Streamlit BI Dashboard
.\.venv\Scripts\streamlit.exe run dashboard/app.py
```

### Deploy Free to Streamlit Community Cloud
1. Push this repo to GitHub (the compact `exports/parquet/` bundle is **10.35 MB**, ready for zero-config cloud hosting; raw CSVs, `.duckdb`, and `profiles.yml` remain gitignored).
2. In **Streamlit Community Cloud**, select **New app** → set **Main file path** to `dashboard/app.py`.
3. `dashboard/data_loader.py` automatically detects the absence of `data/warehouse.duckdb` and mounts `exports/parquet/*.parquet` in an in-memory DuckDB instance!

### Assemble Power BI `.pbix` (~20 min)
1. Follow [`powerbi/DATA_MODEL_GUIDE.md`](powerbi/DATA_MODEL_GUIDE.md) to load `exports/parquet/*.parquet` and wire the `1:*` single-direction Star Schema.
2. Paste [`powerbi/measures.dax`](powerbi/measures.dax) into `_Measures` (`01 Core KPIs`, `02 Time Intelligence`, `03 Retention & RFM`, `04 Operations & SLA`).
3. Lay out the 3 pages using [`powerbi/REPORT_WIREFRAME.md`](powerbi/REPORT_WIREFRAME.md).

---

## Repository Structure

```text
analytics-warehouse-bi/
├── README.md
├── run_pipeline.ps1                  # 1-command Windows PowerShell orchestrator
├── requirements.txt
├── scripts/
│   ├── fetch_data.py                 # Deterministic synthetic generator (seed=20260413)
│   ├── ingest_raw.py                 # DuckDB raw ingestion + automated profiling report
│   ├── export_marts.py               # Parquet (Snappy) & CSV exports + SHA-256 manifest
│   └── run_queries.py                # Executes sql/analysis_queries.sql -> verified_metrics.json
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml.example
│   ├── macros/generate_schema_name.sql
│   ├── models/{staging,intermediate,marts}/
│   └── tests/                        # 5 custom SQL business-rule reconciliation tests
├── sql/analysis_queries.sql          # Standalone CTE + window-function SQL showcase
├── powerbi/                          # Star Schema guide, DAX library, 3-page wireframe
├── dashboard/                        # Streamlit + Plotly live web BI app (USD/KHR toggle)
├── exports/parquet/                  # Compact 10.35 MB Parquet marts for Power BI & Cloud
└── docs/
    ├── DATA_PROFILING_REPORT.md
    ├── EXECUTIVE_INSIGHTS.md
    ├── verified_metrics.json
    └── screenshots/
```

---

## Security & Reproducibility Notes
- Zero `.env`, tokens, API keys, or credentials exist or are committed anywhere in this repository.
- Regenerating from scratch via `pwsh -File .\run_pipeline.ps1` produces identical hashes and metrics thanks to `seed=20260413`.
