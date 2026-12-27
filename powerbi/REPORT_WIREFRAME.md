# Power BI 3-Page Report Wireframe — AngkorMart Commerce

Canvas size: **16:9 (`1280 × 720` px)** · Theme: **Executive Slate Dark** (`#0B1120` canvas, `#111827` cards, `#10B981` Emerald primary, `#38BDF8` Cyan secondary, `#F59E0B` Amber warning, `#EF4444` Coral risk).

---

## Global Slicers (Top Bar — Synced Across All 3 Pages)
- `dim_date[full_date]` — Between Date Range (`2024-01-01` – `2025-12-31`)
- `fact_orders[branch_city]` — Dropdown (`Phnom Penh`, `Siem Reap`, `Sihanoukville`)
- `dim_products[category_en]` — Dropdown (8 categories)
- `fact_orders[primary_payment_method]` — Dropdown (`KHQR`, `Cash`, `Card`, `Wing`, `Voucher`)

---

## Page 1 — Executive Overview

| Zone | Visual Type | Fields / Measures | Design Notes |
| --- | --- | --- | --- |
| Row 1 (KPI Strip, 6 cards) | New Card Visual | `Delivered Revenue`, `Total Orders`, `AOV`, `Gross Margin %`, `KHQR Payment Share %`, `On-Time Delivery %` | Reference label showing `Revenue YoY %` / prior-period comparison |
| Row 2 Left (65% width) | Line & Stacked Column Chart | X: `dim_date[full_date]` · Column: `Delivered Revenue` · Line: `Rolling 30D Revenue` | Add vertical plot reference bands for **Khmer New Year**, **Pchum Ben**, **Water Festival** |
| Row 2 Right (35% width) | Clustered Bar Chart | Y: `dim_products[category_en]` · X: `Delivered Item Revenue` · Tooltip: `Gross Margin %` | Conditional color scale by `Gross Margin %` |
| Row 3 Left (50% width) | 100% Stacked Column Chart | X: `dim_date[year_month]` · Y: `Total Orders` · Legend: `primary_payment_method` | Highlights **KHQR adoption surge 2024 → 2025** |
| Row 3 Right (50% width) | Clustered Column / Matrix | Y: `fact_orders[branch_city]` · Values: `Delivered Revenue`, `On-Time Delivery %`, `Avg Review Score` | Data bars on Revenue; red icon if `On-Time Delivery % < 75%` |

---

## Page 2 — Cohorts & RFM Retention

| Zone | Visual Type | Fields / Measures | Design Notes |
| --- | --- | --- | --- |
| Row 1 (4 KPI Cards) | New Card Visual | `Delivered Customers`, `Repeat Purchase Rate %`, `Top 20% Pareto Revenue Share`, `Repeat Order Revenue` | Highlight customer identity resolution (`customer_unique_id`) note |
| Row 2 Full (60% height) | Matrix (Heatmap) | Rows: `mart_cohort_retention[cohort_month]` · Columns: `months_since_first_order` (`0..12`) · Values: `Cohort Retention %` | Background color gradient `#1E293B` (0%) → `#10B981` (45%+); hide totals |
| Row 3 Left (50% width) | Clustered Bar Chart | Y: `mart_rfm_segments[rfm_segment]` · X: `customer_share_pct` vs `revenue_share_pct` | Shows **Champions** driving outsized revenue share |
| Row 3 Right (50% width) | Stacked Area Chart | X: `dim_date[year_month]` · Y: `New Customer Revenue` & `Repeat Order Revenue` | Shows repeat compounding across 2024–2025 |

---

## Page 3 — Delivery SLA & Customer Experience

| Zone | Visual Type | Fields / Measures | Design Notes |
| --- | --- | --- | --- |
| Row 1 (4 KPI Cards) | New Card Visual | `On-Time Delivery %`, `Avg Review Score`, `1-Star Review Rate %`, `COD Cancellation Rate %` (subtitle: `vs KHQR Cancellation Rate %`) | Highlight the **~6× COD vs KHQR cancellation gap** |
| Row 2 Left (55% width) | Line & Clustered Column Chart | X: `mart_delivery_sla_impact[sla_bucket]` · Column: `one_star_rate_pct` · Line: `avg_review_score` | Dual Y-axis visually dramatizing the **1–3d vs 7+d review cliff** |
| Row 2 Right (45% width) | Clustered Column Chart | X: `fact_orders[primary_payment_method]` (filtered `Online Delivery`) · Y: `Cancellation Rate %` | Color `Cash` in `#EF4444` to draw executive eye |
| Row 3 Full | Table (Leaderboard) | `seller_name`, `branch_city`, `seller_type`, `online_delivered_orders`, `late_shipment_count`, `late_shipment_rate_pct`, `avg_days_late`, `avg_review_score`, `one_star_rate_pct` | Filter `online_delivered_orders >= 150`, sort desc by `late_shipment_count`; red conditional fill if `late_shipment_rate_pct > 40%` |
