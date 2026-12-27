# Executive Insights Memo — AngkorMart Commerce

**To:** Executive Leadership & Operations Committee  
**From:** Analytics Engineering & BI  
**Date:** December 2026  
**Scope:** FY2024–FY2025 Multi-Branch Warehouse (`59,811` deduplicated orders · `104,934` line items · `24,000` unique customers across Phnom Penh, Siem Reap & Sihanoukville)  
**Transparency Note:** *All figures below are queried directly from DuckDB `marts.*` on a transparently labeled **synthetic Cambodian retail benchmark** (`seed=20260413`). Every metric is reproducible via `.\run_pipeline.ps1` and `sql/analysis_queries.sql`.*

---

## Executive Summary

AngkorMart scaled delivered revenue **+45.43% YoY**, from **$1.55M** (`៛6.32B`) in 2024 to **$2.26M** (`៛9.18B`) in 2025, while digital **KHQR** payment adoption surged from **44.53%** to **57.97%** of orders and gross margin held steady at **35.81%–36.10%**. Yet three structural profit leaks suppress further growth: **(1) Cash-on-Delivery (COD) online cancellations**, **(2) Month 0→1 retention drop-off & high-value "At Risk" churn**, and **(3) severe late-delivery bottlenecks concentrated in 3P merchants and Sihanoukville fulfillment**.

---

## 1. Data Integrity & Fan-Out Reconciliation Baseline

Before sizing business decisions, the dbt warehouse resolved five silent BI traps documented in [`DATA_PROFILING_REPORT.md`](DATA_PROFILING_REPORT.md):
- **Split-Payment Fan-Out Avoided:** Naively joining `raw_orders × raw_order_items × raw_order_payments` overstates total GMV by **+$876,364.48 (+21.22%)** (`$5,006,509.85` vs. true `$4,130,145.37`). Pre-aggregating payments to strict 1-row-per-`order_id` yields **$0.0000** variance between `fact_order_items` and `fact_orders`, and **$0.00** variance against `payment_total_usd`.
- **Dual-Currency FX Coverage:** **241 of 731** calendar days (weekends & Cambodian public holidays) were absent from the weekday-only NBC FX feed; LOCF calendar spine interpolation prevented dropping ~31% of orders.
- **Customer Identity Resolution:** `27,276` account records resolved to `24,000` unique customers (**13.65% / 3,276** held multiple accounts), preventing split LTV and understated repeat rates.

---

## 2. Key Analytical Findings

### A. Revenue Concentration (Pareto 80/20 Check)
- **Customers:** The **Top 20%** of delivered customers (`4,641` customers, avg LTV **$457.30**) generate **$2.12M (55.62%)** of delivered revenue — **18.4×** the LTV of the bottom 20% (**$24.82**). The top 40% generate **77.18%**.
- **Branches:** **Phnom Penh** drives **$2.31M (60.47%)** with **81.75%** online on-time SLA (`4.31★`), **Siem Reap** drives **$886K (23.22%)** (`78.67%`, `4.28★`), and **Sihanoukville** drives **$623K (16.31%)** but lags sharply at **56.22%** on-time (`3.97★`).
- **Categories:** *Electronics & Accessories* leads revenue (**$750K / 20.56%**, `31.21%` GM), while *Health & Beauty* (**48.69%** GM) and *Fashion & Apparel* (**44.01%** GM) generate superior margin density. *Groceries & Beverages* drives the highest order count (`13,507`) at thinner margins (**19.15%** GM).

### B. Retention, RFM & Payment Rail Economics
- **Cohort Drop-Off:** Across 24 monthly cohorts (delivered orders), **Month 0 = 100.0%**, dropping steeply to **20.80% in Month 1**, then stabilizing gradually (`15.77%` M2, `15.31%` M3, `8.98%` M6, `3.66%` M12). Overall repeat customer rate is **55.05%** (`12,774 / 23,205`).
- **RFM Exposure:** **Champions** (`4,820` customers, **20.77%**) deliver **$1.92M (50.20%)** of revenue (`5.10` avg orders). Critically, **At Risk** (`4,302` customers, **18.54%**) represent **$711,310.40 (18.64%)** in historical revenue sitting idle for an average of **518.5 days**.
- **KHQR vs. Cash COD Gap:** Online **Cash (COD)** orders cancel at **15.04%** (`$119,337.53` total cancelled Cash GMV across 2 years) — **5.7× higher** than **KHQR** online cancellations (**2.63%**) and **6.3× higher** than **Card** (**2.40%**). Delivered KHQR orders also show a higher subsequent repeat rate (**60.47%** vs. **51.37%** for Cash, **+9.1 pts**).

### C. Operational Experience Leak (Delivery SLA Cliff)
Late deliveries trigger a non-linear collapse in both customer satisfaction and repeat behavior across the `33,748` delivered Online Delivery orders:

| SLA Bucket | Online Orders | Share | Avg Rating | 1-Star Rate | Subsequent Repeat Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| **On Time / Early** | 25,962 | 76.93% | **4.51★** | **2.39%** | **60.10%** |
| **1–3 Days Late** | 3,936 | 11.66% | 3.44★ | 13.34% | 54.22% |
| **4–6 Days Late** | 2,218 | 6.57% | 2.15★ | 47.03% | 44.82% |
| **7+ Days Late** | 1,632 | 4.84% | **1.45★** | **75.58%** | **36.76%** |

- **Key Diagnostic:** Moving from On Time to **7+ Days Late** multiplies 1-star reviews by **31.6×** (`2.39% → 75.58%`) and cuts subsequent repeat ordering by **23.3 percentage points** (`60.10% → 36.76%`).
- **Root-Cause Concentration:** Six 3P partner merchants (*Kampuchea Bulk Outlet*, *CrossProv Cargo Supply*, *TonleSap Heavy Goods*, *Angkor Wholesale Hub 3P*, *GulfTrade Electronics 3P*, *PreahSihanouk Home Depot*) all run **62%–70% late rates** and **27%–33% 1-star rates**, plus Sihanoukville's own hubs run **29.8%–30.3%** late vs. PP-SenSok's **15.2%**.
- **Holiday Fulfillment Stress:** Online late rates nearly **doubled** during **Pchum Ben** (**41.22%**, while daily revenue jumped **+29.9%**) and **Khmer New Year** (**44.80%**, daily revenue **+1.7%** despite lower raw volume during early-cohort ramp in 2024) versus **21.83%** in regular periods.

---

## 3. Prioritized Business Recommendations

| Priority | Action | Grounded Formula & Quantified Annualized Upside Range |
| --- | --- | --- |
| **P1 — High ROI, Low Effort** | **Incentivize Online COD → KHQR Migration** (e.g., \$1.00–\$1.50 instant KHQR checkout perk or free shipping threshold for prepaid orders) | Shifting **25%–40%** of remaining online Cash COD volume toward KHQR reduces cancellations from `15.04% → ~2.63%`, recovering an estimated **\$14,900–\$23,900/yr** in saved delivered GMV (50% of 2-yr `$119.3K` Cash cancelled GMV × 25%–40% shift) *plus* lower failed-delivery courier fees. |
| **P2 — Core Experience Fix** | **Enforce SLA Remediation & Pre-Holiday Capacity Buffers on Top 8 3P Bottlenecks + SHV Hubs** (auto-throttle 3P listings above 35% late rate; stage inventory 7 days prior to Pchum Ben & Khmer New Year) | Bringing the bottom 6 3P merchants down from `62%–70%` late to the branch benchmark (`~20%`) converts ~**900–1,050 late orders/yr** to On Time, lifting SHV on-time SLA toward **75%+**, cutting ~**230–280 1-star reviews/yr**, and protecting repeat orders worth **\$12,000–\$18,000/yr** in retained downstream revenue (at `+15–23 pts` repeat lift × `$68` AOV). |
| **P3 — Retention Engine** | **Launch Automated Day-21 & "At Risk" Win-Back Flows** (target Month 0 buyers before M1 cliff + `4,302` At Risk customers using KHQR-linked bundles in *Health & Beauty* / *Fashion* high-margin SKUs) | Reactivating **5%–10%** of the `4,302` At Risk segment (`$165.34` historical LTV) at 1 avg repeat basket (`$69.93` 2025 AOV) yields **\$15,000–\$30,100** in incremental gross revenue (**\$5,400–\$10,800** gross margin at `35.8%`). |

**Combined Quantified Opportunity:** **\$41,900–\$72,000+** in incremental/recovered annualized GMV across payment, SLA, and retention levers — tracked continuously in Power BI and the live Streamlit dashboard.
