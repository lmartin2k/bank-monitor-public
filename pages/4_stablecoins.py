"""Zone 1: Regulated USD Stablecoins & Bank-Issued Deposit Tokens."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path
from src.config.glossaries import STABLECOINS_DIRECTORY_MD
from src.data.db import run_query
from src.ui.charts import style_sla_chart
from src.ui.theme import (
    BLUE_GREY,
    CHARCOAL,
    ICON_CHAIN,
    ICON_DOLLAR,
    MED_DARK_BLUE,
    SLATE_BLUE,
    STEEL_BLUE,
    PASTEL_PRIMARY_PALETTE
)

DATA_DIR = Path("data")

RESERVES_PATH = DATA_DIR / "stablecoin_reserves.csv"

st.markdown(
    f'<div class="sla-section-title">{ICON_CHAIN}Regulated USD Stablecoins &amp; '
    f'{ICON_DOLLAR}Bank-Issued Deposit Tokens</div>',
    unsafe_allow_html=True,
)

st.markdown("---")
st.markdown("### Reserve Composition & Audit Tier (GENIUS Act Framework)")
st.caption(
    "Tracks 1:1 reserve backing (≤93-day U.S. T-Bills, ≤7-day Treasury repos, approved MMFs, and bank cash), "
    "custody partners, and PCAOB-registered accounting firm assurance tiers."
)

res_path = RESERVES_PATH
if not res_path.exists():
    st.info("Add `data/stablecoin_reserves.csv` to display reserve composition and audit tiers.")
else:
    res_df = pd.read_csv(res_path)
    res_df["Backing (%)"] = (res_df["reserves_b"] / res_df["supply_b"] * 100.0).round(2)

    disp = res_df[
        [
            "ticker",
            "issuer",
            "regulator",
            "as_of_date",
            "supply_b",
            "Backing (%)",
            "tbills_pct",
            "repo_pct",
            "mmf_pct",
            "cash_bank_pct",
            "custodian",
            "audit_firm",
            "assurance_tier",
            "genius_50b_audit_req",
        ]
    ].rename(
        columns={
            "ticker": "Token",
            "issuer": "Issuer",
            "regulator": "Primary Regulator",
            "as_of_date": "As-Of Date",
            "supply_b": "Supply ($B)",
            "tbills_pct": "T-Bills (%)",
            "repo_pct": "O/N Repo (%)",
            "mmf_pct": "MMFs (%)",
            "cash_bank_pct": "Bank Cash (%)",
            "custodian": "Reserve Custodian",
            "audit_firm": "Accounting Firm",
            "assurance_tier": "Assurance Tier",
            "genius_50b_audit_req": "Annual Audit (> $50B)",
        }
    )

    def _highlight_backing(val: float) -> str:
        if pd.isna(val):
            return ""
        if val < 100.0:
            return "background-color: rgba(220, 53, 69, 0.25); color: #ff6b6b; font-weight: 600;"
        return "background-color: rgba(40, 167, 69, 0.18); color: #51cf66;"

    fmt = {
        "Supply ($B)": "${:,.2f}B",
        "Backing (%)": "{:.2f}%",
        "T-Bills (%)": "{:.1f}%",
        "O/N Repo (%)": "{:.1f}%",
        "MMFs (%)": "{:.1f}%",
        "Bank Cash (%)": "{:.1f}%",
    }
    st.dataframe(
        disp.style.format(fmt, na_rep="—").map(_highlight_backing, subset=["Backing (%)"]),
        width="stretch",
        hide_index=True,
    )

    # Stacked horizontal bar chart of reserve mix
    mix_long = res_df.melt(
        id_vars=["ticker"],
        value_vars=["tbills_pct", "repo_pct", "mmf_pct", "cash_bank_pct"],
        var_name="Asset Class",
        value_name="Share (%)",
    )
    mix_long["Asset Class"] = mix_long["Asset Class"].map(
        {
            "tbills_pct": "U.S. T-Bills (≤93d)",
            "repo_pct": "Overnight Treasury Repo",
            "mmf_pct": "Govt Money Market Funds",
            "cash_bank_pct": "Bank Cash Deposits",
        }
    )
    fig_mix = px.bar(
        mix_long,
        x="Share (%)",
        y="ticker",
        color="Asset Class",
        orientation="h",
        barmode="stack",
        color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
        title="Reserve Asset Mix by Regulated Issuer (%)",
        labels={"ticker": "Token"},
    )
    fig_mix.update_xaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(style_sla_chart(fig_mix), width="stretch")

with st.expander("Issuing Banks, Trust Charters & Token Directory (Click to Expand)"):
    st.markdown(STABLECOINS_DIRECTORY_MD)

table_check = run_query(
    "SELECT name FROM sqlite_master WHERE type='table' AND name='stablecoin_metrics'"
)
if table_check.empty:
    st.info("No `stablecoin_metrics` table found yet. Run `2_build_database.py` to populate it.")
    st.stop()

st_df = run_query("SELECT * FROM stablecoin_metrics ORDER BY report_date ASC")
st_df["supply_billions"] = pd.to_numeric(st_df["circulating_balance"], errors="coerce") / 1e9

is_deposit_token = st_df["charter_type"].str.contains(
    "Deposit Token", case=False, na=False
) | st_df["symbol"].isin(["EREBOR", "ANCHORAGE", "CUSTODIA", "CUBI-CBIT", "JPMD", "CITI", "BNY"])

stablecoins_only = st_df[~is_deposit_token].copy()
deposit_tokens_only = st_df[is_deposit_token].copy()

bar_palette = [
    SLATE_BLUE, STEEL_BLUE, CHARCOAL, MED_DARK_BLUE,
    BLUE_GREY, "#5C85B5", "#37474F", "#607D8B",
]


def _render_token_section(df: pd.DataFrame, heading_html: str, chart_title: str, legend_lbl: str) -> None:
    st.markdown(heading_html, unsafe_allow_html=True)
    if df.empty:
        st.info("No records loaded yet for this category.")
        return

    latest_date = df["report_date"].max()
    latest = df[df["report_date"] == latest_date].copy()

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Circulating Supply ({latest_date})", f"${latest['circulating_balance'].sum() / 1e9:,.2f} B")
    c2.metric("Quarterly Gross Issuances", f"+${latest['gross_issuances_qoq'].sum() / 1e9:,.2f} B")
    c3.metric("Quarterly Gross Redemptions", f"-${latest['gross_redemptions_qoq'].sum() / 1e9:,.2f} B")

    fig = px.bar(
        df,
        x="report_date",
        y="supply_billions",
        color="symbol",
        color_discrete_sequence=bar_palette,
        title=chart_title,
        labels={"supply_billions": "Circulating Supply ($B)", "report_date": "Quarter", "symbol": legend_lbl},
    )
    st.plotly_chart(style_sla_chart(fig), use_container_width=True)

    disp = latest[[
        "symbol", "issuer", "charter_type", "regulator",
        "circulating_balance", "gross_issuances_qoq", "gross_redemptions_qoq",
        "balance_growth_qoq", "balance_growth_yoy",
    ]].copy()
    disp["Circulating ($B)"] = (disp["circulating_balance"] / 1e9).round(2)
    disp["Issued QoQ ($B)"] = (disp["gross_issuances_qoq"] / 1e9).round(2)
    disp["Redeemed QoQ ($B)"] = (disp["gross_redemptions_qoq"] / 1e9).round(2)
    disp["QoQ Growth (%)"] = (disp["balance_growth_qoq"] * 100).round(1)
    disp["YoY Growth (%)"] = (disp["balance_growth_yoy"] * 100).round(1)

    st.dataframe(
        disp[[
            "symbol", "issuer", "charter_type", "regulator",
            "Circulating ($B)", "Issued QoQ ($B)", "Redeemed QoQ ($B)",
            "QoQ Growth (%)", "YoY Growth (%)",
        ]],
        use_container_width=True,
        hide_index=True,
    )


_render_token_section(
    stablecoins_only,
    f"### {ICON_DOLLAR}1. Regulated Payment Stablecoins (Trust & Bank Issuers)",
    "Regulated Payment Stablecoins: Quarter-End Circulating Balance ($ Billions)",
    "Stablecoin",
)
st.divider()
_render_token_section(
    deposit_tokens_only,
    f"### {ICON_CHAIN}2. Bank-Issued Deposit Tokens & Digital-Rail Charters",
    "Bank Deposit Tokens & Digital-Rail Charters: Quarter-End Balance ($ Billions)",
    "Institution / Token",
)
