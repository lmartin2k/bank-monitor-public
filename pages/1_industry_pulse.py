"""Zone 1: Banking Industry & Peer-Tier Macro Trends (Wall Street QBP Lens)."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.config.glossaries import INDUSTRY_TRENDS_GLOSSARY_MD
from src.config.thresholds import TIER_ORDER
from src.data.db import (
    get_available_quarters,
    get_metrics_columns,
    run_query,
    safe_col_sql,
)
from src.ui.charts import style_sla_chart
from src.ui.theme import ICON_BANK, PASTEL_PRIMARY_PALETTE

st.markdown(
    f'<div class="sla-section-title">{ICON_BANK}Banking Industry &amp; Peer-Tier Macro Pulse</div>',
    unsafe_allow_html=True,
)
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

tier_sql = safe_col_sql(
    avail_cols,
    "asset_tier",
    "asset_tier",
    "CASE WHEN total_assets >= 100000000 THEN 'Large / G-SIB (>$100B)' "
    "WHEN total_assets >= 10000000 THEN 'Regional ($10B-$100B)' "
    "ELSE 'Community (<$10B)' END",
)
# 2026 CBLR (8%) detection: honor explicit column if built, else infer from RC-R Part I signature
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
    ORDER BY report_date ASC
    """
)

if ind_raw.empty:
    st.info("No industry data available. Rebuild `public_monitor.db` first.")
else:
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
        "Asset Tier",
        "Institutions",
        "Assets ($T)",
        "CBLR Opt-In (%)",
        "Med. T1 Lev (%)",
        "Med. ROA (%)",
        "Med. ROTCE (%)",
        "Med. NIM (%)",
        "Med. Cost of Dep (%)",
        "Med. Loans/Dep (%)",
        "Med. NIB (%)",
        "Med. Uninsured (%)",
        "Med. CRE/Cap (%)",
        "Med. NPA (%)",
    ]
    st.dataframe(
        tier_summary.style.format(
            {
                "Institutions": "{:,}",
                "Assets ($T)": "${:,.2f}",
                "CBLR Opt-In (%)": "{:.1f}",
                "Med. T1 Lev (%)": "{:.2f}",
                "Med. ROA (%)": "{:.2f}",
                "Med. ROTCE (%)": "{:.1f}",
                "Med. NIM (%)": "{:.2f}",
                "Med. Cost of Dep (%)": "{:.2f}",
                "Med. Loans/Dep (%)": "{:.1f}",
                "Med. NIB (%)": "{:.1f}",
                "Med. Uninsured (%)": "{:.1f}",
                "Med. CRE/Cap (%)": "{:.0f}",
                "Med. NPA (%)": "{:.2f}",
            },
            na_rep="—",
        ),
        use_container_width=True,
        hide_index=True,
    )

    med_ts = ind_raw.groupby(["report_date", "asset_tier"], as_index=False).median(
        numeric_only=True
    )
    sum_ts = (
        ind_raw.groupby(["report_date", "asset_tier"], as_index=False)[
            ["unrl_gl_b", "ndfi_exp_b", "brokered_b"]
        ]
        .sum()
    )

    it1, it2 = st.columns(2)
    with it1:
        earn_metric = st.selectbox(
            "Earnings & Margin Metric (Peer Median)",
            ["NIM (%)", "Cost of Deposits (%)", "ROA (%)", "ROTCE (%)", "PPNR / Assets (%)"],
            key="t1a_earn_m",
        )
        earn_col_map = {
            "NIM (%)": "nim_pct",
            "Cost of Deposits (%)": "cod_pct",
            "ROA (%)": "roa_pct",
            "ROTCE (%)": "rotce_pct",
            "PPNR / Assets (%)": "ppnr_pct",
        }
        fig_ind_earn = px.line(
            med_ts,
            x="report_date",
            y=earn_col_map[earn_metric],
            color="asset_tier",
            category_orders={"asset_tier": TIER_ORDER},
            markers=True,
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"Peer-Tier Median {earn_metric}",
            labels={
                "report_date": "Quarter",
                earn_col_map[earn_metric]: earn_metric,
                "asset_tier": "Asset Tier",
            },
        )
        fig_ind_earn.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_earn), use_container_width=True)

    with it2:
        cred_metric = st.selectbox(
            "Credit & Concentration Metric (Peer Median)",
            [
                "Noncurrent / Assets (%)",
                "Annualized Net Charge-Offs (%)",
                "CRE / (Tier 1 + ACL) (%)",
            ],
            key="t1a_cred_m",
        )
        cred_col_map = {
            "Noncurrent / Assets (%)": "npa_pct",
            "Annualized Net Charge-Offs (%)": "nco_pct",
            "CRE / (Tier 1 + ACL) (%)": "cre_pct",
        }
        fig_ind_cred = px.line(
            med_ts,
            x="report_date",
            y=cred_col_map[cred_metric],
            color="asset_tier",
            category_orders={"asset_tier": TIER_ORDER},
            markers=True,
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"Peer-Tier Median {cred_metric}",
            labels={
                "report_date": "Quarter",
                cred_col_map[cred_metric]: cred_metric,
                "asset_tier": "Asset Tier",
            },
        )
        fig_ind_cred.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_cred), use_container_width=True)

    it3, it4 = st.columns(2)
    with it3:
        fund_metric = st.selectbox(
            "Funding & Deposit Metric (Peer Median)",
            [
                "Loans-to-Deposits (%)",
                "Uninsured Deposits (%)",
                "Non-Interest-Bearing (NIB) (%)",
            ],
            key="t1a_fund_m",
        )
        fund_col_map = {
            "Loans-to-Deposits (%)": "ltd_pct",
            "Uninsured Deposits (%)": "uninsured_pct",
            "Non-Interest-Bearing (NIB) (%)": "nib_pct",
        }
        fig_ind_fund = px.line(
            med_ts,
            x="report_date",
            y=fund_col_map[fund_metric],
            color="asset_tier",
            category_orders={"asset_tier": TIER_ORDER},
            markers=True,
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"Peer-Tier Median {fund_metric}",
            labels={
                "report_date": "Quarter",
                fund_col_map[fund_metric]: fund_metric,
                "asset_tier": "Asset Tier",
            },
        )
        fig_ind_fund.update_traces(line=dict(width=3), marker=dict(size=7))
        st.plotly_chart(style_sla_chart(fig_ind_fund), use_container_width=True)

    with it4:
        pool_metric = st.selectbox(
            "Aggregate System Risk Pool ($ Billions, Stacked by Tier)",
            [
                "Unrealized AFS + HTM G/L ($B)",
                "Total NDFI Exposure — Funded + Unused ($B)",
                "Brokered Deposits ($B)",
            ],
            key="t1a_pool_m",
        )
        pool_col_map = {
            "Unrealized AFS + HTM G/L ($B)": "unrl_gl_b",
            "Total NDFI Exposure — Funded + Unused ($B)": "ndfi_exp_b",
            "Brokered Deposits ($B)": "brokered_b",
        }
        fig_ind_pool = px.bar(
            sum_ts,
            x="report_date",
            y=pool_col_map[pool_metric],
            color="asset_tier",
            category_orders={"asset_tier": TIER_ORDER},
            color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
            title=f"System-Wide {pool_metric}",
            labels={
                "report_date": "Quarter",
                pool_col_map[pool_metric]: "$ Billions",
                "asset_tier": "Asset Tier",
            },
        )
        fig_ind_pool.update_layout(barmode="relative")
        st.plotly_chart(style_sla_chart(fig_ind_pool), use_container_width=True)

with st.expander(
    "📖 Industry & Peer-Tier Trends Glossary (Wall Street Macro Framework)",
    expanded=False,
):
    st.markdown(INDUSTRY_TRENDS_GLOSSARY_MD)
