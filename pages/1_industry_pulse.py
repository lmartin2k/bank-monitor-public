"""Markets & Rails: Unified Macro & Peer-Tier Pulse (FDIC Banks + FR Y-9C Holding Companies).

Combines the FDIC Call Report Industry Pulse (`1_industry_pulse`) and Federal Reserve
FR Y-9C / FR Y-9LP BHC Tailoring-Tier Pulse (`7_bhc_pulse`) behind a clean top
`st.segmented_control` switcher so users navigate 1 unified macro screen instead of 2.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config.glossaries import BHC_PULSE_GLOSSARY_MD, INDUSTRY_TRENDS_GLOSSARY_MD
from src.config.thresholds import (
    BHC_TIER_GSIB,
    BHC_TIER_LARGE_REG,
    BHC_TIER_MIDSIZE,
    BHC_TIER_ORDER,
    BHC_TIER_SMALL,
    TIER_LARGE,
    TIER_MID_COMMUNITY,
    TIER_ORDER,
    TIER_REGIONAL,
    TIER_SMALL_COMMUNITY,
)
from src.data.db import (
    get_available_quarters,
    get_metrics_columns,
    run_query,
    safe_col_sql,
)
from src.ui.charts import style_sla_chart
from src.ui.theme import ICON_BANK, PASTEL_PRIMARY_PALETTE

st.markdown(
    f'<div class="sla-section-title">{ICON_BANK}Macro &amp; Peer-Tier Pulse — '
    "U.S. Banking Industry &amp; Holding Companies</div>",
    unsafe_allow_html=True,
)

universe_opts = [
    "🏦 FDIC-Insured Banks (Call Reports)",
    "🏢 Bank Holding Companies (FR Y-9C / Y-9LP)",
]
sel_universe = st.segmented_control(
    "Regulatory Universe",
    options=universe_opts,
    default=universe_opts[0],
    key="macro_pulse_universe",
    label_visibility="collapsed",
)
if not sel_universe:
    sel_universe = universe_opts[0]


def _render_bank_industry_pulse() -> None:
    st.caption(
        "Cross-sectional regulatory benchmarks across U.S. insured depository institutions, "
        "incorporating the July 1, 2026 Community Bank Leverage Ratio (CBLR 8%) final rule."
    )
    quarters = get_available_quarters()
    avail_cols = get_metrics_columns()

    ind_q = st.selectbox(
        "Snapshot Quarter (KPI Strip & Peer-Tier Scorecard)",
        quarters,
        index=0,
        key="t1a_q",
    )

    # Compute canonical 4-tier labels directly from total_assets ($K) so Peer-Tier Scorecard
    # and Plotly category_orders always match TIER_ORDER regardless of DB asset_tier string format.
    tier_sql = (
        f"CASE WHEN total_assets >= 100000000 THEN '{TIER_LARGE}' "
        f"WHEN total_assets >= 10000000 THEN '{TIER_REGIONAL}' "
        f"WHEN total_assets >= 1000000 THEN '{TIER_MID_COMMUNITY}' "
        f"ELSE '{TIER_SMALL_COMMUNITY}' END"
    )
    cblr_sql = safe_col_sql(
        avail_cols,
        "is_cblr_bank",
        "COALESCE(is_cblr_bank, 0)",
        "CASE WHEN total_assets < 10000000 AND tier1_leverage_ratio IS NOT NULL AND cet1_ratio IS NULL THEN 1 ELSE 0 END",
    )
    rotce_sql = safe_col_sql(avail_cols, "rotce", "rotce * 100", "NULL")
    ppnr_sql = safe_col_sql(avail_cols, "ppnr_to_assets", "ppnr_to_assets * 100", "NULL")
    cod_sql = safe_col_sql(avail_cols, "cost_of_deposits", "cost_of_deposits * 100", "NULL")
    nib_sql = safe_col_sql(avail_cols, "nib_to_deposits", "nib_to_deposits * 100", "NULL")
    nco_sql = safe_col_sql(avail_cols, "nco_rate", "nco_rate * 100", "NULL")
    ndfi_u_sql = safe_col_sql(
        avail_cols, "ndfi_unused_commitments", "COALESCE(ndfi_unused_commitments, 0)", "0"
    )

    ind_raw = run_query(
        f"""
        SELECT report_date,
               {tier_sql} AS asset_tier,
               {cblr_sql} AS is_cblr_bank,
               total_assets / 1e9 AS assets_t,
               total_deposits / 1e9 AS deposits_t,
               total_unrealized_gl / 1e6 AS unrl_gl_b,
               (COALESCE(ndfi_loans, 0) + {ndfi_u_sql}) / 1e6 AS ndfi_exp_b,
               COALESCE(brokered_deposits, 0) / 1e6 AS brokered_b,
               tier1_leverage_ratio * 100 AS leverage_pct,
               roa * 100 AS roa_pct,
               {rotce_sql} AS rotce_pct,
               {ppnr_sql} AS ppnr_pct,
               nim * 100 AS nim_pct,
               {cod_sql} AS cod_pct,
               npa_to_assets * 100 AS npa_pct,
               {nco_sql} AS nco_pct,
               cre_to_tier1_plus_acl * 100 AS cre_pct,
               loans_to_deposits * 100 AS ltd_pct,
               uninsured_ratio * 100 AS uninsured_pct,
               {nib_sql} AS nib_pct
        FROM quarterly_metrics
        """
    )

    if ind_raw.empty:
        st.info("No industry data available. Rebuild the monitor database via `2_build_database.py` first.")
        return

    snap = ind_raw[ind_raw["report_date"] == ind_q]
    cblr_share = snap["is_cblr_bank"].mean() * 100.0 if not snap.empty else 0.0

    ik1, ik2, ik3, ik4, ik5, ik6 = st.columns(6)
    ik1.metric("U.S. Banking Assets", f"${snap['assets_t'].sum():,.2f} T")
    ik2.metric("Total U.S. Deposits", f"${snap['deposits_t'].sum():,.2f} T")
    ik3.metric("Industry Median NIM", f"{snap['nim_pct'].median():.2f}%")
    ik4.metric("Industry Median ROA", f"{snap['roa_pct'].median():.2f}%")
    ik5.metric("System Unrl AFS+HTM G/L", f"${snap['unrl_gl_b'].sum():,.1f} B")
    ik6.metric("CBLR (8%) Election Rate", f"{cblr_share:.1f}%")

    tier_summary = (
        snap.groupby("asset_tier")
        .agg(
            Banks=("assets_t", "count"),
            Combined_Assets_T=("assets_t", "sum"),
            CBLR_Pct=("is_cblr_bank", lambda s: s.mean() * 100.0),
            Med_Lev=("leverage_pct", "median"),
            Med_ROA=("roa_pct", "median"),
            Med_ROTCE=("rotce_pct", "median"),
            Med_NIM=("nim_pct", "median"),
            Med_COD=("cod_pct", "median"),
            Med_LTD=("ltd_pct", "median"),
            Med_NIB=("nib_pct", "median"),
            Med_Uninsured=("uninsured_pct", "median"),
            Med_CRE=("cre_pct", "median"),
            Med_NPA=("npa_pct", "median"),
        )
        .reindex([t for t in TIER_ORDER if t in snap["asset_tier"].unique()])
        .reset_index()
    )
    tier_summary.columns = [
        "Asset Tier", "Institutions", "Assets ($T)", "CBLR Opt-In (%)",
        "Med. T1 Lev (%)", "Med. ROA (%)", "Med. ROTCE (%)", "Med. NIM (%)",
        "Med. Cost of Dep (%)", "Med. Loans/Dep (%)", "Med. NIB (%)",
        "Med. Uninsured (%)", "Med. CRE/Cap (%)", "Med. NPA (%)",
    ]
    st.dataframe(
        tier_summary.style.format(
            {
                "Institutions": "{:,}", "Assets ($T)": "${:,.2f}", "CBLR Opt-In (%)": "{:.1f}",
                "Med. T1 Lev (%)": "{:.2f}", "Med. ROA (%)": "{:.2f}", "Med. ROTCE (%)": "{:.1f}",
                "Med. NIM (%)": "{:.2f}", "Med. Cost of Dep (%)": "{:.2f}", "Med. Loans/Dep (%)": "{:.1f}",
                "Med. NIB (%)": "{:.1f}", "Med. Uninsured (%)": "{:.1f}", "Med. CRE/Cap (%)": "{:.0f}",
                "Med. NPA (%)": "{:.2f}",
            },
            na_rep="—",
        ),
        width="stretch",
        hide_index=True,
    )

    med_ts = ind_raw.groupby(["report_date", "asset_tier"], as_index=False).median(numeric_only=True)
    sum_ts = ind_raw.groupby(["report_date", "asset_tier"], as_index=False)[["unrl_gl_b", "ndfi_exp_b", "brokered_b"]].sum()

    it1, it2 = st.columns(2)
    with it1:
        earn_metric = st.selectbox("Earnings & Margin Metric (Peer Median)", ["NIM (%)", "Cost of Deposits (%)", "ROA (%)", "ROTCE (%)", "PPNR / Assets (%)"], key="t1a_earn_m")
        earn_col_map = {"NIM (%)": "nim_pct", "Cost of Deposits (%)": "cod_pct", "ROA (%)": "roa_pct", "ROTCE (%)": "rotce_pct", "PPNR / Assets (%)": "ppnr_pct"}
        fig_ind_earn = px.line(med_ts, x="report_date", y=earn_col_map[earn_metric], color="asset_tier", category_orders={"asset_tier": TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"Peer-Tier Median {earn_metric}", labels={"report_date": "Quarter", earn_col_map[earn_metric]: earn_metric, "asset_tier": "Asset Tier"})
        fig_ind_earn.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_earn), width="stretch")

    with it2:
        cred_metric = st.selectbox("Credit & Concentration Metric (Peer Median)", ["Noncurrent / Assets (%)", "Annualized Net Charge-Offs (%)", "CRE / (Tier 1 + ACL) (%)"], key="t1a_cred_m")
        cred_col_map = {"Noncurrent / Assets (%)": "npa_pct", "Annualized Net Charge-Offs (%)": "nco_pct", "CRE / (Tier 1 + ACL) (%)": "cre_pct"}
        fig_ind_cred = px.line(med_ts, x="report_date", y=cred_col_map[cred_metric], color="asset_tier", category_orders={"asset_tier": TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"Peer-Tier Median {cred_metric}", labels={"report_date": "Quarter", cred_col_map[cred_metric]: cred_metric, "asset_tier": "Asset Tier"})
        fig_ind_cred.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_cred), width="stretch")

    it3, it4 = st.columns(2)
    with it3:
        fund_metric = st.selectbox("Funding & Deposit Metric (Peer Median)", ["Loans-to-Deposits (%)", "Uninsured Deposits (%)", "Non-Interest-Bearing (NIB) (%)"], key="t1a_fund_m")
        fund_col_map = {"Loans-to-Deposits (%)": "ltd_pct", "Uninsured Deposits (%)": "uninsured_pct", "Non-Interest-Bearing (NIB) (%)": "nib_pct"}
        fig_ind_fund = px.line(med_ts, x="report_date", y=fund_col_map[fund_metric], color="asset_tier", category_orders={"asset_tier": TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"Peer-Tier Median {fund_metric}", labels={"report_date": "Quarter", fund_col_map[fund_metric]: fund_metric, "asset_tier": "Asset Tier"})
        fig_ind_fund.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_fund), width="stretch")

    with it4:
        pool_metric = st.selectbox("Aggregate System Risk Pool ($ Billions, Stacked by Tier)", ["Unrealized AFS + HTM G/L ($B)", "Total NDFI Exposure — Funded + Unused ($B)", "Brokered Deposits ($B)"], key="t1a_pool_m")
        pool_col_map = {"Unrealized AFS + HTM G/L ($B)": "unrl_gl_b", "Total NDFI Exposure — Funded + Unused ($B)": "ndfi_exp_b", "Brokered Deposits ($B)": "brokered_b"}
        fig_ind_pool = px.bar(sum_ts, x="report_date", y=pool_col_map[pool_metric], color="asset_tier", category_orders={"asset_tier": TIER_ORDER}, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"System-Wide {pool_metric}", labels={"report_date": "Quarter", pool_col_map[pool_metric]: "$ Billions", "asset_tier": "Asset Tier"})
        fig_ind_pool.update_layout(barmode="relative")
        st.plotly_chart(style_sla_chart(fig_ind_pool), width="stretch")

    with st.expander("📖 Industry & Peer-Tier Trends Glossary (Wall Street Macro Framework)", expanded=False):
        st.markdown(INDUSTRY_TRENDS_GLOSSARY_MD)


def _render_bhc_industry_pulse() -> None:
    st.caption(
        "Consolidated FR Y-9C and parent-only FR Y-9LP benchmarks segmented across Federal Reserve Tailoring Tiers."
    )
    tables = set(run_query("SELECT name FROM sqlite_master WHERE type='table'")["name"].tolist())
    if "bhc_quarterly_metrics" not in tables:
        st.warning("No `bhc_quarterly_metrics` table found. Download FR Y-9C/Y-9LP files into `raw_data/bhc_data/` and run `2_build_database.py`.")
        return

    bhc_cols = set(run_query("PRAGMA table_info(bhc_quarterly_metrics)")["name"].tolist())
    bhc_quarters = run_query("SELECT DISTINCT report_date FROM bhc_quarterly_metrics ORDER BY report_date DESC")["report_date"].tolist()
    if not bhc_quarters:
        st.info("`bhc_quarterly_metrics` is empty.")
        return

    snap_q = st.selectbox("Snapshot Quarter (KPI Strip & Tailoring-Tier Scorecard)", bhc_quarters, index=0, key="bhc_pulse_q")
    tier_case_sql = (
        f"CASE WHEN m.total_assets >= 250000000 THEN '{BHC_TIER_GSIB}' "
        f"WHEN m.total_assets >= 100000000 THEN '{BHC_TIER_LARGE_REG}' "
        f"WHEN m.total_assets >= 10000000 THEN '{BHC_TIER_MIDSIZE}' "
        f"ELSE '{BHC_TIER_SMALL}' END"
    )

    bhc_raw = run_query(
        f"""
        WITH sub_agg AS (
            SELECT b.parent_rssd_id, q.report_date, SUM(q.total_assets) AS sub_total_assets
            FROM quarterly_metrics q JOIN banks b ON q.rssd_id = b.rssd_id
            WHERE b.parent_rssd_id > 0
            GROUP BY b.parent_rssd_id, q.report_date
        )
        SELECT m.report_date,
               {tier_case_sql} AS bhc_tier,
               m.total_assets / 1e9 AS assets_t,
               m.total_assets / 1e6 AS assets_b,
               CASE WHEN s.sub_total_assets IS NOT NULL AND m.total_assets > 0 THEN MAX(m.total_assets - s.sub_total_assets, 0) / 1e6 ELSE NULL END AS nonbank_assets_b,
               CASE WHEN s.sub_total_assets IS NOT NULL AND m.total_assets > 0 THEN ((m.total_assets - s.sub_total_assets) / m.total_assets) * 100.0 ELSE NULL END AS nonbank_share_pct,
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
        LEFT JOIN sub_agg s ON m.parent_rssd_id = s.parent_rssd_id AND m.report_date = s.report_date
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
    k5.metric("System Non-Bank Assets", f"${tot_nb_b / 1000.0:,.2f} T" if pd.notna(tot_nb_b) else "N/A")

    tier_summary = (
        snap.groupby("bhc_tier")
        .agg(
            BHCs=("assets_t", "count"), Assets_T=("assets_t", "sum"),
            Med_CET1=("cet1_pct", "median"), Med_Lev=("leverage_pct", "median"),
            Med_Adj_TCE=("adj_tce_pct", "median"), Med_ROA=("roa_pct", "median"),
            Med_Texas=("texas_pct", "median"), Med_Double_Lev=("double_lev_pct", "median"),
            Med_Runway=("cash_runway_yrs", "median"), Med_NonBank=("nonbank_share_pct", "median"),
        )
        .reindex([t for t in BHC_TIER_ORDER if t in snap["bhc_tier"].unique()])
        .reset_index()
    )
    tier_summary.columns = [
        "Federal Reserve Tailoring Tier", "BHCs", "Assets ($T)", "Med. CET1 (%)", "Med. T1 Lev (%)",
        "Med. Adj. TCE (%)", "Med. ROA (%)", "Med. Texas (%)", "Med. Double Lev (%)",
        "Med. Runway (Yrs)", "Med. Non-Bank (%)",
    ]
    st.dataframe(
        tier_summary.style.format(
            {"BHCs": "{:,}", "Assets ($T)": "${:,.2f}", "Med. CET1 (%)": "{:.2f}", "Med. T1 Lev (%)": "{:.2f}",
             "Med. Adj. TCE (%)": "{:.2f}", "Med. ROA (%)": "{:.2f}", "Med. Texas (%)": "{:.1f}",
             "Med. Double Lev (%)": "{:.1f}", "Med. Runway (Yrs)": "{:.1f}", "Med. Non-Bank (%)": "{:.1f}"},
            na_rep="—",
        ),
        width="stretch",
        hide_index=True,
    )

    med_ts = bhc_raw.groupby(["report_date", "bhc_tier"], as_index=False).median(numeric_only=True)
    sum_ts = bhc_raw.groupby(["report_date", "bhc_tier"], as_index=False)[["nonbank_assets_b", "unrl_gl_b"]].sum()

    r1c1, r1c2 = st.columns(2)
    with r1c1:
        solv_choice = st.selectbox("Consolidated Solvency & Profitability (Peer Median)", ["CET1 (%)", "Tier 1 Leverage (%)", "Adjusted TCE (%)", "Annualized ROA (%)"], key="bhc_p_solv")
        solv_map = {"CET1 (%)": "cet1_pct", "Tier 1 Leverage (%)": "leverage_pct", "Adjusted TCE (%)": "adj_tce_pct", "Annualized ROA (%)": "roa_pct"}
        col_s = solv_map[solv_choice]
        if med_ts[col_s].dropna().empty:
            st.info(f"**{solv_choice}:** Re-run `2_build_database.py` with FR Y-9LP additions to populate.")
        else:
            fig1 = px.line(med_ts, x="report_date", y=col_s, color="bhc_tier", category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"BHC Peer-Tier Median {solv_choice}", labels={"report_date": "Quarter", col_s: solv_choice, "bhc_tier": "Tailoring Tier"})
            fig1.update_traces(line=dict(width=3), marker=dict(size=7))
            st.plotly_chart(style_sla_chart(fig1), width="stretch")

    with r1c2:
        par_choice = st.selectbox("Parent-Only Leverage & Liquidity (FR Y-9LP Peer Median)", ["Double Leverage Ratio (%)", "Parent Debt / Equity (%)", "Parent Cash Runway (Yrs)", "Sub Dividend Reliance (%)"], key="bhc_p_par")
        par_map = {"Double Leverage Ratio (%)": "double_lev_pct", "Parent Debt / Equity (%)": "parent_dte_pct", "Parent Cash Runway (Yrs)": "cash_runway_yrs", "Sub Dividend Reliance (%)": "div_reliance_pct"}
        col_p = par_map[par_choice]
        if med_ts[col_p].dropna().empty:
            st.info(f"**{par_choice}:** Re-run `2_build_database.py` with FR Y-9LP additions to populate.")
        else:
            fig2 = px.line(med_ts, x="report_date", y=col_p, color="bhc_tier", category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"BHC Peer-Tier Median {par_choice}", labels={"report_date": "Quarter", col_p: par_choice, "bhc_tier": "Tailoring Tier"})
            fig2.update_traces(line=dict(width=3), marker=dict(size=7))
            st.plotly_chart(style_sla_chart(fig2), width="stretch")

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        cred_choice = st.selectbox("Consolidated Credit & Securities Overhang (Peer Median)", ["Texas Ratio (%)", "Noncurrent / Assets (%)", "CRE / (Tier 1 + ACL) (%)", "Unrl G/L / CET1 (%)"], key="bhc_p_cred")
        cred_map = {"Texas Ratio (%)": "texas_pct", "Noncurrent / Assets (%)": "npa_pct", "CRE / (Tier 1 + ACL) (%)": "cre_pct", "Unrl G/L / CET1 (%)": "unrl_gl_cet1_pct"}
        col_c = cred_map[cred_choice]
        fig3 = px.line(med_ts, x="report_date", y=col_c, color="bhc_tier", category_orders={"bhc_tier": BHC_TIER_ORDER}, markers=True, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"BHC Peer-Tier Median {cred_choice}", labels={"report_date": "Quarter", col_c: cred_choice, "bhc_tier": "Tailoring Tier"})
        fig3.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig3), width="stretch")

    with r2c2:
        pool_choice = st.selectbox("System-Wide BHC Risk Pool ($ Billions, Stacked by Tier)", ["Implied Non-Bank Assets ($B)", "Consolidated Unrealized AFS + HTM G/L ($B)"], key="bhc_p_pool")
        pool_col = "nonbank_assets_b" if "Non-Bank" in pool_choice else "unrl_gl_b"
        fig4 = px.bar(sum_ts, x="report_date", y=pool_col, color="bhc_tier", category_orders={"bhc_tier": BHC_TIER_ORDER}, color_discrete_sequence=PASTEL_PRIMARY_PALETTE, title=f"System-Wide {pool_choice}", labels={"report_date": "Quarter", pool_col: "$ Billions", "bhc_tier": "Tailoring Tier"})
        fig4.update_layout(barmode="relative")
        st.plotly_chart(style_sla_chart(fig4), width="stretch")

    with st.expander("📖 Holding Company Tailoring Tiers & FR Y-9LP Macro Glossary", expanded=False):
        st.markdown(BHC_PULSE_GLOSSARY_MD)


if sel_universe == universe_opts[0]:
    _render_bank_industry_pulse()
else:
    _render_bhc_industry_pulse()
