"""Zone 2: Bank Holding Company Industry Pulse & Federal Reserve Tailoring Trends."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config.glossaries import BHC_PULSE_GLOSSARY_MD
from src.config.thresholds import (
    BHC_TIER_GSIB,
    BHC_TIER_LARGE_REG,
    BHC_TIER_MIDSIZE,
    BHC_TIER_ORDER,
    BHC_TIER_SMALL,
)
from src.data.db import run_query, safe_col_sql
from src.ui.charts import style_sla_chart
from src.ui.theme import ICON_BANK, PASTEL_PRIMARY_PALETTE

st.markdown(
    f'<div class="sla-section-title">{ICON_BANK}Bank Holding Company (FR Y-9C / Y-9LP) '
    "Industry &amp; Tailoring-Tier Pulse</div>",
    unsafe_allow_html=True,
)

tables = set(run_query("SELECT name FROM sqlite_master WHERE type='table'")["name"].tolist())
if "bhc_quarterly_metrics" not in tables:
    st.warning(
        "No `bhc_quarterly_metrics` table found in `call_reports.db`. "
        "Download FR Y-9C/Y-9LP files into `raw_data/bhc_data/` and run `2_build_database.py`."
    )
    st.stop()

bhc_cols = set(run_query("PRAGMA table_info(bhc_quarterly_metrics)")["name"].tolist())

bhc_quarters = run_query(
    "SELECT DISTINCT report_date FROM bhc_quarterly_metrics ORDER BY report_date DESC"
)["report_date"].tolist()

if not bhc_quarters:
    st.info("`bhc_quarterly_metrics` is empty. Rebuild `call_reports.db` with FR Y-9C data.")
    st.stop()

snap_q = st.selectbox(
    "Snapshot Quarter (KPI Strip & Tailoring-Tier Scorecard)",
    bhc_quarters,
    index=0,
    key="bhc_pulse_q",
)

tier_case_sql = (
    f"CASE WHEN m.total_assets >= 250000000 THEN '{BHC_TIER_GSIB}' "
    f"WHEN m.total_assets >= 100000000 THEN '{BHC_TIER_LARGE_REG}' "
    f"WHEN m.total_assets >= 10000000 THEN '{BHC_TIER_MIDSIZE}' "
    f"ELSE '{BHC_TIER_SMALL}' END"
)

bhc_raw = run_query(
    f"""
    WITH sub_agg AS (
        SELECT b.parent_rssd_id,
               q.report_date,
               SUM(q.total_assets) AS sub_total_assets
        FROM quarterly_metrics q
        JOIN banks b ON q.rssd_id = b.rssd_id
        WHERE b.parent_rssd_id IS NOT NULL AND b.parent_rssd_id > 0
        GROUP BY b.parent_rssd_id, q.report_date
    )
    SELECT m.report_date,
           {tier_case_sql} AS bhc_tier,
           m.total_assets / 1e9 AS assets_t,
           m.total_assets / 1e6 AS assets_b,
           CASE
               WHEN s.sub_total_assets IS NOT NULL AND m.total_assets > 0
               THEN MAX(m.total_assets - s.sub_total_assets, 0) / 1e6
               ELSE NULL
           END AS nonbank_assets_b,
           CASE
               WHEN s.sub_total_assets IS NOT NULL AND m.total_assets > 0
               THEN ((m.total_assets - s.sub_total_assets) / m.total_assets) * 100.0
               ELSE NULL
           END AS nonbank_share_pct,
           (COALESCE(m.afs_unrealized_gl, 0) + COALESCE(m.htm_unrealized_gl, 0)) / 1e6 AS unrl_gl_b,
           m.cet1_ratio * 100 AS cet1_pct,
           m.tier1_leverage_ratio * 100 AS leverage_pct,
           m.roa * 100 AS roa_pct,
           m.texas_ratio * 100 AS texas_pct,
           m.npa_to_assets * 100 AS npa_pct,
           m.cre_to_tier1_plus_acl * 100 AS cre_pct,
           m.unrealized_gl_to_cet1 * 100 AS unrl_gl_cet1_pct,
           {safe_col_sql(bhc_cols, "bhc_adj_tce_ratio", "m.bhc_adj_tce_ratio * 100")} AS adj_tce_pct,
           {safe_col_sql(bhc_cols, "double_leverage_ratio", "m.double_leverage_ratio * 100")} AS double_lev_pct,
           {safe_col_sql(bhc_cols, "parent_debt_to_equity", "m.parent_debt_to_equity * 100")} AS parent_dte_pct,
           {safe_col_sql(bhc_cols, "parent_cash_runway_yrs", "m.parent_cash_runway_yrs")} AS cash_runway_yrs,
           {safe_col_sql(bhc_cols, "sub_dividend_reliance", "m.sub_dividend_reliance * 100")} AS div_reliance_pct
    FROM bhc_quarterly_metrics m
    LEFT JOIN sub_agg s
           ON m.parent_rssd_id = s.parent_rssd_id
          AND m.report_date = s.report_date
    ORDER BY m.report_date ASC
    """
)

for c in bhc_raw.columns:
    if c not in ("report_date", "bhc_tier"):
        bhc_raw[c] = pd.to_numeric(bhc_raw[c], errors="coerce").astype("float64")

snap = bhc_raw[bhc_raw["report_date"] == snap_q]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Reporting BHCs (≥$3B)", f"{len(snap):,}")
k2.metric("Consolidated BHC Assets", f"${snap['assets_t'].sum():,.2f} T")
k3.metric("Median Consolidated CET1", f"{snap['cet1_pct'].median():.2f}%")

med_dl = snap["double_lev_pct"].median()
k4.metric("Median Double Leverage", f"{med_dl:.1f}%" if pd.notna(med_dl) else "Rebuild DB")

tot_nb_b = snap["nonbank_assets_b"].sum(min_count=1)
k5.metric(
    "System Non-Bank Assets",
    f"${tot_nb_b / 1000.0:,.2f} T" if pd.notna(tot_nb_b) else "N/A",
)

# Tailoring-Tier Scorecard Table
tier_summary = (
    snap.groupby("bhc_tier")
    .agg(
        BHCs=("assets_t", "count"),
        Assets_T=("assets_t", "sum"),
        Med_CET1=("cet1_pct", "median"),
        Med_Lev=("leverage_pct", "median"),
        Med_Adj_TCE=("adj_tce_pct", "median"),
        Med_ROA=("roa_pct", "median"),
        Med_Texas=("texas_pct", "median"),
        Med_Double_Lev=("double_lev_pct", "median"),
        Med_Runway=("cash_runway_yrs", "median"),
        Med_NonBank=("nonbank_share_pct", "median"),
    )
    .reindex([t for t in BHC_TIER_ORDER if t in snap["bhc_tier"].unique()])
    .reset_index()
)
tier_summary.columns = [
    "Federal Reserve Tailoring Tier",
    "BHCs",
    "Assets ($T)",
    "Med. CET1 (%)",
    "Med. T1 Lev (%)",
    "Med. Adj. TCE (%)",
    "Med. ROA (%)",
    "Med. Texas (%)",
    "Med. Double Lev (%)",
    "Med. Runway (Yrs)",
    "Med. Non-Bank (%)",
]
st.dataframe(
    tier_summary.style.format(
        {
            "BHCs": "{:,}",
            "Assets ($T)": "${:,.2f}",
            "Med. CET1 (%)": "{:.2f}",
            "Med. T1 Lev (%)": "{:.2f}",
            "Med. Adj. TCE (%)": "{:.2f}",
            "Med. ROA (%)": "{:.2f}",
            "Med. Texas (%)": "{:.1f}",
            "Med. Double Lev (%)": "{:.1f}",
            "Med. Runway (Yrs)": "{:.1f}",
            "Med. Non-Bank (%)": "{:.1f}",
        },
        na_rep="—",
    ),
    use_container_width=True,
    hide_index=True,
)

med_ts = bhc_raw.groupby(["report_date", "bhc_tier"], as_index=False).median(numeric_only=True)
sum_ts = (
    bhc_raw.groupby(["report_date", "bhc_tier"], as_index=False)[["nonbank_assets_b", "unrl_gl_b"]]
    .sum()
)

r1c1, r1c2 = st.columns(2)
with r1c1:
    solv_choice = st.selectbox(
        "Consolidated Solvency & Profitability (Peer Median)",
        ["CET1 (%)", "Tier 1 Leverage (%)", "Adjusted TCE (%)", "Annualized ROA (%)"],
        key="bhc_p_solv",
    )
    solv_map = {
        "CET1 (%)": "cet1_pct",
        "Tier 1 Leverage (%)": "leverage_pct",
        "Adjusted TCE (%)": "adj_tce_pct",
        "Annualized ROA (%)": "roa_pct",
    }
    col_s = solv_map[solv_choice]
    if med_ts[col_s].dropna().empty:
        st.info(f"**{solv_choice}:** Re-run `2_build_database.py` with FR Y-9LP additions to populate.")
    else:
        fig1 = px.line(
            med_ts, x="report_date", y=col_s, color="bhc_tier",
            category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True,
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"BHC Peer-Tier Median {solv_choice}",
            labels={"report_date": "Quarter", col_s: solv_choice, "bhc_tier": "Tailoring Tier"},
        )
        fig1.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig1), use_container_width=True)

with r1c2:
    par_choice = st.selectbox(
        "Parent-Only Leverage & Liquidity (FR Y-9LP Peer Median)",
        [
            "Double Leverage Ratio (%)",
            "Parent Debt / Equity (%)",
            "Parent Cash Runway (Yrs)",
            "Sub Dividend Reliance (%)",
        ],
        key="bhc_p_par",
    )
    par_map = {
        "Double Leverage Ratio (%)": "double_lev_pct",
        "Parent Debt / Equity (%)": "parent_dte_pct",
        "Parent Cash Runway (Yrs)": "cash_runway_yrs",
        "Sub Dividend Reliance (%)": "div_reliance_pct",
    }
    col_p = par_map[par_choice]
    if med_ts[col_p].dropna().empty:
        st.info(f"**{par_choice}:** Re-run `2_build_database.py` with FR Y-9LP additions to populate.")
    else:
        fig2 = px.line(
            med_ts, x="report_date", y=col_p, color="bhc_tier",
            category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True,
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"BHC Peer-Tier Median {par_choice}",
            labels={"report_date": "Quarter", col_p: par_choice, "bhc_tier": "Tailoring Tier"},
        )
        fig2.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig2), use_container_width=True)

r2c1, r2c2 = st.columns(2)
with r2c1:
    cred_choice = st.selectbox(
        "Consolidated Credit & Securities Overhang (Peer Median)",
        ["Texas Ratio (%)", "Noncurrent / Assets (%)", "CRE / (Tier 1 + ACL) (%)", "Unrl G/L / CET1 (%)"],
        key="bhc_p_cred",
    )
    cred_map = {
        "Texas Ratio (%)": "texas_pct",
        "Noncurrent / Assets (%)": "npa_pct",
        "CRE / (Tier 1 + ACL) (%)": "cre_pct",
        "Unrl G/L / CET1 (%)": "unrl_gl_cet1_pct",
    }
    col_c = cred_map[cred_choice]
    fig3 = px.line(
        med_ts, x="report_date", y=col_c, color="bhc_tier",
        category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True,
        color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
        title=f"BHC Peer-Tier Median {cred_choice}",
        labels={"report_date": "Quarter", col_c: cred_choice, "bhc_tier": "Tailoring Tier"},
    )
    fig3.update_traces(line=dict(width=3), marker=dict(size=7))
    st.plotly_chart(style_sla_chart(fig3), use_container_width=True)

with r2c2:
    pool_choice = st.selectbox(
        "System-Wide BHC Risk Pool ($ Billions, Stacked by Tier)",
        ["Implied Non-Bank Assets ($B)", "Consolidated Unrealized AFS + HTM G/L ($B)"],
        key="bhc_p_pool",
    )
    pool_col = "nonbank_assets_b" if "Non-Bank" in pool_choice else "unrl_gl_b"
    fig4 = px.bar(
        sum_ts, x="report_date", y=pool_col, color="bhc_tier",
        category_orders={"bhc_tier": BHC_TIER_ORDER},
        color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
        title=f"System-Wide {pool_choice}",
        labels={"report_date": "Quarter", pool_col: "$ Billions", "bhc_tier": "Tailoring Tier"},
    )
    fig4.update_layout(barmode="relative")
    st.plotly_chart(style_sla_chart(fig4), use_container_width=True)

with st.expander("📖 Holding Company Tailoring Tiers & FR Y-9LP Macro Glossary", expanded=False):
    st.markdown(BHC_PULSE_GLOSSARY_MD)
