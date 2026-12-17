"""Zone 1: Dual-Perspective Brokered & Reciprocal Deposit Market Screener."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.config.glossaries import BROKERED_DEPOSITS_GLOSSARY_MD
from src.config.thresholds import (
    BROKERED_DEP_HIGH,
    BROKERED_DEP_WATCH,
    BROKERED_ROLLOVER_ACTIVE_M,
    BROKERED_ROLLOVER_STRONG_M,
    BROKERED_T1_LEV_BUFFER,
    CRE_CAP_GUIDANCE,
    FHLB_ASSETS_ACTIVE,
    FHLB_ASSETS_SEVERE,
    LIQUID_ASSETS_SURPLUS_STRONG,
    LIQUID_ASSETS_THIN,
    LTD_LOANED_UP,
    LTD_STRETCH,
    LTD_SURPLUS_STRONG,
    PCA_T1_LEV_WELL_CAP,
    TEXAS_RATIO_SEVERE,
    TEXAS_RATIO_WATCH,
    UNRL_GL_CET1_SEVERE,
    UNRL_GL_CET1_WATCH,
)
from src.data.db import (
    get_available_quarters,
    get_available_states,
    get_metrics_columns,
    run_query,
    safe_col_sql,
)
from src.ui.theme import ICON_TARGET

st.markdown(
    f'<div class="sla-section-title">{ICON_TARGET}Brokered &amp; Reciprocal Deposit Market Screener (Dual-Perspective)</div>',
    unsafe_allow_html=True,
)

quarters = get_available_quarters()
states_list = get_available_states()
avail_cols = get_metrics_columns()
existing_tables = set(
    run_query("SELECT name FROM sqlite_master WHERE type='table'")["name"].tolist()
)
has_enforcement = "enforcement_actions" in existing_tables
ea_cols = (
    set(run_query("PRAGMA table_info(enforcement_actions)")["name"].tolist())
    if has_enforcement
    else set()
)

bd_mode = st.radio(
    "Market Perspective",
    [
        "Funding Demand (Banks Needing Brokered Deposits)",
        "Excess Liquidity (Surplus Banks Active in Brokered / Reciprocal)",
    ],
    horizontal=True,
    key="t4_bd_mode",
)
is_demand = bd_mode.startswith("Funding Demand")

if is_demand:
    st.caption(
        "Screens for loaned-up or liquidity-constrained banks with active funding needs "
        "or near-term brokered rollover walls."
    )
else:
    st.caption(
        "Screens for well-capitalized, deposit-surplus banks (low Loans/Deposits, high liquid assets) "
        "actively participating in reciprocal or brokered deposit networks."
    )

bf1, bf2, bf3, bf4, bf5 = st.columns(5)
with bf1:
    b_selected_q = st.selectbox("Reporting Quarter", quarters, index=0, key="t4_q")
with bf2:
    b_min_assets = st.number_input("Min Assets ($ Millions)", min_value=0, value=250, step=50, key="t4_min_a")
with bf3:
    b_max_assets = st.number_input(
        "Max Assets ($ Millions, 0 = No Cap)",
        min_value=0,
        value=25000 if is_demand else 0,
        step=500,
        key="t4_max_a",
    )
with bf4:
    if is_demand:
        b_brok_range = st.slider("Brokered / Total Deposits (%)", 0.0, 100.0, (0.0, 20.0), 1.0, key="t4_brok_rng")
    else:
        b_min_liq = st.slider("Min Liquid Assets / Assets (%)", 0, 60, 20, 5, key="t4_min_liq")
with bf5:
    if is_demand:
        b_ltd_thresh = st.slider("Min Loans-to-Deposits (%)", 0, 130, 85, 5, key="t4_ltd_min")
    else:
        b_ltd_thresh = st.slider("Max Loans-to-Deposits (%)", 20, 100, 70, 5, key="t4_ltd_max")

bf6, bf7, bf8, bf9 = st.columns(4)
with bf6:
    b_pca_gate = st.selectbox(
        "FDIC Sec. 29 Eligibility Gate (Incl. 2026 CBLR 8%)",
        [
            "Well-Capitalized Only (Basel ≥5% | CBLR >8%)",
            "Include Adequately Cap / CBLR Grace",
            "All Institutions (No PCA Filter)",
        ],
        index=0,
        key="t4_pca",
    )
with bf7:
    b_max_texas = st.slider("Max Texas Ratio Guardrail (%)", 10, 200, 50, 5, key="t4_max_tx")
with bf8:
    b_state = st.selectbox("State Filter", ["All States"] + states_list, index=0, key="t4_state")
with bf9:
    if is_demand:
        b_sort = st.selectbox(
            "Rank Targets By",
            [
                "Loans-to-Deposits (%) (High)",
                "Brokered Maturing ≤1Y ($M) (High)",
                "Funding Gap: Loans - Dep ($M) (High)",
                "Cost of Deposits (%) (High)",
                "FHLB / Assets (%) (High)",
                "Brokered / Deposits (%) (High)",
            ],
            index=0,
            key="t4_sort_dem",
        )
    else:
        b_sort = st.selectbox(
            "Rank Surplus Banks By",
            [
                "Total Reciprocal ($M) (High)",
                "Brokered ($M) (High)",
                "Liquid / Assets (%) (High)",
                "Loans-to-Deposits (%) (Low)",
                "Deposits ($M) (High)",
            ],
            index=0,
            key="t4_sort_sup",
        )

cblr_flag_sql = safe_col_sql(
    avail_cols,
    "is_cblr_bank",
    "COALESCE(m.is_cblr_bank, 0)",
    "CASE WHEN m.total_assets < 10000000 AND m.tier1_leverage_ratio IS NOT NULL AND m.cet1_ratio IS NULL THEN 1 ELSE 0 END",
)
fw_label_sql = safe_col_sql(
    avail_cols,
    "capital_framework",
    "m.capital_framework",
    "CASE WHEN m.total_assets < 10000000 AND m.tier1_leverage_ratio IS NOT NULL AND m.cet1_ratio IS NULL THEN 'CBLR (8%)' ELSE 'Basel III' END",
)
b_exclude_open_ea = st.checkbox(
    "Exclude Banks with Open Regulatory Enforcement Orders (Sec. 29 / Capital-Order Guardrail)",
    value=False,
    key="t4_excl_ea",
)

brok_1yr_sql = safe_col_sql(avail_cols, "brokered_mat_le_1yr", "ROUND(m.brokered_mat_le_1yr / 1000.0, 1)")
recip_m_sql = safe_col_sql(avail_cols, "reciprocal_deposits", "ROUND(m.reciprocal_deposits / 1000.0, 1)")
brecip_m_sql = safe_col_sql(avail_cols, "brokered_reciprocal_deposits", "ROUND(m.brokered_reciprocal_deposits / 1000.0, 1)")
recip_pct_sql = safe_col_sql(avail_cols, "reciprocal_to_deposits", "ROUND(m.reciprocal_to_deposits * 100, 1)")
cod_sql = safe_col_sql(avail_cols, "cost_of_deposits", "ROUND(m.cost_of_deposits * 100, 2)")
dep_yoy_sql = safe_col_sql(avail_cols, "deposit_growth_yoy", "ROUND(m.deposit_growth_yoy * 100, 1)")
fhlb_t4_sql = safe_col_sql(avail_cols, "fhlb_to_assets", "ROUND(m.fhlb_to_assets * 100, 1)")
unrl_t4_sql = safe_col_sql(
    avail_cols,
    "unrealized_gl_to_cet1",
    "ROUND(m.unrealized_gl_to_cet1 * 100, 1)",
    "ROUND(((m.afs_unrealized_gl + m.htm_unrealized_gl) / NULLIF(COALESCE(NULLIF(m.cet1_capital, 0), m.tier1_capital), 0)) * 100, 1)",
)
gap_sql = safe_col_sql(
    avail_cols, "funding_gap", "ROUND(m.funding_gap / 1000.0, 1)", "ROUND((m.total_loans - m.total_deposits) / 1000.0, 1)"
)

if is_demand:
    b_order_map = {
        "Loans-to-Deposits (%) (High)": "m.loans_to_deposits DESC",
        "Brokered Maturing ≤1Y ($M) (High)": "m.brokered_mat_le_1yr DESC" if "brokered_mat_le_1yr" in avail_cols else "m.brokered_deposits DESC",
        "Funding Gap: Loans - Dep ($M) (High)": "(m.total_loans - m.total_deposits) DESC",
        "Cost of Deposits (%) (High)": "m.cost_of_deposits DESC" if "cost_of_deposits" in avail_cols else "m.loans_to_deposits DESC",
        "FHLB / Assets (%) (High)": "m.fhlb_to_assets DESC" if "fhlb_to_assets" in avail_cols else "m.loans_to_deposits DESC",
        "Brokered / Deposits (%) (High)": "m.brokered_ratio DESC",
    }
    where_clauses = [
        "m.report_date = ?",
        "(m.total_assets / 1000.0) >= ?",
        "COALESCE(m.brokered_ratio * 100.0, 0.0) BETWEEN ? AND ?",
        "COALESCE(m.loans_to_deposits * 100.0, 0.0) >= ?",
        "COALESCE(m.texas_ratio * 100.0, 0.0) <= ?",
    ]
    params: list[object] = [b_selected_q, b_min_assets, b_brok_range[0], b_brok_range[1], b_ltd_thresh, b_max_texas]
else:
    b_order_map = {
        "Total Reciprocal ($M) (High)": "m.reciprocal_deposits DESC" if "reciprocal_deposits" in avail_cols else "m.brokered_deposits DESC",
        "Brokered ($M) (High)": "m.brokered_deposits DESC",
        "Liquid / Assets (%) (High)": "m.liquid_assets_ratio DESC",
        "Loans-to-Deposits (%) (Low)": "m.loans_to_deposits ASC",
        "Deposits ($M) (High)": "m.total_deposits DESC",
    }
    recip_active = (
        "(COALESCE(m.reciprocal_deposits, 0) > 0 OR COALESCE(m.brokered_deposits, 0) > 0)"
        if "reciprocal_deposits" in avail_cols
        else "COALESCE(m.brokered_deposits, 0) > 0"
    )
    where_clauses = [
        "m.report_date = ?",
        "(m.total_assets / 1000.0) >= ?",
        "COALESCE(m.liquid_assets_ratio * 100.0, 0.0) >= ?",
        "COALESCE(m.loans_to_deposits * 100.0, 999.0) <= ?",
        "COALESCE(m.texas_ratio * 100.0, 0.0) <= ?",
        recip_active,
    ]
    params = [b_selected_q, b_min_assets, b_min_liq, b_ltd_thresh, b_max_texas]

if b_max_assets > 0:
    where_clauses.append("(m.total_assets / 1000.0) <= ?")
    params.append(b_max_assets)

# CBLR-aware FDIC Sec. 29 Well-Capitalized check (CBLR requires > 8.0% Leverage; Basel III requires >= 5.0%)
if b_pca_gate.startswith("Well-Capitalized"):
    where_clauses.append(
        f"(({cblr_flag_sql} = 1 AND COALESCE(m.tier1_leverage_ratio, 0.0) > 0.08) "
        f"OR ({cblr_flag_sql} = 0 AND COALESCE(m.tier1_leverage_ratio, 0.0) >= 0.05))"
    )
elif b_pca_gate.startswith("Include Adequately"):
    where_clauses.append(
        f"(({cblr_flag_sql} = 1 AND COALESCE(m.tier1_leverage_ratio, 0.0) > 0.07) "
        f"OR ({cblr_flag_sql} = 0 AND COALESCE(m.tier1_leverage_ratio, 0.0) >= 0.04))"
    )

if b_state != "All States":
    where_clauses.append("b.state = ?")
    params.append(b_state)

ea_join_sql = ""
ea_select_sql = '0 AS "Open Orders", NULL AS "Order Agency",'
if has_enforcement:
    role_filter = "AND COALESCE(record_role, 'Primary') != 'Termination'" if "record_role" in ea_cols else ""
    ea_join_sql = f"""
    LEFT JOIN (
        SELECT cert_number,
               COUNT(*) AS open_order_cnt,
               GROUP_CONCAT(DISTINCT regulator) AS order_agencies
        FROM enforcement_actions
        WHERE UPPER(status) = 'OPEN'
          AND UPPER(COALESCE(entity_level, 'Bank')) = 'BANK'
          {role_filter}
        GROUP BY cert_number
    ) ea ON b.cert_number = ea.cert_number
    """
    ea_select_sql = 'COALESCE(ea.open_order_cnt, 0) AS "Open Orders", ea.order_agencies AS "Order Agency",'
    if b_exclude_open_ea:
        where_clauses.append("COALESCE(ea.open_order_cnt, 0) = 0")

b_sql = f"""
    SELECT b.cert_number AS "FDIC Cert",
           b.bank_name AS "Bank Name",
           b.state AS "State",
           {fw_label_sql} AS "Capital Framework",
           {ea_select_sql}
           ROUND(m.total_assets / 1000.0, 1) AS "Assets ($M)",
           ROUND(m.total_deposits / 1000.0, 1) AS "Deposits ($M)",
           ROUND(m.loans_to_deposits * 100, 1) AS "Loans / Dep (%)",
           {gap_sql} AS "Funding Gap ($M)",
           ROUND(m.brokered_deposits / 1000.0, 1) AS "Brokered ($M)",
           ROUND(m.brokered_ratio * 100, 1) AS "Brokered / Dep (%)",
           {brok_1yr_sql} AS "Brok. Mat ≤1Y ($M)",
           {recip_m_sql} AS "Total Reciprocal ($M)",
           {brecip_m_sql} AS "Brokered Recip ($M)",
           {recip_pct_sql} AS "Reciprocal / Dep (%)",
           {cod_sql} AS "Cost of Dep (%)",
           {dep_yoy_sql} AS "Dep Growth YoY (%)",
           {fhlb_t4_sql} AS "FHLB / Assets (%)",
           ROUND(m.liquid_assets_ratio * 100, 1) AS "Liquid / Assets (%)",
           ROUND(m.tier1_leverage_ratio * 100, 2) AS "Tier 1 Lev (%)",
           ROUND(m.texas_ratio * 100, 1) AS "Texas Ratio (%)",
           ROUND(m.cre_to_tier1_plus_acl * 100, 0) AS "CRE / Cap (%)",
           {unrl_t4_sql} AS "Unrl G/L / CET1 (%)"
    FROM quarterly_metrics m
    JOIN banks b ON m.rssd_id = b.rssd_id
    {ea_join_sql}
    WHERE {" AND ".join(where_clauses)}
    ORDER BY {b_order_map[b_sort]}
    LIMIT 300
"""
broker_df = run_query(b_sql, tuple(params))

bk1, bk2, bk3, bk4 = st.columns(4)
bk1.metric("Qualified Target Banks" if is_demand else "Qualified Surplus Banks", f"{len(broker_df):,}")
if not broker_df.empty:
    tot_brok = broker_df["Brokered ($M)"].sum() / 1000.0
    if is_demand:
        pos_gap = broker_df["Funding Gap ($M)"].clip(lower=0).sum() / 1000.0
        mat_1yr = broker_df["Brok. Mat ≤1Y ($M)"].dropna().sum() / 1000.0
        bk2.metric("Combined Positive Funding Gap", f"${pos_gap:,.2f} B")
        bk3.metric("Total Existing Brokered Dep.", f"${tot_brok:,.2f} B")
        bk4.metric("Brokered Maturing ≤1 Year", f"${mat_1yr:,.2f} B" if "brokered_mat_le_1yr" in avail_cols else "Rebuild DB")
    else:
        bk2.metric("Combined Deposit Pool", f"${broker_df['Deposits ($M)'].sum() / 1000.0:,.2f} B")
        bk3.metric("Total Reciprocal Deposits", f"${broker_df['Total Reciprocal ($M)'].dropna().sum() / 1000.0:,.2f} B")
        bk4.metric("Median Liquid / Assets", f"{broker_df['Liquid / Assets (%)'].median():.1f}%")

display_cols = (
    [
        "FDIC Cert", "Bank Name", "State", "Capital Framework", "Open Orders", "Order Agency", "Assets ($M)", "Loans / Dep (%)",
        "Funding Gap ($M)", "Brokered ($M)", "Brokered / Dep (%)",
        "Brok. Mat ≤1Y ($M)", "Brokered Recip ($M)", "Cost of Dep (%)",
        "Dep Growth YoY (%)", "FHLB / Assets (%)", "Liquid / Assets (%)",
        "Tier 1 Lev (%)", "Texas Ratio (%)", "CRE / Cap (%)", "Unrl G/L / CET1 (%)",
    ]
    if is_demand
    else [
        "FDIC Cert", "Bank Name", "State", "Capital Framework", "Open Orders", "Order Agency", "Assets ($M)", "Deposits ($M)",
        "Loans / Dep (%)", "Liquid / Assets (%)", "Total Reciprocal ($M)",
        "Reciprocal / Dep (%)", "Brokered Recip ($M)", "Brokered ($M)",
        "Brokered / Dep (%)", "Cost of Dep (%)", "FHLB / Assets (%)",
        "Tier 1 Lev (%)", "Texas Ratio (%)",
    ]
)
disp_df = broker_df[display_cols].copy()


def style_broker_targets(df: pd.DataFrame) -> pd.DataFrame:
    normal = "background-color: #F4F7FA; color: #1A1A1A; font-family: 'Inter', sans-serif; font-weight: 600;"
    strong = "background-color: #DCFCE7; color: #166534; font-family: 'Inter', sans-serif; font-weight: 700;"
    active = "background-color: #DBEAFE; color: #1E40AF; font-family: 'Inter', sans-serif; font-weight: 700;"
    moderate = "background-color: #FEF3C7; color: #C2410C; font-family: 'Inter', sans-serif; font-weight: 700;"
    severe = "background-color: #FEE2E2; color: #B91C1C; font-family: 'Inter', sans-serif; font-weight: 700;"

    styles = pd.DataFrame(normal, index=df.index, columns=df.columns)
    if is_demand:
        v = pd.to_numeric(df["Loans / Dep (%)"], errors="coerce")
        styles.loc[v >= LTD_STRETCH, "Loans / Dep (%)"] = active
        styles.loc[v >= LTD_LOANED_UP, "Loans / Dep (%)"] = strong

        v = pd.to_numeric(df["Brokered / Dep (%)"], errors="coerce")
        styles.loc[(v >= 1.0) & (v <= BROKERED_DEP_WATCH), "Brokered / Dep (%)"] = strong
        styles.loc[v > BROKERED_DEP_HIGH, "Brokered / Dep (%)"] = moderate

        v = pd.to_numeric(df["Brok. Mat ≤1Y ($M)"], errors="coerce")
        styles.loc[v >= BROKERED_ROLLOVER_ACTIVE_M, "Brok. Mat ≤1Y ($M)"] = active
        styles.loc[v >= BROKERED_ROLLOVER_STRONG_M, "Brok. Mat ≤1Y ($M)"] = strong

        v = pd.to_numeric(df["FHLB / Assets (%)"], errors="coerce")
        styles.loc[(v >= FHLB_ASSETS_ACTIVE) & (v <= FHLB_ASSETS_SEVERE), "FHLB / Assets (%)"] = active
        styles.loc[v > FHLB_ASSETS_SEVERE, "FHLB / Assets (%)"] = moderate

        v = pd.to_numeric(df["Liquid / Assets (%)"], errors="coerce")
        styles.loc[v < LIQUID_ASSETS_THIN, "Liquid / Assets (%)"] = active
    else:
        v = pd.to_numeric(df["Loans / Dep (%)"], errors="coerce")
        styles.loc[v <= LTD_SURPLUS_STRONG, "Loans / Dep (%)"] = strong
        v = pd.to_numeric(df["Liquid / Assets (%)"], errors="coerce")
        styles.loc[v >= LIQUID_ASSETS_SURPLUS_STRONG, "Liquid / Assets (%)"] = strong
        v = pd.to_numeric(df["Total Reciprocal ($M)"], errors="coerce")
        styles.loc[v > 0.0, "Total Reciprocal ($M)"] = active

    # CBLR-aware Tier 1 Leverage highlighting (CBLR 8% floor vs. Basel III 5% floor)
    lev = pd.to_numeric(df["Tier 1 Lev (%)"], errors="coerce")
    is_cblr = df["Capital Framework"].astype(str).str.contains("CBLR", na=False)
    styles.loc[(~is_cblr) & (lev < BROKERED_T1_LEV_BUFFER), "Tier 1 Lev (%)"] = moderate
    styles.loc[(~is_cblr) & (lev < PCA_T1_LEV_WELL_CAP), "Tier 1 Lev (%)"] = severe
    styles.loc[is_cblr & (lev <= 8.5), "Tier 1 Lev (%)"] = moderate
    styles.loc[is_cblr & (lev <= 8.0), "Tier 1 Lev (%)"] = severe

    if "Open Orders" in df.columns:
        eo = pd.to_numeric(df["Open Orders"], errors="coerce")
        styles.loc[eo > 0, "Open Orders"] = severe
        styles.loc[eo > 0, "Order Agency"] = severe

    tx = pd.to_numeric(df["Texas Ratio (%)"], errors="coerce")
    styles.loc[tx > TEXAS_RATIO_WATCH, "Texas Ratio (%)"] = moderate
    styles.loc[tx > TEXAS_RATIO_SEVERE, "Texas Ratio (%)"] = severe

    if "CRE / Cap (%)" in df.columns:
        v = pd.to_numeric(df["CRE / Cap (%)"], errors="coerce")
        styles.loc[v > CRE_CAP_GUIDANCE, "CRE / Cap (%)"] = severe
    if "Unrl G/L / CET1 (%)" in df.columns:
        v = pd.to_numeric(df["Unrl G/L / CET1 (%)"], errors="coerce")
        styles.loc[v < UNRL_GL_CET1_WATCH, "Unrl G/L / CET1 (%)"] = moderate
        styles.loc[v < UNRL_GL_CET1_SEVERE, "Unrl G/L / CET1 (%)"] = severe
    return styles


fmt_map = {
    "Open Orders": "{:.0f}", "Assets ($M)": "{:,.1f}", "Deposits ($M)": "{:,.1f}", "Loans / Dep (%)": "{:.1f}",
    "Funding Gap ($M)": "{:,.1f}", "Brokered ($M)": "{:,.1f}", "Brokered / Dep (%)": "{:.1f}",
    "Brok. Mat ≤1Y ($M)": "{:,.1f}", "Total Reciprocal ($M)": "{:,.1f}", "Brokered Recip ($M)": "{:,.1f}",
    "Reciprocal / Dep (%)": "{:.1f}", "Cost of Dep (%)": "{:.2f}", "Dep Growth YoY (%)": "{:.1f}",
    "FHLB / Assets (%)": "{:.1f}", "Liquid / Assets (%)": "{:.1f}", "Tier 1 Lev (%)": "{:.2f}",
    "Texas Ratio (%)": "{:.1f}", "CRE / Cap (%)": "{:.0f}", "Unrl G/L / CET1 (%)": "{:.1f}",
}

if not disp_df.empty:
    active_fmt = {k: v for k, v in fmt_map.items() if k in disp_df.columns}
    st.dataframe(
        disp_df.style.apply(style_broker_targets, axis=None).format(active_fmt, na_rep="—"),
        use_container_width=True,
        hide_index=True,
    )
    prefix = "brokered_demand_targets" if is_demand else "excess_liquidity_placers"
    st.download_button(
        label="Download Filtered Deposit Screener Results (CSV)",
        data=disp_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{prefix}_{b_selected_q}.csv",
        mime="text/csv",
    )
else:
    st.info("No banks match the current brokered deposit filters.")

with st.expander("📖 Deposit Market Glossary & Dual-Perspective Guide", expanded=False):
    st.markdown(BROKERED_DEPOSITS_GLOSSARY_MD)
