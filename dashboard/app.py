"""
AngkorMart Commerce — Interactive BI Web Dashboard (Streamlit + Plotly)

Mirrors the 3-page Power BI report wireframe directly over DuckDB Star Schema
marts (with automatic Parquet fallback for Streamlit Community Cloud).

IMPORTANT: 100% synthetic Cambodian multi-branch retail benchmark (seed=20260413).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from data_loader import get_data_source_label, load_all_marts

# -----------------------------------------------------------------------------
# Page Config & Executive Slate Dark CSS
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="AngkorMart BI — Analytics Warehouse Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

EMERALD = "#10B981"
CYAN = "#38BDF8"
VIOLET = "#A78BFA"
AMBER = "#F59E0B"
CORAL = "#EF4444"
SLATE_MUTED = "#94A3B8"
GRID_COLOR = "rgba(148, 163, 184, 0.14)"
CARD_BG = "#111827"
CANVAS_BG = "#0B1120"

PLOTLY_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(17,24,39,0.55)",
    font=dict(family="Inter, Segoe UI, sans-serif", color="#E2E8F0", size=12),
    margin=dict(l=16, r=18, t=72, b=24),
    xaxis=dict(gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR),
    yaxis=dict(gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR),
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        orientation="h",
        yanchor="bottom",
        y=1.01,
        xanchor="left",
        x=0.0,
        font=dict(size=11),
    ),
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2.0rem;
        max-width: 1400px;
    }
    .am-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        padding: 0.9rem 1.2rem;
        background: linear-gradient(135deg, #111827 0%, #0F172A 100%);
        border: 1px solid rgba(16, 185, 129, 0.25);
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .am-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        margin: 0;
    }
    .am-subtitle {
        font-size: 0.85rem;
        color: #94A3B8;
        margin: 0.15rem 0 0 0;
    }
    .am-badge {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 600;
        color: #FBBF24;
        background: rgba(245, 158, 11, 0.12);
        border: 1px solid rgba(245, 158, 11, 0.35);
        border-radius: 999px;
        padding: 0.28rem 0.75rem;
        white-space: nowrap;
    }
    .kpi-card {
        background: #111827;
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 3px solid var(--accent, #10B981);
        border-radius: 10px;
        padding: 0.85rem 0.95rem;
        min-height: 112px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .kpi-label {
        font-size: 0.70rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94A3B8;
        font-weight: 600;
        margin-bottom: 0.25rem;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.15;
    }
    .kpi-delta {
        font-size: 0.76rem;
        color: #94A3B8;
        margin-top: 0.28rem;
    }
    .kpi-pos { color: #34D399; font-weight: 600; }
    .kpi-warn { color: #FBBF24; font-weight: 600; }
    .kpi-neg { color: #F87171; font-weight: 600; }
    .section-note {
        font-size: 0.82rem;
        color: #94A3B8;
        margin: -0.4rem 0 0.6rem 0;
    }
    .am-footer {
        margin-top: 1.5rem;
        padding-top: 0.75rem;
        border-top: 1px solid rgba(148, 163, 184, 0.18);
        font-size: 0.76rem;
        color: #64748B;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_money(val: float, currency: str, decimals: int = 0) -> str:
    if pd.isna(val):
        return "—"
    if currency == "KHR":
        if abs(val) >= 1e9:
            return f"៛{val / 1e9:,.2f}B"
        if abs(val) >= 1e6:
            return f"៛{val / 1e6:,.1f}M"
        return f"៛{val:,.0f}"
    if decimals == 2:
        return f"${val:,.2f}"
    if abs(val) >= 1e6:
        return f"${val / 1e6:,.2f}M"
    if abs(val) >= 1e3:
        return f"${val:,.0f}"
    return f"${val:,.2f}"


def kpi_html(label: str, value: str, delta_html: str = "", accent: str = EMERALD) -> str:
    return f"""
    <div class="kpi-card" style="--accent: {accent};">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-delta">{delta_html}</div>
    </div>
    """


def apply_layout(fig: go.Figure, title: str, height: int = 360) -> go.Figure:
    fig.update_layout(
        **PLOTLY_LAYOUT,
        title=dict(
            text=title,
            font=dict(size=13.5, color="#F8FAFC"),
            x=0.0,
            xanchor="left",
            y=0.96,
            yanchor="top",
        ),
        height=height,
    )
    return fig


def main() -> None:
    marts = load_all_marts()
    dim_date = marts["dim_date"]
    dim_customers = marts["dim_customers"]
    dim_products = marts["dim_products"]
    dim_sellers = marts["dim_sellers"]
    fact_orders = marts["fact_orders"]
    fact_items = marts["fact_order_items"]
    mart_cohort = marts["mart_cohort_retention"]
    mart_rfm = marts["mart_rfm_segments"]
    mart_sla = marts["mart_delivery_sla_impact"]

    # -------------------------------------------------------------------------
    # Sidebar Navigation & Filters
    # -------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### AngkorMart BI")
        st.caption("Star Schema · DuckDB + dbt Core")
        page = st.radio(
            "Report Page",
            [
                "Executive Overview",
                "Cohorts & RFM Retention",
                "Delivery SLA & CX",
            ],
            index=0,
        )
        st.divider()
        currency = st.radio(
            "Display Currency",
            ["USD ($)", "KHR (៛)"],
            horizontal=True,
            help="Converts every order/line item using the warehouse's daily LOCF NBC FX rate.",
        )
        curr_code = "KHR" if "KHR" in currency else "USD"

        min_d = dim_date["full_date"].min().date()
        max_d = dim_date["full_date"].max().date()
        date_range = st.date_input(
            "Order Date Range",
            value=(min_d, max_d),
            min_value=min_d,
            max_value=max_d,
        )
        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            d_start, d_end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        else:
            d_start, d_end = pd.Timestamp(min_d), pd.Timestamp(max_d)

        all_branches = sorted(fact_orders["branch_city"].dropna().unique().tolist())
        sel_branches = st.multiselect("Branch City", all_branches, default=all_branches)

        all_cats = sorted(dim_products["category_en"].dropna().unique().tolist())
        sel_cats = st.multiselect("Product Category", all_cats, default=all_cats)

        all_pms = ["KHQR", "Cash", "Card", "Wing", "Voucher"]
        sel_pms = st.multiselect("Payment Method", all_pms, default=all_pms)

        st.divider()
        st.caption(f"Source: `{get_data_source_label()}`")

    # Apply filters consistently across facts
    if not sel_branches:
        sel_branches = all_branches
    if not sel_cats:
        sel_cats = all_cats
    if not sel_pms:
        sel_pms = all_pms

    # Category filter links back to fact_orders via qualifying order_ids
    cat_prod_ids = dim_products.loc[dim_products["category_en"].isin(sel_cats), "product_id"]
    items_f = fact_items[
        (fact_items["order_date"] >= d_start)
        & (fact_items["order_date"] <= d_end)
        & (fact_items["branch_city"].isin(sel_branches))
        & (fact_items["product_id"].isin(cat_prod_ids))
    ].copy()

    orders_f = fact_orders[
        (fact_orders["order_date"] >= d_start)
        & (fact_orders["order_date"] <= d_end)
        & (fact_orders["branch_city"].isin(sel_branches))
        & (fact_orders["primary_payment_method"].isin(sel_pms))
    ].copy()

    if len(sel_cats) < len(all_cats):
        valid_oids = items_f["order_id"].unique()
        orders_f = orders_f[orders_f["order_id"].isin(valid_oids)].copy()
    if len(sel_pms) < len(all_pms):
        items_f = items_f[items_f["order_id"].isin(orders_f["order_id"].unique())].copy()

    # Dynamic USD -> KHR display conversion using each row's exact daily LOCF FX rate
    if curr_code == "KHR":
        orders_f["disp_total"] = orders_f["order_total_usd"] * orders_f["fx_rate_khr_per_usd"]
        orders_f["disp_gmv"] = orders_f["gross_merchandise_value_usd"] * orders_f["fx_rate_khr_per_usd"]
        orders_f["disp_margin"] = orders_f["order_margin_usd"] * orders_f["fx_rate_khr_per_usd"]
        items_f["disp_rev"] = items_f["item_revenue_usd"] * items_f["fx_rate_khr_per_usd"]
        items_f["disp_margin"] = items_f["item_gross_margin_usd"] * items_f["fx_rate_khr_per_usd"]
    else:
        orders_f["disp_total"] = orders_f["order_total_usd"]
        orders_f["disp_gmv"] = orders_f["gross_merchandise_value_usd"]
        orders_f["disp_margin"] = orders_f["order_margin_usd"]
        items_f["disp_rev"] = items_f["item_revenue_usd"]
        items_f["disp_margin"] = items_f["item_gross_margin_usd"]

    # Header banner
    st.markdown(
        f"""
        <div class="am-header">
            <div>
                <p class="am-title">AngkorMart Commerce — {page}</p>
                <p class="am-subtitle">
                    {d_start.strftime('%b %d, %Y')} – {d_end.strftime('%b %d, %Y')} ·
                    {len(orders_f):,} filtered orders · Currency: {curr_code}
                    {" (daily LOCF NBC FX)" if curr_code == "KHR" else " (normalized)"}
                </p>
            </div>
            <span class="am-badge">⚠ Synthetic Cambodian Retail Benchmark (seed=20260413)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if orders_f.empty:
        st.warning("No orders match the current filter selection. Please widen your filters.")
        return

    delivered_o = orders_f[orders_f["is_delivered"]]
    delivered_i = items_f[items_f["is_delivered"]]
    online_deliv = delivered_o[delivered_o["channel"] == "Online Delivery"]

    # =========================================================================
    # PAGE 1 — EXECUTIVE OVERVIEW
    # =========================================================================
    if page == "Executive Overview":
        deliv_rev = float(delivered_o["disp_total"].sum())
        total_orders = len(orders_f)
        deliv_orders = len(delivered_o)
        aov = deliv_rev / deliv_orders if deliv_orders else 0.0
        item_rev = float(delivered_i["disp_rev"].sum())
        gm_val = float(delivered_i["disp_margin"].sum())
        gm_pct = 100.0 * gm_val / item_rev if item_rev else 0.0
        khqr_share = 100.0 * (orders_f["primary_payment_method"] == "KHQR").mean()
        ontime_pct = (
            100.0 * online_deliv["is_on_time_delivery"].mean()
            if len(online_deliv)
            else 0.0
        )
        cancel_pct = 100.0 * orders_f["is_cancelled"].mean()

        # YoY helper if both 2024 & 2025 exist in filtered orders
        yr_rev = delivered_o.groupby(delivered_o["order_date"].dt.year)["disp_total"].sum()
        if 2024 in yr_rev.index and 2025 in yr_rev.index and yr_rev[2024] > 0:
            yoy_pct = 100.0 * (yr_rev[2025] - yr_rev[2024]) / yr_rev[2024]
            rev_delta = f'<span class="kpi-pos">+{yoy_pct:.1f}% YoY</span> (vs 2024)'
        else:
            rev_delta = f"{deliv_orders:,} delivered orders"

        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.markdown(kpi_html("Delivered Revenue", fmt_money(deliv_rev, curr_code), rev_delta, EMERALD), unsafe_allow_html=True)
        k2.markdown(kpi_html("Total Orders", f"{total_orders:,}", f"Cancel rate: <span class='{'kpi-warn' if cancel_pct > 6 else 'kpi-pos'}'>{cancel_pct:.1f}%</span>", CYAN), unsafe_allow_html=True)
        k3.markdown(kpi_html("Avg Order Value", fmt_money(aov, curr_code, decimals=2 if curr_code == "USD" else 0), f"{delivered_o['total_units'].mean():.2f} units / order", VIOLET), unsafe_allow_html=True)
        k4.markdown(kpi_html("Gross Margin %", f"{gm_pct:.1f}%", fmt_money(gm_val, curr_code) + " margin", EMERALD), unsafe_allow_html=True)
        k5.markdown(kpi_html("KHQR Order Share", f"{khqr_share:.1f}%", "Digital QR rail mix", CYAN), unsafe_allow_html=True)
        k6.markdown(
            kpi_html(
                "Online On-Time SLA",
                f"{ontime_pct:.1f}%",
                f"Avg rating: <span class='kpi-pos'>{delivered_o['review_score'].mean():.2f}★</span>",
                AMBER if ontime_pct < 80 else EMERALD,
            ),
            unsafe_allow_html=True,
        )

        st.write("")
        c_left, c_right = st.columns([1.85, 1.0])

        with c_left:
            daily = (
                delivered_o.groupby("order_date", as_index=False)["disp_total"]
                .sum()
                .sort_values("order_date")
            )
            full_idx = pd.date_range(d_start, d_end, freq="D")
            daily = daily.set_index("order_date").reindex(full_idx, fill_value=0.0).rename_axis("order_date").reset_index()
            daily["rolling_30d"] = daily["disp_total"].rolling(30, min_periods=1).mean()
            # Aggregate daily bars to weekly average for crisp visual density across 2 years
            weekly = (
                daily.set_index("order_date")["disp_total"]
                .resample("W")
                .mean()
                .reset_index()
            )

            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Bar(
                    x=weekly["order_date"],
                    y=weekly["disp_total"],
                    name="Weekly Avg Daily Rev",
                    marker_color="rgba(56, 189, 248, 0.30)",
                    hovertemplate="Week of %{x|%b %d, %Y}<br>Avg Daily: " + ("៛%{y:,.0f}" if curr_code == "KHR" else "$%{y:,.0f}") + "<extra></extra>",
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=daily["order_date"],
                    y=daily["rolling_30d"],
                    name="Rolling 30D Avg",
                    line=dict(color=EMERALD, width=2.6),
                    hovertemplate="%{x|%b %d, %Y}<br>30D Avg: " + ("៛%{y:,.0f}" if curr_code == "KHR" else "$%{y:,.0f}") + "<extra></extra>",
                )
            )

            # Shade Cambodian holiday seasonality windows with clean staggered short tags
            holiday_bands = [
                ("2024-04-06", "2024-04-16", "KNY '24", AMBER, 0),
                ("2024-09-24", "2024-10-03", "Pchum '24", VIOLET, 0),
                ("2024-11-10", "2024-11-16", "Water '24", CYAN, -15),
                ("2025-04-06", "2025-04-16", "KNY '25", AMBER, 0),
                ("2025-09-14", "2025-09-23", "Pchum '25", VIOLET, 0),
                ("2025-10-31", "2025-11-06", "Water '25", CYAN, -15),
            ]
            for h_start, h_end, label, color, y_shift in holiday_bands:
                hs, he = pd.Timestamp(h_start), pd.Timestamp(h_end)
                if he >= d_start and hs <= d_end:
                    fig_trend.add_vrect(
                        x0=max(hs, d_start),
                        x1=min(he, d_end),
                        fillcolor=color,
                        opacity=0.16,
                        layer="below",
                        line_width=0,
                        annotation_text=label,
                        annotation_position="top left",
                        annotation_yshift=y_shift,
                        annotation_font=dict(size=9.5, color=color),
                    )
            apply_layout(fig_trend, f"Delivered Revenue & 30D Trend ({curr_code}) · Holiday Peaks", height=380)
            fig_trend.update_yaxes(title_text=curr_code)
            st.plotly_chart(fig_trend, width="stretch")

        with c_right:
            cat_agg = (
                delivered_i.merge(dim_products[["product_id", "category_en"]], on="product_id", how="left")
                .groupby("category_en", as_index=False)
                .agg(rev=("disp_rev", "sum"), margin=("disp_margin", "sum"))
            )
            cat_agg["margin_pct"] = 100.0 * cat_agg["margin"] / cat_agg["rev"].replace(0, np.nan)
            cat_agg = cat_agg.sort_values("rev", ascending=True)

            fig_cat = go.Figure(
                go.Bar(
                    x=cat_agg["rev"],
                    y=cat_agg["category_en"],
                    orientation="h",
                    marker=dict(
                        color=cat_agg["margin_pct"],
                        colorscale=[[0, "#1E40AF"], [0.5, CYAN], [1, EMERALD]],
                        colorbar=dict(title="GM%", thickness=10, len=0.72),
                    ),
                    text=[f"{m:.1f}% GM" for m in cat_agg["margin_pct"]],
                    textposition="auto",
                    insidetextfont=dict(size=10, color="#0B1120"),
                    outsidetextfont=dict(size=10, color="#E2E8F0"),
                    hovertemplate="%{y}<br>Revenue: " + ("៛%{x:,.0f}" if curr_code == "KHR" else "$%{x:,.0f}") + "<br>Gross Margin: %{text}<extra></extra>",
                )
            )
            apply_layout(fig_cat, "Category Revenue & Gross Margin %", height=380)
            fig_cat.update_xaxes(title_text=curr_code, range=[0, cat_agg["rev"].max() * 1.18])
            st.plotly_chart(fig_cat, width="stretch")

        b_left, b_right = st.columns([1.25, 1.0])
        with b_left:
            pm_month = (
                orders_f.assign(year_month=orders_f["order_date"].dt.strftime("%Y-%m"))
                .groupby(["year_month", "primary_payment_method"], as_index=False)["order_id"]
                .count()
            )
            pm_tot = pm_month.groupby("year_month")["order_id"].transform("sum")
            pm_month["share_pct"] = 100.0 * pm_month["order_id"] / pm_tot

            fig_pm = px.bar(
                pm_month,
                x="year_month",
                y="share_pct",
                color="primary_payment_method",
                color_discrete_map={
                    "KHQR": EMERALD,
                    "Cash": CORAL,
                    "Card": CYAN,
                    "Wing": VIOLET,
                    "Voucher": AMBER,
                },
                category_orders={"primary_payment_method": ["KHQR", "Cash", "Card", "Wing", "Voucher"]},
                labels={"share_pct": "Order Share %", "year_month": "", "primary_payment_method": ""},
            )
            apply_layout(fig_pm, "Payment Rail Shift Over Time (KHQR Adoption vs Cash COD)", height=340)
            fig_pm.update_layout(barmode="stack")
            fig_pm.update_xaxes(tickangle=-35)
            st.plotly_chart(fig_pm, width="stretch")

        with b_right:
            br_agg = (
                delivered_o.groupby("branch_city", as_index=False)
                .agg(
                    revenue=("disp_total", "sum"),
                    orders=("order_id", "count"),
                    avg_rating=("review_score", "mean"),
                )
            )
            br_onl = (
                online_deliv.groupby("branch_city", as_index=False)["is_on_time_delivery"]
                .mean()
                .rename(columns={"is_on_time_delivery": "ontime_rate"})
            )
            br_agg = br_agg.merge(br_onl, on="branch_city", how="left")
            br_agg["ontime_pct"] = 100.0 * br_agg["ontime_rate"].fillna(0)
            br_agg = br_agg.sort_values("revenue", ascending=False)

            fig_br = make_subplots(specs=[[{"secondary_y": True}]])
            fig_br.add_trace(
                go.Bar(
                    x=br_agg["branch_city"],
                    y=br_agg["revenue"],
                    name=f"Revenue ({curr_code})",
                    marker_color=[EMERALD, CYAN, AMBER][: len(br_agg)],
                ),
                secondary_y=False,
            )
            fig_br.add_trace(
                go.Scatter(
                    x=br_agg["branch_city"],
                    y=br_agg["ontime_pct"],
                    name="Online On-Time %",
                    mode="lines+markers+text",
                    text=[f"{v:.1f}%" for v in br_agg["ontime_pct"]],
                    textposition="top center",
                    marker=dict(size=10, color="#F8FAFC", line=dict(width=2, color=CORAL)),
                    line=dict(color=CORAL, width=2),
                ),
                secondary_y=True,
            )
            apply_layout(fig_br, "Branch Revenue vs. Online On-Time SLA %", height=340)
            fig_br.update_yaxes(title_text=curr_code, secondary_y=False, gridcolor=GRID_COLOR)
            fig_br.update_yaxes(title_text="On-Time %", range=[0, 105], secondary_y=True, showgrid=False)
            st.plotly_chart(fig_br, width="stretch")

    # =========================================================================
    # PAGE 2 — COHORTS & RFM RETENTION
    # =========================================================================
    elif page == "Cohorts & RFM Retention":
        active_cust = dim_customers[dim_customers["delivered_orders"] > 0].copy()
        repeat_cust_rate = 100.0 * active_cust["is_repeat_customer"].mean()
        multi_acct_pct = 100.0 * (dim_customers["account_count"] > 1).mean()
        repeat_rev = float(delivered_o.loc[delivered_o["is_repeat_order"], "disp_total"].sum())
        repeat_rev_share = 100.0 * repeat_rev / float(delivered_o["disp_total"].sum()) if len(delivered_o) else 0.0

        # Exact Pareto top 20% share
        sorted_ltv = active_cust["lifetime_spend_usd"].sort_values(ascending=False).to_numpy()
        top20_n = int(np.ceil(len(sorted_ltv) * 0.20))
        pareto_top20 = 100.0 * sorted_ltv[:top20_n].sum() / sorted_ltv.sum() if sorted_ltv.sum() else 0.0

        m1_row = mart_cohort[mart_cohort["months_since_first_order"] == 1]
        m1_ret = 100.0 * m1_row["active_customers"].sum() / m1_row["cohort_size_customers"].sum() if len(m1_row) else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(kpi_html("Delivered Customers", f"{len(active_cust):,}", f"{multi_acct_pct:.1f}% multi-account resolved", CYAN), unsafe_allow_html=True)
        k2.markdown(kpi_html("Repeat Customer Rate", f"{repeat_cust_rate:.1f}%", f"M1 avg retention: <span class='kpi-pos'>{m1_ret:.1f}%</span>", EMERALD), unsafe_allow_html=True)
        k3.markdown(kpi_html("Top 20% Pareto Share", f"{pareto_top20:.1f}%", "Share of delivered lifetime spend", VIOLET), unsafe_allow_html=True)
        k4.markdown(kpi_html("Repeat Order Revenue", fmt_money(repeat_rev, curr_code), f"{repeat_rev_share:.1f}% of filtered delivered rev", AMBER), unsafe_allow_html=True)

        st.markdown(
            "<p class='section-note'>Note: Cohort Heatmap &amp; RFM Segments reflect full-warehouse delivered customer snapshots (<code>mart_cohort_retention</code>, <code>mart_rfm_segments</code>).</p>",
            unsafe_allow_html=True,
        )

        # Full-width Cohort Retention Heatmap
        piv = mart_cohort.pivot(
            index="cohort_month",
            columns="months_since_first_order",
            values="retention_pct",
        ).sort_index(ascending=False)
        # Keep most recent 15 cohorts for legible display on desktop & laptop
        if len(piv) > 15:
            piv = piv.iloc[:15]
        text_vals = [[f"{v:.0f}%" if pd.notna(v) else "" for v in row] for row in piv.to_numpy()]

        fig_coh = go.Figure(
            go.Heatmap(
                z=piv.to_numpy(),
                x=[f"M{c}" for c in piv.columns],
                y=piv.index.tolist(),
                text=text_vals,
                texttemplate="%{text}",
                textfont=dict(size=10),
                colorscale=[
                    [0.0, "#1E293B"],
                    [0.12, "#0F766E"],
                    [0.35, "#10B981"],
                    [1.0, "#34D399"],
                ],
                zmin=0,
                zmax=50,
                colorbar=dict(title="Ret %", thickness=12),
                hovertemplate="Cohort: %{y}<br>Month: %{x}<br>Retention: %{z:.1f}%<extra></extra>",
            )
        )
        apply_layout(fig_coh, "Monthly Cohort Retention Heatmap (Months 0–12, Recent 15 Cohorts)", height=430)
        fig_coh.update_layout(margin=dict(l=16, r=18, t=78, b=20))
        fig_coh.update_xaxes(side="top")
        st.plotly_chart(fig_coh, width="stretch")

        r_left, r_right = st.columns([1.15, 1.0])
        with r_left:
            rfm_plot = mart_rfm.sort_values("segment_sort_order", ascending=False)
            fig_rfm = go.Figure()
            fig_rfm.add_trace(
                go.Bar(
                    y=rfm_plot["rfm_segment"],
                    x=rfm_plot["customer_share_pct"],
                    name="Customer Share %",
                    orientation="h",
                    marker_color=CYAN,
                    text=[f"{v:.1f}%" for v in rfm_plot["customer_share_pct"]],
                    textposition="outside",
                )
            )
            fig_rfm.add_trace(
                go.Bar(
                    y=rfm_plot["rfm_segment"],
                    x=rfm_plot["revenue_share_pct"],
                    name="Revenue Share %",
                    orientation="h",
                    marker_color=EMERALD,
                    text=[f"{v:.1f}%" for v in rfm_plot["revenue_share_pct"]],
                    textposition="outside",
                )
            )
            apply_layout(fig_rfm, "RFM Segments: Customer Share % vs. Revenue Share %", height=355)
            fig_rfm.update_layout(barmode="group")
            fig_rfm.update_xaxes(title_text="% of Total", range=[0, max(50, rfm_plot["revenue_share_pct"].max() * 1.2)])
            st.plotly_chart(fig_rfm, width="stretch")

        with r_right:
            nr = (
                delivered_o.assign(
                    year_month=delivered_o["order_date"].dt.strftime("%Y-%m"),
                    cust_type=np.where(delivered_o["is_repeat_order"], "Repeat Orders", "First Orders"),
                )
                .groupby(["year_month", "cust_type"], as_index=False)["disp_total"]
                .sum()
            )
            fig_nr = px.area(
                nr,
                x="year_month",
                y="disp_total",
                color="cust_type",
                color_discrete_map={"Repeat Orders": EMERALD, "First Orders": CYAN},
                labels={"disp_total": curr_code, "year_month": "", "cust_type": ""},
            )
            apply_layout(fig_nr, f"New vs. Repeat Customer Revenue ({curr_code})", height=355)
            fig_nr.update_xaxes(tickangle=-35)
            st.plotly_chart(fig_nr, width="stretch")

        # Pareto cumulative curve
        cum_rev = np.cumsum(sorted_ltv) / sorted_ltv.sum() * 100.0
        pct_cust = np.arange(1, len(sorted_ltv) + 1) / len(sorted_ltv) * 100.0
        sample_idx = np.linspace(0, len(sorted_ltv) - 1, 200, dtype=int)
        fig_par = go.Figure()
        fig_par.add_trace(
            go.Scatter(
                x=pct_cust[sample_idx],
                y=cum_rev[sample_idx],
                name="Cumulative Revenue %",
                line=dict(color=VIOLET, width=3),
                fill="tozeroy",
                fillcolor="rgba(167, 139, 250, 0.14)",
            )
        )
        fig_par.add_trace(
            go.Scatter(
                x=[0, 100],
                y=[0, 100],
                name="Equal Distribution Baseline",
                line=dict(color=SLATE_MUTED, dash="dash", width=1.4),
            )
        )
        fig_par.add_vline(x=20, line_dash="dot", line_color=AMBER, annotation_text=f"Top 20% → {pareto_top20:.1f}% rev", annotation_font_color=AMBER)
        apply_layout(fig_par, "Customer Pareto Concentration Curve (Lifetime Delivered Spend)", height=310)
        fig_par.update_xaxes(title_text="% of Delivered Customers (Ranked Highest → Lowest Spend)")
        fig_par.update_yaxes(title_text="Cumulative Revenue %", range=[0, 105])
        st.plotly_chart(fig_par, width="stretch")

    # =========================================================================
    # PAGE 3 — DELIVERY SLA & CUSTOMER EXPERIENCE
    # =========================================================================
    else:
        ontime_pct = 100.0 * online_deliv["is_on_time_delivery"].mean() if len(online_deliv) else 0.0
        avg_rev_score = float(online_deliv["review_score"].mean()) if len(online_deliv) else 0.0
        one_star_pct = (
            100.0 * (online_deliv.loc[online_deliv["review_score"].notna(), "review_score"] == 1).mean()
            if online_deliv["review_score"].notna().any()
            else 0.0
        )
        onl_all = orders_f[orders_f["channel"] == "Online Delivery"]
        cod_onl = onl_all[onl_all["primary_payment_method"] == "Cash"]
        khqr_onl = onl_all[onl_all["primary_payment_method"] == "KHQR"]
        cod_cancel = 100.0 * cod_onl["is_cancelled"].mean() if len(cod_onl) else 0.0
        khqr_cancel = 100.0 * khqr_onl["is_cancelled"].mean() if len(khqr_onl) else 0.0
        cancel_ratio = cod_cancel / khqr_cancel if khqr_cancel > 0 else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(kpi_html("Online On-Time SLA", f"{ontime_pct:.1f}%", f"{len(online_deliv):,} delivered online orders", EMERALD if ontime_pct >= 80 else AMBER), unsafe_allow_html=True)
        k2.markdown(kpi_html("Online Avg Review", f"{avg_rev_score:.2f} ★", "Out of 5.00 scale", CYAN), unsafe_allow_html=True)
        k3.markdown(kpi_html("1-Star Review Rate", f"{one_star_pct:.1f}%", "Online delivered reviews", CORAL), unsafe_allow_html=True)
        k4.markdown(
            kpi_html(
                "COD Online Cancel Rate",
                f"{cod_cancel:.1f}%",
                f"vs KHQR {khqr_cancel:.1f}% (<span class='kpi-neg'>{cancel_ratio:.1f}× higher</span>)",
                CORAL,
            ),
            unsafe_allow_html=True,
        )

        st.write("")
        s_left, s_right = st.columns([1.3, 1.0])

        with s_left:
            # Compute live SLA impact over filtered online delivered orders
            sla_order = ["On Time / Early", "1-3 Days Late", "4-6 Days Late", "7+ Days Late"]
            sla_live = (
                online_deliv[online_deliv["sla_bucket"].isin(sla_order)]
                .groupby("sla_bucket", as_index=False)
                .agg(
                    orders=("order_id", "count"),
                    avg_rating=("review_score", "mean"),
                    one_star_cnt=("review_score", lambda s: (s == 1).sum()),
                    reviewed_cnt=("review_score", lambda s: s.notna().sum()),
                    repeat_rate=("has_subsequent_order", "mean"),
                )
            )
            sla_live["one_star_pct"] = 100.0 * sla_live["one_star_cnt"] / sla_live["reviewed_cnt"].replace(0, np.nan)
            sla_live["repeat_pct"] = 100.0 * sla_live["repeat_rate"]
            sla_live["sort_ord"] = sla_live["sla_bucket"].map({b: i for i, b in enumerate(sla_order)})
            sla_live = sla_live.sort_values("sort_ord")

            fig_sla = make_subplots(specs=[[{"secondary_y": True}]])
            fig_sla.add_trace(
                go.Bar(
                    x=sla_live["sla_bucket"],
                    y=sla_live["one_star_pct"],
                    name="1-Star Review Rate %",
                    marker_color=[EMERALD, AMBER, "#F97316", CORAL][: len(sla_live)],
                    text=[f"{v:.1f}%" for v in sla_live["one_star_pct"]],
                    textposition="outside",
                ),
                secondary_y=False,
            )
            fig_sla.add_trace(
                go.Scatter(
                    x=sla_live["sla_bucket"],
                    y=sla_live["avg_rating"],
                    name="Avg Review Score (★)",
                    mode="lines+markers+text",
                    text=[f"{v:.2f}★" for v in sla_live["avg_rating"]],
                    textposition="top center",
                    marker=dict(size=10, color=CYAN),
                    line=dict(color=CYAN, width=3),
                ),
                secondary_y=True,
            )
            apply_layout(fig_sla, "Delivery Delay Cliff: Lateness Bucket vs. 1-Star Rate & Review Score", height=370)
            fig_sla.update_yaxes(title_text="1-Star Review Rate %", range=[0, 100], secondary_y=False, gridcolor=GRID_COLOR)
            fig_sla.update_yaxes(title_text="Avg Review Score (★)", range=[0.5, 5.4], secondary_y=True, showgrid=False)
            st.plotly_chart(fig_sla, width="stretch")

        with s_right:
            pm_cancel = (
                onl_all.groupby("primary_payment_method", as_index=False)
                .agg(
                    orders=("order_id", "count"),
                    cancel_rate=("is_cancelled", "mean"),
                )
            )
            pm_cancel["cancel_pct"] = 100.0 * pm_cancel["cancel_rate"]
            pm_cancel = pm_cancel.sort_values("cancel_pct", ascending=False)
            fig_cc = px.bar(
                pm_cancel,
                x="primary_payment_method",
                y="cancel_pct",
                color="primary_payment_method",
                color_discrete_map={
                    "Cash": CORAL,
                    "Wing": AMBER,
                    "KHQR": EMERALD,
                    "Card": CYAN,
                    "Voucher": VIOLET,
                },
                text=[f"{v:.1f}%" for v in pm_cancel["cancel_pct"]],
                labels={"cancel_pct": "Online Cancel Rate %", "primary_payment_method": ""},
            )
            fig_cc.update_traces(textposition="outside")
            fig_cc.update_layout(showlegend=False)
            apply_layout(fig_cc, "Online Cancellation Rate by Payment Rail (COD Risk)", height=370)
            fig_cc.update_yaxes(range=[0, max(20, pm_cancel["cancel_pct"].max() * 1.22)])
            st.plotly_chart(fig_cc, width="stretch")

        f_left, f_right = st.columns([1.0, 1.0])
        with f_left:
            # Freight-to-price ratio bucket impact on reviews
            ftp = online_deliv[online_deliv["review_score"].notna()].copy()
            ftp["ftp_pct"] = 100.0 * ftp["freight_usd"] / ftp["gross_merchandise_value_usd"].replace(0, np.nan)
            ftp["ftp_bucket"] = pd.cut(
                ftp["ftp_pct"],
                bins=[-0.1, 5, 10, 15, 25, 999],
                labels=["0-5%", "5-10%", "10-15%", "15-25%", "25%+"],
            )
            ftp_agg = (
                ftp.groupby("ftp_bucket", observed=False, as_index=False)
                .agg(orders=("order_id", "count"), avg_rating=("review_score", "mean"))
            )
            fig_ftp = px.bar(
                ftp_agg,
                x="ftp_bucket",
                y="avg_rating",
                text=[f"{v:.2f}★" if pd.notna(v) else "" for v in ftp_agg["avg_rating"]],
                color_discrete_sequence=[VIOLET],
                labels={"ftp_bucket": "Freight / Merchandise Value %", "avg_rating": "Avg Review Score (★)"},
            )
            fig_ftp.update_traces(textposition="outside")
            apply_layout(fig_ftp, "Freight-to-Price Ratio vs. Customer Review Score", height=320)
            fig_ftp.update_yaxes(range=[3.0, 5.1])
            st.plotly_chart(fig_ftp, width="stretch")

        with f_right:
            # Subsequent repeat rate drop-off across SLA buckets (full mart reference)
            fig_rep = go.Figure(
                go.Bar(
                    x=mart_sla["sla_bucket"],
                    y=mart_sla["subsequent_repeat_rate_pct"],
                    marker_color=[EMERALD, AMBER, "#F97316", CORAL],
                    text=[f"{v:.1f}%" for v in mart_sla["subsequent_repeat_rate_pct"]],
                    textposition="outside",
                )
            )
            apply_layout(fig_rep, "Subsequent Repeat Purchase Rate by SLA Bucket (Full Mart)", height=320)
            fig_rep.update_yaxes(title_text="% Customers Reordering", range=[0, max(60, mart_sla["subsequent_repeat_rate_pct"].max() * 1.22)])
            st.plotly_chart(fig_rep, width="stretch")

        st.markdown("#### Seller SLA Bottleneck Leaderboard (Filtered Branch City, Min 100 Online Delivered Orders)")
        s_board = dim_sellers[
            (dim_sellers["branch_city"].isin(sel_branches))
            & (dim_sellers["online_delivered_orders"] >= 100)
        ].sort_values("late_shipment_count", ascending=False).head(15)
        st.dataframe(
            s_board[
                [
                    "seller_name",
                    "branch_id",
                    "branch_city",
                    "seller_type",
                    "online_delivered_orders",
                    "late_shipment_count",
                    "late_shipment_rate_pct",
                    "avg_days_late",
                    "avg_review_score",
                    "one_star_rate_pct",
                    "total_revenue_usd",
                ]
            ].rename(
                columns={
                    "seller_name": "Seller / Hub",
                    "branch_id": "Branch",
                    "branch_city": "City",
                    "seller_type": "Type",
                    "online_delivered_orders": "Online Orders",
                    "late_shipment_count": "Late Orders",
                    "late_shipment_rate_pct": "Late %",
                    "avg_days_late": "Avg Days Late",
                    "avg_review_score": "Avg Rating",
                    "one_star_rate_pct": "1★ %",
                    "total_revenue_usd": "Revenue (USD)",
                }
            ),
            width="stretch",
            hide_index=True,
            column_config={
                "Late %": st.column_config.ProgressColumn(
                    "Late %", format="%.1f%%", min_value=0, max_value=100
                ),
                "Revenue (USD)": st.column_config.NumberColumn(format="$%,.0f"),
                "Avg Rating": st.column_config.NumberColumn(format="%.2f ★"),
                "1★ %": st.column_config.NumberColumn(format="%.1f%%"),
            },
        )

    st.markdown(
        """
        <div class="am-footer">
            <span>AngkorMart Commerce Analytics Warehouse · DuckDB + dbt Core + Plotly</span>
            <span>Transparent Synthetic Benchmark (seed=20260413) — Not Real Company Data</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
