"""Zone 1: International Payments, Trade Finance & Correspondent Banking (v2)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config.glossaries import INTERNATIONAL_GLOSSARY_MD
from src.config.thresholds import (
    ASSET_TIER_LARGE_MIN_M,
    ASSET_TIER_MID_COMMUNITY_MIN_M,
    ASSET_TIER_REGIONAL_MIN_M,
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
from src.ui.theme import ICON_GLOBE, PASTEL_PRIMARY_PALETTE


def scale_dollar_series(
    df: pd.DataFrame, cols: list[str]
) -> tuple[pd.DataFrame, str, str, str]:
    """Scale a DataFrame whose columns are in $ Millions to $B, $M, or $K."""
    scaled = df.copy()
    max_val = scaled[cols].abs().max().max()
    if pd.isna(max_val) or max_val >= 1_000.0:
        scaled[cols] = scaled[cols] / 1_000.0
        return scaled, "$ Billions", "B", ",.1f"
    if max_val >= 1.0:
        return scaled, "$ Millions", "M", ",.1f"
    scaled[cols] = scaled[cols] * 1_000.0
    return scaled, "$ Thousands", "K", ",.0f"


st.markdown(
    f'<div class="sla-section-title">{ICON_GLOBE}International Payments, Trade Finance &amp; Correspondent Banking</div>',
    unsafe_allow_html=True,
)
st.caption(
    "Triangulates FFIEC Call Report data across 4 pillars: Trade Finance (Schedule RC-L), "
    "Cross-Border Corporate & Sovereign Lending (Schedule RC-C), Correspondent Nostro/Vostro & "
    "Foreign Offices (Schedules RC, RC-A, RC-E), and Annual Retail Remittances (Schedule RC-M)."
)

quarters = get_available_quarters()
avail_cols = get_metrics_columns()

t5_c1, t5_c2, t5_c3, t5_c4 = st.columns(4)
with t5_c1:
    t5_q = st.selectbox("Reporting Quarter", quarters, index=0, key="t5_q")
with t5_c2:
    t5_tier = st.selectbox("Asset Tier", ["All Tiers"] + TIER_ORDER, index=0, key="t5_tier")
with t5_c3:
    t5_min_intl_m = st.number_input(
        "Min Trade LC or Intl Exposure ($M)", min_value=0, value=10, step=10, key="t5_min"
    )
with t5_c4:
    t5_sort = st.selectbox(
        "Rank Banks By",
        [
            "Total Trade LCs ($M)",
            "Commercial LCs ($M)",
            "Foreign C&I + Govt Loans ($M)",
            "Foreign Office Deposits ($M)",
            "Vostro Deposits ($M)",
            "Annual Remittances ($M)",
            "Trade LC / Total Loans (%)",
        ],
        index=0,
        key="t5_sort",
    )

t5_sort_map = {
    "Total Trade LCs ($M)": '"Total Trade LCs ($M)" DESC',
    "Commercial LCs ($M)": '"Comm LCs ($M)" DESC',
    "Foreign C&I + Govt Loans ($M)": '"Intl Loans ($M)" DESC',
    "Foreign Office Deposits ($M)": '"Fgn Office Dep ($M)" DESC',
    "Vostro Deposits ($M)": '"Vostro Dep ($M)" DESC',
    "Annual Remittances ($M)": '"Remit Value ($M)" DESC',
    "Trade LC / Total Loans (%)": '"Trade LC / Loans (%)" DESC',
}

t5_tier_clause = ""
t5_params: list[object] = [t5_q, float(t5_min_intl_m) * 1000.0]
_i_tier_bounds = {
    TIER_LARGE: "m.total_assets >= 100000000.0",
    TIER_REGIONAL: "(m.total_assets >= 10000000.0 AND m.total_assets < 100000000.0)",
    TIER_MID_COMMUNITY: "(m.total_assets >= 1000000.0 AND m.total_assets < 10000000.0)",
    TIER_SMALL_COMMUNITY: "m.total_assets < 1000000.0",
}
if t5_tier != "All Tiers":
    if t5_tier in _i_tier_bounds:
        t5_tier_clause = f"AND {_i_tier_bounds[t5_tier]}"
    elif "asset_tier" in avail_cols:
        t5_tier_clause = "AND m.asset_tier = ?"
        t5_params.append(t5_tier)

w_tot_lc = safe_col_sql(avail_cols, "total_trade_lc", "COALESCE(m.total_trade_lc, 0)", "0")
w_intl_ln = safe_col_sql(avail_cols, "total_intl_loans", "COALESCE(m.total_intl_loans, 0)", "0")
w_fgn_dep = safe_col_sql(avail_cols, "fgn_office_deposits", "COALESCE(m.fgn_office_deposits, 0)", "0")
w_vostro = safe_col_sql(avail_cols, "total_vostro_deposits", "COALESCE(m.total_vostro_deposits, 0)", "0")
w_remit = safe_col_sql(avail_cols, "intl_remit_value_latest", "COALESCE(m.intl_remit_value_latest, 0)", "0")

t5_sql = f"""
    SELECT
        m.rssd_id AS "_rssd_id",
        b.cert_number AS "FDIC Cert",
        b.bank_name AS "Bank Name",
        b.state AS "State",
        ROUND(m.total_assets / 1000.0, 1) AS "Assets ($M)",
        {safe_col_sql(avail_cols, "comm_lc", "ROUND(m.comm_lc / 1000.0, 1)")} AS "Comm LCs ($M)",
        {safe_col_sql(avail_cols, "total_trade_lc", "ROUND(m.total_trade_lc / 1000.0, 1)")} AS "Total Trade LCs ($M)",
        {safe_col_sql(avail_cols, "trade_lc_to_loans", "ROUND(m.trade_lc_to_loans * 100, 2)")} AS "Trade LC / Loans (%)",
        {safe_col_sql(avail_cols, "total_intl_loans", "ROUND(m.total_intl_loans / 1000.0, 1)")} AS "Intl Loans ($M)",
        {safe_col_sql(avail_cols, "fgn_office_deposits", "ROUND(m.fgn_office_deposits / 1000.0, 1)")} AS "Fgn Office Dep ($M)",
        {safe_col_sql(avail_cols, "fgn_deposits_to_total", "ROUND(m.fgn_deposits_to_total * 100, 2)")} AS "Fgn Dep (%)",
        {safe_col_sql(avail_cols, "total_vostro_deposits", "ROUND(m.total_vostro_deposits / 1000.0, 1)")} AS "Vostro Dep ($M)",
        {safe_col_sql(avail_cols, "vostro_to_deposits", "ROUND(m.vostro_to_deposits * 100, 2)")} AS "Vostro (%)",
        {safe_col_sql(avail_cols, "due_from_fgn_banks", "ROUND(m.due_from_fgn_banks / 1000.0, 1)")} AS "Nostro ($M)",
        {safe_col_sql(avail_cols, "intl_remit_value_latest", "ROUND(m.intl_remit_value_latest / 1000.0, 1)")} AS "Remit Value ($M)",
        {safe_col_sql(avail_cols, "intl_remit_count_latest", "m.intl_remit_count_latest")} AS "Remit Count"
    FROM quarterly_metrics m
    JOIN banks b ON m.rssd_id = b.rssd_id
    WHERE m.report_date = ?
      AND ({w_tot_lc} + {w_intl_ln} + {w_fgn_dep} + {w_vostro} + {w_remit}) >= ?
      {t5_tier_clause}
    ORDER BY {t5_sort_map[t5_sort]}
    LIMIT 200
"""
intl_df = run_query(t5_sql, tuple(t5_params))

if intl_df.empty:
    st.info(
        "No institutions match the selected international activity filters. "
        "Ensure `2_build_database.py` has been updated with the 4 international pillars and re-run."
    )
else:
    t5_full = intl_df[[
        "Bank Name", "FDIC Cert", "State", "Assets ($M)",
        "Comm LCs ($M)", "Total Trade LCs ($M)", "Trade LC / Loans (%)", "Intl Loans ($M)",
        "Fgn Office Dep ($M)", "Fgn Dep (%)", "Vostro Dep ($M)", "Vostro (%)",
        "Nostro ($M)", "Remit Value ($M)", "Remit Count",
    ]].copy()

    intl_view_opts = [
        "All Columns (Scroll →)",
        "Trade Finance & Intl Loans",
        "Correspondent & Remittances",
    ]
    t5_col_view = st.segmented_control(
        "International Table Column Group",
        options=intl_view_opts,
        default=intl_view_opts[0],
        key="t5_col_group_view",
        label_visibility="collapsed",
    )
    if not t5_col_view:
        t5_col_view = intl_view_opts[0]

    t5_anchors = ["Bank Name", "FDIC Cert", "State", "Assets ($M)"]
    if t5_col_view == "Trade Finance & Intl Loans":
        t5_show_cols = t5_anchors + ["Comm LCs ($M)", "Total Trade LCs ($M)", "Trade LC / Loans (%)", "Intl Loans ($M)"]
    elif t5_col_view == "Correspondent & Remittances":
        t5_show_cols = t5_anchors + ["Fgn Office Dep ($M)", "Fgn Dep (%)", "Vostro Dep ($M)", "Vostro (%)", "Nostro ($M)", "Remit Value ($M)", "Remit Count"]
    else:
        t5_show_cols = list(t5_full.columns)

    t5_disp = t5_full[t5_show_cols].copy()
    t5_fmt = {
        "FDIC Cert": "{:.0f}",
        "Assets ($M)": "{:,.1f}",
        "Comm LCs ($M)": "{:,.1f}",
        "Total Trade LCs ($M)": "{:,.1f}",
        "Trade LC / Loans (%)": "{:,.2f}",
        "Intl Loans ($M)": "{:,.1f}",
        "Fgn Office Dep ($M)": "{:,.1f}",
        "Fgn Dep (%)": "{:,.2f}",
        "Vostro Dep ($M)": "{:,.1f}",
        "Vostro (%)": "{:,.2f}",
        "Nostro ($M)": "{:,.1f}",
        "Remit Value ($M)": "{:,.1f}",
        "Remit Count": "{:,.0f}",
    }
    st.dataframe(
        t5_disp.style.format({k: v for k, v in t5_fmt.items() if k in t5_disp.columns}, na_rep="—"),
        width="stretch",
        height=440,
        hide_index=True,
        column_config={
            "Bank Name": st.column_config.TextColumn(
                "Bank Name", pinned=True, width="medium",
                help="Pinned on the left while scrolling horizontally across international pillars.",
            ),
        },
    )
    st.caption(
        "Tip: `Bank Name` stays frozen on the left when scrolling horizontally (two-finger swipe, Shift + mouse wheel, "
        "arrow keys, or click ⛶ top-right for fullscreen). Use the Column Group tabs above to inspect Trade vs. Correspondent columns."
    )
    st.download_button(
        label="Download International & Trade Finance Screener (All Columns CSV)",
        data=t5_full.to_csv(index=False).encode("utf-8"),
        file_name=f"international_trade_screener_{t5_q}.csv",
        mime="text/csv",
    )

    sc_df = intl_df.copy()
    sc_df["Cross-Border Funding (%)"] = sc_df["Fgn Dep (%)"].fillna(0) + sc_df["Vostro (%)"].fillna(0)
    sc_df = sc_df[
        (sc_df["Trade LC / Loans (%)"].fillna(0) > 0) | (sc_df["Cross-Border Funding (%)"] > 0)
    ]

    tier_buckets = [
        ("Large / G-SIB Banks (≥ $100B)", sc_df[sc_df["Assets ($M)"] >= ASSET_TIER_LARGE_MIN_M].head(50), PASTEL_PRIMARY_PALETTE[0]),
        ("Regional Banks ($10B – $100B)", sc_df[(sc_df["Assets ($M)"] >= ASSET_TIER_REGIONAL_MIN_M) & (sc_df["Assets ($M)"] < ASSET_TIER_LARGE_MIN_M)].head(50), PASTEL_PRIMARY_PALETTE[3]),
        ("Mid-Community Banks ($1B – $10B)", sc_df[(sc_df["Assets ($M)"] >= ASSET_TIER_MID_COMMUNITY_MIN_M) & (sc_df["Assets ($M)"] < ASSET_TIER_REGIONAL_MIN_M)].head(50), PASTEL_PRIMARY_PALETTE[2]),
        ("Small Community Banks (< $1B)", sc_df[sc_df["Assets ($M)"] < ASSET_TIER_MID_COMMUNITY_MIN_M].head(50), PASTEL_PRIMARY_PALETTE[1]),
    ]

    st.markdown("### Trade Finance Specialists vs. Cross-Border Clearing Hubs by Asset Tier")
    for tier_title, tier_df, tier_color in tier_buckets:
        if tier_df.empty:
            st.info(f"**{tier_title}:** No banks match the current international filters.")
        else:
            fig_tier_sc = px.scatter(
                tier_df,
                x="Trade LC / Loans (%)",
                y="Cross-Border Funding (%)",
                size="Assets ($M)",
                hover_name="Bank Name",
                hover_data={
                    "Assets ($M)": ":,.1f",
                    "Comm LCs ($M)": ":,.1f",
                    "Intl Loans ($M)": ":,.1f",
                    "Remit Value ($M)": ":,.1f",
                },
                color_discrete_sequence=[tier_color],
                title=f"{tier_title} — Trade LC Intensity vs. Cross-Border Funding (%)",
            )
            st.plotly_chart(style_sla_chart(fig_tier_sc), width="stretch")

    st.markdown("---")
    intl_df["_label"] = (
        intl_df["Bank Name"]
        + " ("
        + intl_df["State"].fillna("")
        + " - Cert #"
        + intl_df["FDIC Cert"].apply(lambda x: str(int(x)) if pd.notna(x) else "N/A")
        + ")"
    )
    t5_sel = st.selectbox(
        "12-Quarter International Drilldown — Select Bank",
        intl_df["_label"].tolist(),
        key="t5_bank",
    )
    t5_rssd = int(intl_df.loc[intl_df["_label"] == t5_sel, "_rssd_id"].iloc[0])

    t5_hist = run_query(
        f"""
        SELECT report_date,
               {safe_col_sql(avail_cols, "comm_lc", "comm_lc / 1000.0")} AS comm_lc_m,
               {safe_col_sql(avail_cols, "fin_standby_lc", "fin_standby_lc / 1000.0")} AS fin_lc_m,
               {safe_col_sql(avail_cols, "perf_standby_lc", "perf_standby_lc / 1000.0")} AS perf_lc_m,
               {safe_col_sql(avail_cols, "ci_loans_non_us", "ci_loans_non_us / 1000.0")} AS ci_non_us_m,
               {safe_col_sql(avail_cols, "loans_fgn_govt", "loans_fgn_govt / 1000.0")} AS fgn_govt_m,
               {safe_col_sql(avail_cols, "fgn_office_deposits", "fgn_office_deposits / 1000.0")} AS fgn_dep_m,
               {safe_col_sql(avail_cols, "total_vostro_deposits", "total_vostro_deposits / 1000.0")} AS vostro_m,
               {safe_col_sql(avail_cols, "due_from_fgn_banks", "due_from_fgn_banks / 1000.0")} AS nostro_m
        FROM quarterly_metrics
        WHERE rssd_id = ?
        ORDER BY report_date ASC
        """,
        (t5_rssd,),
    )

    if not t5_hist.empty:
        for col in t5_hist.columns:
            if col != "report_date":
                t5_hist[col] = pd.to_numeric(t5_hist[col], errors="coerce").astype("float64")

        d1, d2 = st.columns(2)
        with d1:
            trade_cols = [
                "comm_lc_m",
                "fin_lc_m",
                "perf_lc_m",
                "ci_non_us_m",
                "fgn_govt_m",
            ]
            trade_df, t_title, t_sfx, t_fmt = scale_dollar_series(t5_hist, trade_cols)
            trade_rename = {
                "comm_lc_m": f"Commercial LCs (${t_sfx})",
                "fin_lc_m": f"Financial Standby LCs (${t_sfx})",
                "perf_lc_m": f"Performance Standby LCs (${t_sfx})",
                "ci_non_us_m": f"Non-US C&I Loans (${t_sfx})",
                "fgn_govt_m": f"Foreign Govt Loans (${t_sfx})",
            }
            trade_plot = trade_df[["report_date", *trade_cols]].rename(columns=trade_rename)
            fig_trade = px.line(
                trade_plot,
                x="report_date",
                y=list(trade_rename.values()),
                markers=True,
                color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
                title=f"Trade Finance & Cross-Border Lending ({t_title})",
                labels={"value": t_title, "report_date": "Quarter", "variable": "Metric"},
            )
            fig_trade.update_traces(line=dict(width=3), marker=dict(size=7))
            fig_trade.update_yaxes(
                title_text=t_title,
                tickprefix="$",
                ticksuffix=t_sfx,
                tickformat=t_fmt,
            )
            st.plotly_chart(style_sla_chart(fig_trade), width="stretch")

        with d2:
            corr_cols = ["fgn_dep_m", "vostro_m", "nostro_m"]
            corr_df, c_title, c_sfx, c_fmt = scale_dollar_series(t5_hist, corr_cols)
            corr_rename = {
                "fgn_dep_m": f"Foreign Office Deposits (${c_sfx})",
                "vostro_m": f"Vostro Deposits (Fgn Banks & Govts, ${c_sfx})",
                "nostro_m": f"Nostro (Due From Fgn Banks, ${c_sfx})",
            }
            corr_plot = corr_df[["report_date", *corr_cols]].rename(columns=corr_rename)
            fig_corr = px.line(
                corr_plot,
                x="report_date",
                y=list(corr_rename.values()),
                markers=True,
                color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
                title=f"Correspondent Banking & Foreign Deposits ({c_title})",
                labels={"value": c_title, "report_date": "Quarter", "variable": "Metric"},
            )
            fig_corr.update_traces(line=dict(width=3), marker=dict(size=7))
            fig_corr.update_yaxes(
                title_text=c_title,
                tickprefix="$",
                ticksuffix=c_sfx,
                tickformat=c_fmt,
            )
            st.plotly_chart(style_sla_chart(fig_corr), width="stretch")

with st.expander("📖 International & Trade Finance Glossary (4 Call Report Pillars)", expanded=False):
    st.markdown(INTERNATIONAL_GLOSSARY_MD)
