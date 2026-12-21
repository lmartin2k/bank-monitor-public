"""Zone 3: Unified Institution Dossier (Parent BHC LFI & Bank Subsidiary 12Q — Public Edition).

Public Repository Edition (`bank-monitor-public`):
  - Indexes every Bank Holding Company (FR Y-9C / FR Y-9LP) and every FDIC-insured
    Bank Subsidiary (Call Reports), resolving single-bank, multi-bank, and independent
    charter corporate structures using `public_monitor.db`.
  - Contains ZERO proprietary scoring columns (100% public FFIEC Call Report, FR Y-9C/Y-9LP,
    FDIC BankFind, and OCC/FDIC/FRB/State enforcement metadata).
  - Includes v7 Option A Institutional Tear Sheet & CAMELS alignment:
      * Subtab 1 features the Charcoal Entity Ribbon, 6-card public KPI strip, live
        12-row Peer-Percentile Scorecard (P0-P100 ProgressColumn vs. asset tier median),
        12Q Risk & Capital + Margin & Profitability charts, and Active Orders summary.
      * Exact C -> A -> M -> E -> L -> S subtab order with Efficiency/Op. Leverage in M
        and NDFI Funded vs. Unused Commitments in L.
  - Preserves all core public capabilities:
      1. Clean `st.session_state` entity selector + entity-scoped widget keys so tables
         and multi-bank pickers redraw immediately on institution switch.
      2. July 1, 2026 Community Bank Leverage Ratio (CBLR 8%) final rule detection,
         bps cushion, 4-quarter grace period floor (7.0%, max 8 of prior 20 quarters),
         and adaptive Capital Adequacy rendering.
      3. Federal Reserve Large Financial Institution (LFI) Rating System subtabs for
         Parent Holding Companies (Capital Planning & Positions, Liquidity Risk &
         FR Y-9LP Double Leverage, Governance & Controls + Open FRB Orders).
      4. Latest-per-bank Subsidiary Roster (with live Open Orders), latest overlapping
         Parent-to-Subsidiary Bridge quarter, and Management & Consent Orders subtab
         (Subtab 7) with clickable regulator `LinkColumn` URLs (zero local PDFs).
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config.chart_notes import CHART_NOTES
from src.config.thresholds import (
    ACL_NPL_FULL_COVERAGE,
    BASEL_CET1_BUFFER,
    BASEL_TOTAL_RBC_WELL_CAP,
    CD_CAP_GUIDANCE,
    CRE_3YR_GROWTH_GUIDANCE,
    CRE_CAP_GUIDANCE,
    CRE_CAP_WATCH,
    DOUBLE_LEVERAGE_SEVERE,
    DOUBLE_LEVERAGE_WATCH,
    EFFICIENCY_STRONG,
    EFFICIENCY_WEAK,
    FHLB_ASSETS_WATCH,
    LIQUID_ASSETS_THIN,
    LTD_LOANED_UP,
    LTD_STRETCH,
    NCO_RATE_ELEVATED,
    NDFI_CAP_CONCENTRATION,
    NIB_CORE_BENCHMARK,
    NPA_TO_ASSETS_SEVERE,
    NPA_TO_ASSETS_WATCH,
    PARENT_CASH_RUNWAY_SEVERE,
    PARENT_CASH_RUNWAY_WATCH,
    PCA_T1_LEV_UNDERCAP,
    PCA_T1_LEV_WELL_CAP,
    PPNR_STRONG,
    RES_DURATION_WATCH,
    ROA_BREAKEVEN,
    ROA_STRONG,
    ROTCE_HURDLE,
    ROTCE_STRONG,
    TEXAS_RATIO_SEVERE,
    TEXAS_RATIO_WATCH,
    UNINSURED_DEP_SEVERE,
    UNRL_GL_CET1_FULL_EROSION,
    UNRL_GL_CET1_SEVERE,
    UNRL_GL_CET1_WATCH,
)
from src.data.db import get_metrics_columns, run_query, safe_col_sql
from src.ui.charts import plot_box, plot_multi_box, style_sla_chart
from src.ui.theme import (
    BORDER_GREY,
    CHARCOAL,
    ICON_BANK,
    ICON_GEAR,
    ICON_LAYERS,
    PASTEL_PRIMARY_PALETTE,
    SLATE_BLUE,
)

# Joint OCC / FRB / FDIC Final Rule (Effective July 1, 2026)
CBLR_RULE_EFFECTIVE_DATE = "2026-07-01"
CBLR_MIN_POST_JULY_2026 = 8.0   # Lowered from 9.0% to > 8.0% effective July 1, 2026
CBLR_MIN_PRE_JULY_2026 = 9.0    # Prior > 9.0% threshold
CBLR_GRACE_FLOOR = 7.0          # 4-quarter grace period floor (max 8 of prior 20 quarters)

st.markdown(
    f'<div class="sla-section-title">{ICON_GEAR}Institution Dossier — '
    "Parent Holding Company (FR Y-9C / Y-9LP — LFI) &amp; Bank Subsidiary 12Q</div>",
    unsafe_allow_html=True,
)

avail_cols = get_metrics_columns()
existing_tables = set(
    run_query("SELECT name FROM sqlite_master WHERE type='table'")["name"].tolist()
)
banks_cols: set[str] = (
    set(run_query("PRAGMA table_info(banks)")["name"].tolist())
    if "banks" in existing_tables
    else set()
)
has_bhc_master = "holding_companies" in existing_tables
has_bhc_metrics = "bhc_quarterly_metrics" in existing_tables
has_enforcement = "enforcement_actions" in existing_tables
bhc_cols: set[str] = (
    set(run_query("PRAGMA table_info(bhc_quarterly_metrics)")["name"].tolist())
    if has_bhc_metrics
    else set()
)
ea_cols: set[str] = (
    set(run_query("PRAGMA table_info(enforcement_actions)")["name"].tolist())
    if has_enforcement
    else set()
)


def resolve_supervisor(charter_class: object, explicit_reg: object = None) -> tuple[str, str]:
    """Returns (primary_federal_regulator, charter_description) from FFIEC BKCLASS."""
    if pd.notna(explicit_reg) and str(explicit_reg).strip():
        reg = str(explicit_reg).strip().upper()
    else:
        bk = str(charter_class or "").strip().upper()
        reg = {"N": "OCC", "SB": "OCC", "SM": "FRB", "NM": "FDIC", "OI": "FDIC"}.get(bk, "FDIC")

    desc_map = {
        "N": "National Bank (OCC)",
        "SB": "Federal Savings Assn. (OCC)",
        "SM": "State Member Bank (FRB + State)",
        "NM": "State Non-Member Bank (FDIC + State)",
        "OI": "Insured State Branch (FDIC + State)",
    }
    bk_clean = str(charter_class or "").strip().upper()
    return reg, desc_map.get(bk_clean, f"{reg} Supervised")


def classify_bank_capital(latest_row: pd.Series) -> dict[str, object]:
    """Evaluates July 1, 2026 CBLR (8%) vs. Standardized Basel III capital framework."""
    explicit_cblr = latest_row.get("is_cblr_bank")
    assets_m = latest_row.get("assets_m")
    lev = latest_row.get("leverage_pct")
    cet1 = latest_row.get("cet1_pct")
    trbc = latest_row.get("total_rbc_pct")
    rdate = str(latest_row.get("report_date") or "")

    if pd.notna(explicit_cblr):
        is_cblr = bool(int(explicit_cblr))
    else:
        is_cblr = (
            pd.notna(lev)
            and pd.isna(cet1)
            and pd.isna(trbc)
            and (pd.isna(assets_m) or assets_m < 10_000.0)
        )

    if is_cblr:
        floor_pct = CBLR_MIN_POST_JULY_2026 if rdate >= CBLR_RULE_EFFECTIVE_DATE else CBLR_MIN_PRE_JULY_2026
        buf_bps = (lev - floor_pct) * 100.0 if pd.notna(lev) else float("nan")
        if pd.isna(lev):
            pca = "Unreported"
        elif lev > floor_pct:
            pca = f"Well Capitalized (CBLR {floor_pct:.0f}%)"
        elif lev > CBLR_GRACE_FLOOR:
            pca = f"CBLR Grace Period ({CBLR_GRACE_FLOOR:.0f}%–{floor_pct:.0f}%)"
        else:
            pca = f"Below CBLR Floor (<{CBLR_GRACE_FLOOR:.0f}%)"
        return {
            "is_cblr": True,
            "floor_pct": floor_pct,
            "framework": f"CBLR ({floor_pct:.0f}%)",
            "pca_status": pca,
            "buffer_bps": buf_bps,
        }

    well_cap = (
        (pd.notna(cet1) and cet1 >= 6.5)
        and (pd.isna(trbc) or trbc >= 10.0)
        and (pd.notna(lev) and lev >= 5.0)
    )
    adeq_cap = (
        (pd.notna(cet1) and cet1 >= 4.5)
        and (pd.isna(trbc) or trbc >= 8.0)
        and (pd.notna(lev) and lev >= 4.0)
    )
    pca = "Well Capitalized" if well_cap else ("Adequately Capitalized" if adeq_cap else "Undercapitalized")
    return {
        "is_cblr": False,
        "floor_pct": 5.0,
        "framework": "Standardized (Basel III)",
        "pca_status": pca,
        "buffer_bps": float("nan"),
    }


def fetch_enforcement_orders(
    *,
    entity_level: str,
    cert_num: int | None = None,
    rssd_id: int | None = None,
) -> pd.DataFrame:
    """
    Queries formal enforcement actions strictly by legal tier:
      - entity_level == 'BHC'  -> FRB holding-company orders (LFI Pillar 3)
      - entity_level == 'Bank' -> OCC / FDIC / FRB / State bank-subsidiary orders (CAMELS M)
    Excludes separate 'Termination' helper rows so each order appears once with its current status.
    """
    if not has_enforcement:
        return pd.DataFrame()

    clauses = ["UPPER(COALESCE(entity_level, 'Bank')) = ?"]
    params: list[object] = [entity_level.upper()]

    if "record_role" in ea_cols:
        clauses.append("COALESCE(record_role, 'Primary') != 'Termination'")

    if entity_level.upper() == "BHC":
        if rssd_id is None or rssd_id <= 0:
            return pd.DataFrame()
        clauses.append("rssd_id = ?")
        params.append(int(rssd_id))
    else:
        sub_match = []
        if cert_num is not None and cert_num > 0:
            sub_match.append("cert_number = ?")
            params.append(int(cert_num))
        if rssd_id is not None and rssd_id > 0:
            sub_match.append("rssd_id = ?")
            params.append(int(rssd_id))
        if not sub_match:
            return pd.DataFrame()
        clauses.append(f"({' OR '.join(sub_match)})")

    theme_expr = (
        "COALESCE(NULLIF(thematic_summary, ''), summary)"
        if "thematic_summary" in ea_cols
        else "summary"
    )
    order_name_expr = (
        "CASE WHEN docket_number IS NOT NULL AND docket_number != '' "
        "THEN action_type || ' (' || docket_number || ')' ELSE action_type END"
    )

    return run_query(
        f"""
        SELECT status AS "Status",
               regulator AS "Agency",
               {order_name_expr} AS "Consent Order",
               issue_date AS "Issue Date",
               COALESCE(termination_date, 'Active / Open') AS "Termination Date",
               {theme_expr} AS "Thematic Summary",
               source_url AS "Order Link"
        FROM enforcement_actions
        WHERE {" AND ".join(clauses)}
        ORDER BY CASE WHEN UPPER(status) = 'OPEN' THEN 0 ELSE 1 END, issue_date DESC
        """,
        tuple(params),
    )


def render_enforcement_table(df: pd.DataFrame, key_prefix: str) -> None:
    """Renders a clean enforcement table with Open-Only toggle and clickable agency LinkColumn."""
    only_open = st.toggle("Show Open Orders Only", value=False, key=f"{key_prefix}_open_only")
    view = df[df["Status"].str.upper() == "OPEN"].copy() if only_open else df.copy()
    if view.empty:
        st.info("No open enforcement orders match the current filter.")
        return

    st.dataframe(
        view,
        key=f"{key_prefix}_tbl_{'open' if only_open else 'all'}",
        width="stretch",
        hide_index=True,
        column_config={
            "Order Link": st.column_config.LinkColumn(
                "Order Link",
                display_text="View Order ↗",
                help="Opens the official enforcement order hosted on the regulator's website.",
            ),
            "Thematic Summary": st.column_config.TextColumn(
                "Thematic Summary",
                width="large",
            ),
        },
    )


# ==========================================
# SINGLE UNIFIED ENTITY SEARCH (BHCs + BANKS)
# ==========================================
bk_col_sql = safe_col_sql(banks_cols, "charter_class", "charter_class", "NULL")
reg_col_sql = safe_col_sql(banks_cols, "primary_federal_regulator", "primary_federal_regulator", "NULL")

banks_list = run_query(
    f"SELECT rssd_id, parent_rssd_id, bank_name, street_address, state, "
    f"zip_code, cert_number, {bk_col_sql} AS charter_class, {reg_col_sql} AS primary_federal_regulator, "
    f"bank_name || ' (' || COALESCE(state, '') || ' - Cert #' || "
    f"COALESCE(CAST(CAST(cert_number AS INTEGER) AS TEXT), 'N/A') || ')' AS label "
    f"FROM banks ORDER BY bank_name"
)
banks_list["rssd_id"] = pd.to_numeric(banks_list["rssd_id"], errors="coerce")
banks_list["parent_rssd_id"] = pd.to_numeric(banks_list["parent_rssd_id"], errors="coerce")

bhc_records: dict[int, dict[str, object]] = {}
if has_bhc_master:
    hc_df = run_query(
        "SELECT parent_rssd_id, bhc_name, bhc_state, ticker, lei, sec_cik, permco "
        "FROM holding_companies"
    )
    hc_df["parent_rssd_id"] = pd.to_numeric(hc_df["parent_rssd_id"], errors="coerce")
    for _, row in hc_df.dropna(subset=["parent_rssd_id"]).iterrows():
        pid = int(row["parent_rssd_id"])
        if pid > 0:
            bhc_records[pid] = {
                "parent_rssd_id": pid,
                "bhc_name": str(row["bhc_name"]).strip() if pd.notna(row["bhc_name"]) else None,
                "ticker": str(row["ticker"]).strip() if pd.notna(row["ticker"]) else None,
                "lei": row["lei"],
                "sec_cik": row["sec_cik"],
                "permco": row["permco"],
            }

if has_bhc_metrics:
    bm_ids = run_query("SELECT DISTINCT parent_rssd_id FROM bhc_quarterly_metrics")
    bm_ids["parent_rssd_id"] = pd.to_numeric(bm_ids["parent_rssd_id"], errors="coerce")
    for pid_raw in bm_ids["parent_rssd_id"].dropna():
        pid = int(pid_raw)
        if pid > 0 and pid not in bhc_records:
            bhc_records[pid] = {
                "parent_rssd_id": pid,
                "bhc_name": None,
                "ticker": None,
                "lei": None,
                "sec_cik": None,
                "permco": None,
            }

for pid_raw in banks_list["parent_rssd_id"].dropna().unique():
    pid = int(pid_raw)
    if pid > 0 and pid not in bhc_records:
        bhc_records[pid] = {
            "parent_rssd_id": pid,
            "bhc_name": None,
            "ticker": None,
            "lei": None,
            "sec_cik": None,
            "permco": None,
        }

entity_lookup: dict[str, tuple[str, int | None, int | None]] = {}
bhc_sorted = sorted(
    bhc_records.values(),
    key=lambda r: (r["bhc_name"] is None, str(r["bhc_name"] or f"RSSD {r['parent_rssd_id']}")),
)
for rec in bhc_sorted:
    pid = int(rec["parent_rssd_id"])
    name = rec["bhc_name"] or f"Parent BHC #{pid}"
    tkr_str = f" [{rec['ticker']}]" if rec["ticker"] else ""
    lbl = f"🏢 BHC  | {name}{tkr_str} (RSSD #{pid})"
    entity_lookup[lbl] = ("BHC", pid, None)

for _, row in banks_list.iterrows():
    rid = int(row["rssd_id"])
    pid = (
        int(row["parent_rssd_id"])
        if pd.notna(row["parent_rssd_id"]) and row["parent_rssd_id"] > 0
        else None
    )
    lbl = f"🏦 Bank | {row['label']}"
    entity_lookup[lbl] = ("BANK", pid, rid)

all_labels = list(entity_lookup.keys())
if not all_labels:
    st.error("No institutions found in `public_monitor.db`.")
    st.stop()

col_s1, col_s2 = st.columns([3.2, 1.0], vertical_alignment="bottom")
with col_s2:
    filter_type = st.selectbox(
        "Filter Search List",
        ["All (BHCs & Banks)", "Holding Companies Only", "Bank Subsidiaries Only"],
        index=0,
        key="dossier_list_filter",
    )

if filter_type == "Holding Companies Only":
    visible_labels = [k for k in all_labels if k.startswith("🏢")]
elif filter_type == "Bank Subsidiaries Only":
    visible_labels = [k for k in all_labels if k.startswith("🏦")]
else:
    visible_labels = all_labels

if not visible_labels:
    visible_labels = all_labels

# Keep session_state cleanly aligned with visible_labels without fighting `index=`
if (
    "dossier_unified_select" not in st.session_state
    or st.session_state["dossier_unified_select"] not in visible_labels
):
    saved_entity = st.session_state.get("dossier_selected_entity")
    st.session_state["dossier_unified_select"] = (
        saved_entity if saved_entity in visible_labels else visible_labels[0]
    )

with col_s1:
    chosen_entity = st.selectbox(
        "Search Institution (Type BHC Name, Ticker, Bank Name, or FDIC Cert #)",
        options=visible_labels,
        key="dossier_unified_select",
    )
st.session_state["dossier_selected_entity"] = chosen_entity

entity_type, selected_parent_rssd, selected_bank_rssd = entity_lookup[chosen_entity]

if selected_parent_rssd:
    family_banks = banks_list[banks_list["parent_rssd_id"] == selected_parent_rssd].copy()
    is_multibank = len(family_banks) > 1
    bhc_rec = bhc_records.get(selected_parent_rssd, {})
    bhc_name = str(bhc_rec.get("bhc_name") or f"Parent BHC (RSSD #{selected_parent_rssd})")
    if selected_bank_rssd is None and not family_banks.empty:
        selected_bank_rssd = int(family_banks.iloc[0]["rssd_id"])
else:
    family_banks = banks_list[banks_list["rssd_id"] == selected_bank_rssd].copy()
    is_multibank = False
    bhc_rec = {}
    bhc_name = None

if selected_parent_rssd:
    if len(family_banks) == 0:
        struct_badge = "Holding Company (No Active FDIC Bank Subsidiary in `banks`)"
    elif is_multibank:
        struct_badge = f"Multi-Bank Holding Company ({len(family_banks)} FDIC Subsidiaries)"
    else:
        struct_badge = "Single-Bank Holding Company (1 FDIC Subsidiary)"

    meta_bits = [f"**Parent BHC:** {bhc_name} (RSSD #{selected_parent_rssd})"]
    if bhc_rec.get("ticker"):
        meta_bits.append(f"**Ticker:** `{bhc_rec['ticker']}`")
    if pd.notna(bhc_rec.get("sec_cik")):
        meta_bits.append(f"**SEC CIK:** `{bhc_rec['sec_cik']}`")
    if pd.notna(bhc_rec.get("lei")):
        meta_bits.append(f"**LEI:** `{bhc_rec['lei']}`")
    meta_bits.append(f"**Structure:** {struct_badge}")
    st.info(" &nbsp;|&nbsp; ".join(meta_bits))

    # One-click bidirectional navigation between Parent BHC and linked Bank Subsidiaries
    if entity_type == "BANK":
        bhc_target_lbl = next(
            (k for k, (et, pid_k, _) in entity_lookup.items() if et == "BHC" and pid_k == selected_parent_rssd),
            None,
        )
        if bhc_target_lbl:
            nav_c1, nav_c2 = st.columns([3.0, 1.4], vertical_alignment="center")
            with nav_c1:
                st.caption(
                    f"Viewing subsidiary bank charter under **{bhc_name}** (RSSD #{selected_parent_rssd}). "
                    "Both Parent BHC (FR Y-9C / Y-9LP & FRB Orders) and Bank 12Q tabs are loaded below."
                )
            with nav_c2:
                if st.button(f"🏢 Focus Parent BHC: {bhc_name[:26]}", key=f"pub_jump_bhc_{selected_parent_rssd}_{selected_bank_rssd}", width="stretch"):
                    st.session_state["dossier_selected_entity"] = bhc_target_lbl
                    st.session_state["dossier_unified_select"] = bhc_target_lbl
                    st.rerun()
    elif entity_type == "BHC" and not family_banks.empty:
        sub_jump_map = {}
        for _, frow in family_banks.iterrows():
            f_rid = int(frow["rssd_id"])
            b_lbl = next(
                (k for k, (et, _, rid_k) in entity_lookup.items() if et == "BANK" and rid_k == f_rid),
                None,
            )
            if b_lbl:
                sub_jump_map[f"{frow['bank_name']} (Cert #{int(float(frow['cert_number'])) if pd.notna(frow['cert_number']) else 'N/A'})"] = b_lbl
        if sub_jump_map:
            jc1, jc2 = st.columns([2.8, 1.2], vertical_alignment="bottom")
            with jc1:
                chosen_jump = st.selectbox(
                    "Quick-Jump to Linked Bank Subsidiary Dossier",
                    list(sub_jump_map.keys()),
                    key=f"pub_quick_jump_sub_{selected_parent_rssd}",
                )
            with jc2:
                if st.button("🏦 Open Bank Dossier", key=f"pub_btn_jump_sub_{selected_parent_rssd}", width="stretch"):
                    target_b = sub_jump_map[chosen_jump]
                    st.session_state["dossier_selected_entity"] = target_b
                    st.session_state["dossier_unified_select"] = target_b
                    st.rerun()
else:
    linked_total = int((banks_list["parent_rssd_id"].fillna(0) > 0).sum())
    if linked_total == 0:
        st.warning(
            "**BHC Linkage Notice:** `banks.parent_rssd_id` is currently unpopulated (0 linked charters in DB). "
            "Run `fix_bank_bhc_links.py` on `public_monitor.db` to restore Parent BHC ↔ Bank Subsidiary links."
        )
    else:
        st.info(
            "**Independent Depository Institution** — No Top-Tier Bank Holding Company. "
            "All capital, liquidity, and earnings reside at the bank charter level."
        )

show_notes = st.toggle(
    "Show 'What This Unlocks' Chart Insights", value=True, key="t2_show_notes"
)


def fmt_pct(val: float, decimals: int = 1) -> str:
    return f"{val:.{decimals}f}%" if pd.notna(val) else "N/A"


def metric_status(val: float, watch_fn, severe_fn) -> tuple[str, str]:
    if pd.isna(val):
        return "Not Reported", "off"
    if severe_fn(val):
        return "Severe Threshold", "inverse"
    if watch_fn(val):
        return "Watch Threshold", "inverse"
    return "Within Benchmark", "normal"


# ==========================================
# TOP-LEVEL DOSSIER TABS (ADAPTIVE TO STRUCTURE)
# ==========================================
if selected_parent_rssd:
    if entity_type == "BANK":
        tab_bank, tab_bhc, tab_bridge = st.tabs([
            f"🏦 1. Bank Subsidiary 12Q ({len(family_banks)} Charter{'s' if len(family_banks) != 1 else ''})",
            "🏢 2. Parent Holding Company (FR Y-9C / Y-9LP — LFI)",
            "🔗 3. Parent-to-Subsidiary Bridge",
        ])
    else:
        tab_bhc, tab_bridge, tab_bank = st.tabs([
            "🏢 1. Parent Holding Company (FR Y-9C / Y-9LP — LFI)",
            "🔗 2. Parent-to-Subsidiary Bridge",
            f"🏦 3. Bank Subsidiary 12Q ({len(family_banks)} Charter{'s' if len(family_banks) != 1 else ''})",
        ])
else:
    (tab_bank,) = st.tabs(["🏦 Bank 12-Quarter CAMELS Trajectory"])
    tab_bhc = None
    tab_bridge = None

# ==========================================
# TAB A: PARENT HOLDING COMPANY (FED LFI RATING SYSTEM ALIGNMENT)
# ==========================================
if tab_bhc is not None:
    with tab_bhc:
        st.markdown(
            f"### {ICON_BANK}Holding Company Profile — Fed LFI Rating System Framework",
            unsafe_allow_html=True,
        )
        st.caption(
            "Structured around the Federal Reserve's Large Financial Institution (LFI) Rating System "
            "(1. Capital Planning & Positions, 2. Liquidity Risk Management & Positions, 3. Governance & Controls). "
            "Under the FRB's finalized Nov. 2025 LFI revisions, a firm remains 'well managed' with at most one "
            "Deficient-1 component rating, while any Deficient-2 rating disqualifies 'well managed' status."
        )

        bhc_hist = (
            run_query(
                f"""
                SELECT report_date,
                       total_assets / 1000.0 AS assets_m,
                       total_liabilities / 1000.0 AS liabilities_m,
                       total_equity / 1000.0 AS equity_m,
                       total_deposits / 1000.0 AS deposits_m,
                       total_loans / 1000.0 AS loans_m,
                       cet1_ratio * 100 AS cet1_pct,
                       tier1_leverage_ratio * 100 AS leverage_pct,
                       texas_ratio * 100 AS texas_pct,
                       npa_to_assets * 100 AS npa_pct,
                       cre_to_tier1_plus_acl * 100 AS cre_pct,
                       unrealized_gl_to_cet1 * 100 AS unrl_gl_cet1_pct,
                       roa * 100 AS roa_pct,
                       {safe_col_sql(bhc_cols, "efficiency_ratio", "efficiency_ratio * 100")} AS efficiency_pct,
                       {safe_col_sql(bhc_cols, "double_leverage_ratio", "double_leverage_ratio * 100")} AS double_lev_pct,
                       {safe_col_sql(bhc_cols, "parent_debt_to_equity", "parent_debt_to_equity * 100")} AS parent_dte_pct,
                       {safe_col_sql(bhc_cols, "parent_cash_runway_yrs", "parent_cash_runway_yrs")} AS cash_runway_yrs,
                       {safe_col_sql(bhc_cols, "sub_dividend_reliance", "sub_dividend_reliance * 100")} AS div_reliance_pct,
                       {safe_col_sql(bhc_cols, "bhc_adj_tce_ratio", "bhc_adj_tce_ratio * 100")} AS bhc_adj_tce_pct,
                       {safe_col_sql(bhc_cols, "parent_cash", "parent_cash / 1000.0")} AS parent_cash_m
                FROM bhc_quarterly_metrics
                WHERE parent_rssd_id = ?
                ORDER BY report_date ASC
                """,
                (selected_parent_rssd,),
            )
            if has_bhc_metrics
            else pd.DataFrame()
        )

        bhc_orders = fetch_enforcement_orders(entity_level="BHC", rssd_id=selected_parent_rssd)
        open_frb_cnt = (
            int((bhc_orders["Status"].str.upper() == "OPEN").sum())
            if not bhc_orders.empty
            else 0
        )

        if bhc_hist.empty:
            st.info(
                f"No FR Y-9C / FR Y-9LP filings found in `bhc_quarterly_metrics` for **{bhc_name}**. "
                "(Note: Only holding companies with ≥ $3B in consolidated assets file quarterly FR Y-9C / Y-9LP.)"
            )
            st.markdown("#### Parent Holding Company Federal Reserve (FRB) Enforcement Actions")
            if not has_enforcement:
                st.info("No `enforcement_actions` table found yet in `public_monitor.db`.")
            elif bhc_orders.empty:
                st.success(f"No open or historical FRB enforcement actions on file for **{bhc_name}** (RSSD #{selected_parent_rssd}).")
            else:
                if open_frb_cnt > 0:
                    st.error(f"ALERT: {open_frb_cnt} OPEN Federal Reserve enforcement action(s) on file for {bhc_name}.")
                render_enforcement_table(bhc_orders, key_prefix=f"bhc_ea_no9c_{selected_parent_rssd}")
        else:
            for c in bhc_hist.columns:
                if c != "report_date":
                    bhc_hist[c] = pd.to_numeric(bhc_hist[c], errors="coerce").astype("float64")

            bl = bhc_hist.iloc[-1]
            st.markdown(
                f'<div class="sla-focal-label">Consolidated &amp; Parent-Only LFI Snapshot ({bl["report_date"]})</div>',
                unsafe_allow_html=True,
            )
            b1, b2, b3, b4, b5, b6 = st.columns(6)
            b1.metric("Consolidated Assets", f"${bl['assets_m'] / 1000:,.2f} B")
            b2.metric("Consolidated CET1", fmt_pct(bl["cet1_pct"], 2))
            b3.metric("Tier 1 Leverage", fmt_pct(bl["leverage_pct"], 2))

            dl_lbl, dl_col = metric_status(
                bl["double_lev_pct"],
                lambda x: x > DOUBLE_LEVERAGE_WATCH,
                lambda x: x > DOUBLE_LEVERAGE_SEVERE,
            )
            b4.metric("Double Leverage (Y-9LP)", fmt_pct(bl["double_lev_pct"], 1), dl_lbl, delta_color=dl_col)

            rw_val = bl["cash_runway_yrs"]
            rw_disp = f"{rw_val:.1f} yrs" if pd.notna(rw_val) else "N/A"
            rw_lbl, rw_col = metric_status(
                rw_val,
                lambda x: x < PARENT_CASH_RUNWAY_WATCH,
                lambda x: x < PARENT_CASH_RUNWAY_SEVERE,
            )
            b5.metric("Parent Cash Runway", rw_disp, rw_lbl, delta_color=rw_col)
            b6.metric(
                "Open FRB Orders",
                f"{open_frb_cnt}",
                f"Div Rel: {fmt_pct(bl['div_reliance_pct'], 0)}" if open_frb_cnt == 0 else "Active Enforcement",
                delta_color="inverse" if open_frb_cnt > 0 else "off",
            )

            lfi_cap, lfi_liq, lfi_gov = st.tabs([
                "1. LFI Pillar: Capital Planning & Positions",
                "2. LFI Pillar: Liquidity Risk & Parent Double Leverage",
                "3. LFI Pillar: Governance, Controls & FRB Enforcement",
            ])

            with lfi_cap:
                c_cap1, c_cap2 = st.columns(2)
                with c_cap1:
                    plot_multi_box(
                        bhc_hist,
                        {
                            "cet1_pct": "Consolidated CET1 (%)",
                            "leverage_pct": "Consolidated Tier 1 Lev (%)",
                            "bhc_adj_tce_pct": "Consolidated Adj. TCE (%)",
                        },
                        "Consolidated BHC Capital & Mark-to-Market TCE (FR Y-9C, %)",
                        "Ratio (%)",
                        refs=[
                            (BASEL_CET1_BUFFER, "7% CET1 Buffer", "dash", CHARCOAL),
                            (PCA_T1_LEV_WELL_CAP, "5% Well-Cap Lev", "dot", SLATE_BLUE),
                        ],
                        note="Compares regulatory capital against mark-to-market Adjusted TCE across the consolidated enterprise.",
                        show_notes=show_notes,
                    )
                with c_cap2:
                    plot_multi_box(
                        bhc_hist,
                        {
                            "texas_pct": "Consolidated Texas Ratio (%)",
                            "unrl_gl_cet1_pct": "Consolidated Unrl G/L / CET1 (%)",
                        },
                        "Consolidated BHC Credit & Securities Overhang (%)",
                        "Percentage (%)",
                        refs=[
                            (TEXAS_RATIO_WATCH, "50% Texas Watch", "dash", SLATE_BLUE),
                            (UNRL_GL_CET1_WATCH, "-25% AOCI Watch", "dot", "#B91C1C"),
                        ],
                        note="Tracks consolidated problem-asset pressure alongside unrealized bond losses.",
                        show_notes=show_notes,
                    )

            with lfi_liq:
                c_liq1, c_liq2 = st.columns(2)
                with c_liq1:
                    plot_multi_box(
                        bhc_hist,
                        {
                            "double_lev_pct": "Double Leverage Ratio (%)",
                            "parent_dte_pct": "Parent Debt / Equity (%)",
                        },
                        "Parent-Only Leverage & Double Leverage (FR Y-9LP, %)",
                        "Ratio (%)",
                        refs=[
                            (DOUBLE_LEVERAGE_WATCH, "120% Fed Watch", "dash", SLATE_BLUE),
                            (DOUBLE_LEVERAGE_SEVERE, "135% Severe", "dot", "#B91C1C"),
                        ],
                        note="Double Leverage > 120% indicates parent-level debt is funding subsidiary equity—creating fixed debt-service obligations dependent on bank dividends.",
                        show_notes=show_notes,
                    )
                with c_liq2:
                    plot_box(
                        bhc_hist,
                        "cash_runway_yrs",
                        "Parent-Only Cash Runway (Years of Operating + Interest Expense)",
                        "Years",
                        PASTEL_PRIMARY_PALETTE[3],
                        [(PARENT_CASH_RUNWAY_WATCH, "1.0 Yr Minimum Cushion", "dash", CHARCOAL)],
                        note="Tests Federal Reserve 'Source of Strength' capacity—how long the parent can service debt without upstream bank dividends.",
                        show_notes=show_notes,
                    )
                plot_box(
                    bhc_hist,
                    "div_reliance_pct",
                    "Parent Liquidity Dependence: Subsidiary Dividend Reliance (%)",
                    "Dividend Reliance (%)",
                    PASTEL_PRIMARY_PALETTE[2],
                    [(80.0, "80% Watch", "dash", SLATE_BLUE), (100.0, "100% Full Reliance", "dot", "#B91C1C")],
                    note="Measures parent-company cash-flow reliance on upstream bank subsidiary dividends to fund parent debt service and operating expenses.",
                    show_notes=show_notes,
                )

            with lfi_gov:
                g1, g2 = st.columns(2)
                with g1:
                    plot_box(
                        bhc_hist,
                        "efficiency_pct",
                        "Consolidated Efficiency Ratio (%)",
                        "Efficiency (%)",
                        PASTEL_PRIMARY_PALETTE[2],
                        [(EFFICIENCY_STRONG, "65% Strong", "dash", SLATE_BLUE), (EFFICIENCY_WEAK, "80% Weak", "dot", "#B91C1C")],
                        note="Enterprise-wide operational discipline across bank and non-bank subsidiaries (< 65% strong, > 80% elevated overhead).",
                        show_notes=show_notes,
                    )
                with g2:
                    plot_box(
                        bhc_hist,
                        "roa_pct",
                        "Consolidated Annualized ROA (%)",
                        "ROA (%)",
                        PASTEL_PRIMARY_PALETTE[0],
                        [(ROA_STRONG, "1.0% Strong", "dash", SLATE_BLUE)],
                        note="Tracks consolidated earnings consistency across bank and non-bank subsidiaries.",
                        show_notes=show_notes,
                    )

                st.markdown("#### Parent Holding Company Federal Reserve (FRB) Enforcement Actions")
                if not has_enforcement:
                    st.info("No `enforcement_actions` table found yet in `public_monitor.db`.")
                elif bhc_orders.empty:
                    st.success(f"No open or historical FRB enforcement actions on file for **{bhc_name}** (RSSD #{selected_parent_rssd}).")
                else:
                    if open_frb_cnt > 0:
                        st.error(f"ALERT: {open_frb_cnt} OPEN Federal Reserve enforcement action(s) on file for {bhc_name}.")
                    render_enforcement_table(bhc_orders, key_prefix=f"bhc_ea_{selected_parent_rssd}")

        # Child Bank Subsidiaries Roster (100% Public Regulatory Fields + Open Orders)
        st.markdown(
            f"### {ICON_LAYERS}FDIC-Insured Bank Subsidiaries Roster ({len(family_banks)})",
            unsafe_allow_html=True,
        )
        if family_banks.empty:
            st.info(f"No FDIC-insured bank subsidiaries linked to **{bhc_name}** in `banks`.")
        else:
            rssd_placeholders = ",".join(["?"] * len(family_banks))
            fw_c = safe_col_sql(
                avail_cols,
                "capital_framework",
                "m.capital_framework",
                "CASE WHEN m.total_assets < 10000000 AND m.cet1_ratio IS NULL THEN 'CBLR (8%)' ELSE 'Basel III' END",
            )
            ea_roster_join = ""
            ea_roster_col = '0 AS "Open Orders",'
            if has_enforcement:
                role_flt = "AND COALESCE(record_role, 'Primary') != 'Termination'" if "record_role" in ea_cols else ""
                ea_roster_join = f"""
                LEFT JOIN (
                    SELECT cert_number AS cert_num,
                           COUNT(*) AS open_orders
                    FROM enforcement_actions
                    WHERE UPPER(status) = 'OPEN'
                      AND cert_number IS NOT NULL
                      AND UPPER(COALESCE(entity_level, 'Bank')) = 'BANK'
                      {role_flt}
                    GROUP BY cert_number
                ) ea ON b.cert_number = ea.cert_num
                """
                ea_roster_col = 'COALESCE(ea.open_orders, 0) AS "Open Orders",'

            roster_df = run_query(
                f"""
                WITH latest_q AS (
                    SELECT rssd_id AS rssd_id,
                           MAX(report_date) AS max_dt
                    FROM quarterly_metrics
                    WHERE rssd_id IN ({rssd_placeholders})
                    GROUP BY rssd_id
                )
                SELECT b.cert_number AS "FDIC Cert",
                       b.bank_name AS "Bank Subsidiary",
                       b.state AS "State",
                       m.report_date AS "Quarter",
                       {fw_c} AS "Capital Framework",
                       {ea_roster_col}
                       ROUND(m.total_assets / 1000.0, 1) AS "Assets ($M)",
                       ROUND(m.total_deposits / 1000.0, 1) AS "Deposits ($M)",
                       ROUND(m.tier1_leverage_ratio * 100, 2) AS "Tier 1 Lev (%)",
                       ROUND(m.texas_ratio * 100, 1) AS "Texas Ratio (%)",
                       ROUND(m.cre_to_tier1_plus_acl * 100, 0) AS "CRE / Cap (%)",
                       ROUND(m.roa * 100, 2) AS "ROA (%)"
                FROM quarterly_metrics m
                JOIN latest_q lq
                  ON m.rssd_id = lq.rssd_id
                 AND m.report_date = lq.max_dt
                JOIN banks b ON m.rssd_id = b.rssd_id
                {ea_roster_join}
                ORDER BY m.total_assets DESC
                """,
                tuple(int(x) for x in family_banks["rssd_id"].tolist()),
            )
            if roster_df.empty:
                st.info("No latest-quarter Call Report metrics found for linked bank subsidiaries.")
            else:
                st.dataframe(
                    roster_df.style.format(
                        {
                            "FDIC Cert": "{:.0f}",
                            "Open Orders": "{:.0f}",
                            "Assets ($M)": "{:,.1f}",
                            "Deposits ($M)": "{:,.1f}",
                            "Tier 1 Lev (%)": "{:.2f}",
                            "Texas Ratio (%)": "{:.1f}",
                            "CRE / Cap (%)": "{:.0f}",
                            "ROA (%)": "{:.2f}",
                        },
                        na_rep="—",
                    ),
                    key=f"bhc_roster_{selected_parent_rssd}",
                    width="stretch",
                    hide_index=True,
                )

# ==========================================
# TAB B: PARENT-TO-SUBSIDIARY BRIDGE
# ==========================================
if tab_bridge is not None:
    with tab_bridge:
        st.markdown(
            f"### {ICON_LAYERS}Consolidated BHC vs. Sum of Bank Subsidiaries (Non-Bank Delta)",
            unsafe_allow_html=True,
        )
        st.caption(
            "Compares the latest Consolidated FR Y-9C balance sheet against the aggregate of all "
            "FDIC-insured child bank Call Reports. Positive deltas reveal non-bank subsidiaries "
            "(broker-dealers, private credit, mortgage, fintech) and parent-company assets/debt."
        )

        if not has_bhc_metrics:
            st.info("No `bhc_quarterly_metrics` table found in `public_monitor.db`.")
        else:
            if family_banks.empty:
                st.info(
                    f"No FDIC-insured bank subsidiaries linked to **{bhc_name}** in `banks`."
                )
                bhc_latest = pd.DataFrame()
            else:
                rssd_ids_tuple = tuple(int(x) for x in family_banks["rssd_id"].tolist())
                rssd_placeholders = ",".join(["?"] * len(rssd_ids_tuple))
                bhc_latest = run_query(
                    f"""
                    SELECT report_date, total_assets, total_liabilities, total_equity,
                           total_deposits, total_loans
                    FROM bhc_quarterly_metrics
                    WHERE parent_rssd_id = ?
                      AND report_date IN (
                          SELECT DISTINCT report_date
                          FROM quarterly_metrics
                          WHERE rssd_id IN ({rssd_placeholders})
                      )
                    ORDER BY report_date DESC
                    LIMIT 1
                    """,
                    (selected_parent_rssd,) + rssd_ids_tuple,
                )
                if bhc_latest.empty:
                    st.info(
                        f"No overlapping FR Y-9C and Call Report quarter found for **{bhc_name}**."
                    )

            if not bhc_latest.empty and not family_banks.empty:
                b_q = bhc_latest.iloc[0]["report_date"]
                subs_sum = run_query(
                    f"""
                    SELECT SUM(total_assets) AS total_assets,
                           SUM(total_liabilities) AS total_liabilities,
                           SUM(total_equity) AS total_equity,
                           SUM(total_deposits) AS total_deposits,
                           SUM(total_loans) AS total_loans
                    FROM quarterly_metrics
                    WHERE rssd_id IN ({rssd_placeholders})
                      AND report_date = ?
                    """,
                    rssd_ids_tuple + (b_q,),
                )
                if subs_sum.empty or pd.isna(subs_sum.iloc[0]["total_assets"]):
                    st.info(f"No matching Call Report quarter ({b_q}) found for child banks.")
                else:
                    br_rows = []
                    for label, col in [
                        ("Total Assets ($M)", "total_assets"),
                        ("Total Loans ($M)", "total_loans"),
                        ("Total Deposits ($M)", "total_deposits"),
                        ("Total Liabilities ($M)", "total_liabilities"),
                        ("Total Equity ($M)", "total_equity"),
                    ]:
                        bhc_v = float(bhc_latest.iloc[0][col] or 0) / 1000.0
                        sub_v = float(subs_sum.iloc[0][col] or 0) / 1000.0
                        delta = bhc_v - sub_v
                        pct = (delta / bhc_v * 100.0) if bhc_v else 0.0
                        br_rows.append({
                            "Balance Sheet Line": label,
                            f"Consolidated BHC ({b_q})": bhc_v,
                            f"Sum of {len(family_banks)} Bank Sub(s)": sub_v,
                            "Implied Non-Bank / Parent Delta ($M)": delta,
                            "Non-Bank Share (%)": pct,
                        })
                    bridge_df = pd.DataFrame(br_rows)
                    st.dataframe(
                        bridge_df.style.format(
                            {
                                f"Consolidated BHC ({b_q})": "{:,.1f}",
                                f"Sum of {len(family_banks)} Bank Sub(s)": "{:,.1f}",
                                "Implied Non-Bank / Parent Delta ($M)": "{:+,.1f}",
                                "Non-Bank Share (%)": "{:+.1f}%",
                            }
                        ),
                        key=f"bhc_bridge_{selected_parent_rssd}_{b_q}",
                        width="stretch",
                        hide_index=True,
                    )

# ==========================================
# TAB C: BANK SUBSIDIARY 12Q CAMELS TRAJECTORY (PUBLIC EDITION)
# ==========================================
with tab_bank:
    if family_banks.empty:
        st.info(
            f"No active FDIC-insured bank subsidiaries found in `banks` for **{bhc_name or 'this institution'}**."
        )
        st.stop()

    if is_multibank:
        sub_labels = family_banks["label"].tolist()
        sub_idx = 0
        if selected_bank_rssd in family_banks["rssd_id"].values:
            sub_idx = family_banks["rssd_id"].tolist().index(selected_bank_rssd)
        chosen_sub_label = st.selectbox(
            "Inspecting Bank Subsidiary (Multi-Bank Holding Company)",
            sub_labels,
            index=sub_idx,
            key=f"dossier_sub_picker_{selected_parent_rssd}",
        )
        bank_meta = family_banks.loc[family_banks["label"] == chosen_sub_label].iloc[0]
    else:
        bank_meta = family_banks.iloc[0]

    active_rssd = int(bank_meta["rssd_id"])
    active_cert = int(float(bank_meta["cert_number"])) if pd.notna(bank_meta["cert_number"]) else None
    active_parent_pid = (
        int(float(bank_meta["parent_rssd_id"]))
        if pd.notna(bank_meta["parent_rssd_id"]) and float(bank_meta["parent_rssd_id"]) > 0
        else None
    )
    fed_reg, charter_desc = resolve_supervisor(
        bank_meta.get("charter_class"), bank_meta.get("primary_federal_regulator")
    )

    unrl_cet1_expr = safe_col_sql(
        avail_cols,
        "unrealized_gl_to_cet1",
        "unrealized_gl_to_cet1 * 100",
        "((afs_unrealized_gl + htm_unrealized_gl) / NULLIF(COALESCE(NULLIF(cet1_capital, 0), tier1_capital), 0)) * 100",
    )
    tce_expr = (
        "(tangible_equity / NULLIF(total_assets - COALESCE(intangible_assets, 0), 0)) * 100"
        if "tangible_equity" in avail_cols
        else "(total_equity / NULLIF(total_assets, 0)) * 100"
    )
    adj_tce_expr = safe_col_sql(
        avail_cols,
        "adj_tce_ratio",
        "adj_tce_ratio * 100",
        "((COALESCE(tangible_equity, total_equity) + 0.79 * COALESCE(htm_unrealized_gl, 0)) / NULLIF(total_assets - COALESCE(intangible_assets, 0), 0)) * 100",
    )
    liq_unins_expr = safe_col_sql(
        avail_cols,
        "liq_to_uninsured",
        "liq_to_uninsured * 100",
        "(liquid_assets / NULLIF(uninsured_deposits, 0)) * 100",
    )

    hist = run_query(
        f"""
        SELECT report_date,
               {safe_col_sql(avail_cols, "asset_tier", "asset_tier", "'All'")} AS asset_tier,
               {safe_col_sql(avail_cols, "is_cblr_bank", "is_cblr_bank")} AS is_cblr_bank,
               total_assets / 1000.0 AS assets_m,
               total_liabilities / 1000.0 AS liabilities_m,
               total_equity / 1000.0 AS equity_m,
               total_deposits / 1000.0 AS deposits_m,
               roa * 100 AS roa_pct,
               nim * 100 AS nim_pct,
               {safe_col_sql(avail_cols, "efficiency_ratio", "efficiency_ratio * 100")} AS efficiency_pct,
               {safe_col_sql(avail_cols, "cost_of_deposits", "cost_of_deposits * 100")} AS cod_pct,
               {safe_col_sql(avail_cols, "rotce", "rotce * 100")} AS rotce_pct,
               {safe_col_sql(avail_cols, "ppnr_to_assets", "ppnr_to_assets * 100")} AS ppnr_pct,
               {safe_col_sql(avail_cols, "fee_income_ratio", "fee_income_ratio * 100")} AS fee_inc_pct,
               {safe_col_sql(avail_cols, "operating_leverage_yoy", "operating_leverage_yoy * 100")} AS op_lev_pct,
               {safe_col_sql(avail_cols, "nib_to_deposits", "nib_to_deposits * 100")} AS nib_pct,
               loans_to_deposits * 100 AS ltd_pct,
               cet1_ratio * 100 AS cet1_pct,
               {safe_col_sql(avail_cols, "adj_cet1_ratio", "adj_cet1_ratio * 100")} AS adj_cet1_pct,
               {safe_col_sql(avail_cols, "total_rbc_ratio", "total_rbc_ratio * 100")} AS total_rbc_pct,
               tier1_leverage_ratio * 100 AS leverage_pct,
               {tce_expr} AS tce_pct,
               {adj_tce_expr} AS adj_tce_pct,
               {safe_col_sql(avail_cols, "adj_tce_pretax_ratio", "adj_tce_pretax_ratio * 100")} AS adj_tce_pretax_pct,
               {safe_col_sql(avail_cols, "aoci_opt_out", "aoci_opt_out")} AS aoci_opt_out,
               {safe_col_sql(avail_cols, "pledged_sec_ratio", "pledged_sec_ratio * 100")} AS pledged_sec_pct,
               {safe_col_sql(avail_cols, "unenc_liq_to_uninsured", "unenc_liq_to_uninsured * 100")} AS unenc_liq_unins_pct,
               texas_ratio * 100 AS texas_pct,
               npa_to_assets * 100 AS npa_pct,
               {safe_col_sql(avail_cols, "nco_rate", "nco_rate * 100")} AS nco_pct,
               acl_coverage_ratio * 100 AS acl_cov_pct,
               uninsured_ratio * 100 AS uninsured_pct,
               uninsured_deposits / 1000.0 AS uninsured_m,
               liquid_assets / 1000.0 AS liquid_m,
               {safe_col_sql(avail_cols, "liquid_assets_ratio", "liquid_assets_ratio * 100")} AS liquid_ratio_pct,
               {liq_unins_expr} AS liq_unins_pct,
               brokered_ratio * 100 AS brokered_pct,
               {safe_col_sql(avail_cols, "fhlb_to_assets", "fhlb_to_assets * 100")} AS fhlb_assets_pct,
               {safe_col_sql(avail_cols, "repos", "repos / 1000.0")} AS repos_m,
               {safe_col_sql(avail_cols, "reverse_repos", "reverse_repos / 1000.0")} AS rev_repos_m,
               cre_to_tier1_plus_acl * 100 AS cre_pct,
               {safe_col_sql(avail_cols, "cd_to_tier1_plus_acl", "cd_to_tier1_plus_acl * 100")} AS cd_pct,
               {safe_col_sql(avail_cols, "cre_growth_3yr", "cre_growth_3yr * 100")} AS cre_3yr_growth_pct,
               ndfi_loans / 1000.0 AS ndfi_m,
               {safe_col_sql(avail_cols, "ndfi_unused_commitments", "ndfi_unused_commitments / 1000.0")} AS ndfi_unused_m,
               {safe_col_sql(avail_cols, "ndfi_to_equity", "ndfi_to_equity * 100")} AS ndfi_equity_pct,
               {safe_col_sql(avail_cols, "ndfi_total_exp_to_cap", "ndfi_total_exp_to_cap * 100")} AS ndfi_tot_exp_cap_pct,
               {safe_col_sql(avail_cols, "ndfi_mortgage", "ndfi_mortgage / 1000.0")} AS ndfi_mortgage_m,
               {safe_col_sql(avail_cols, "ndfi_business", "ndfi_business / 1000.0")} AS ndfi_business_m,
               {safe_col_sql(avail_cols, "ndfi_pe", "ndfi_pe / 1000.0")} AS ndfi_pe_m,
               {safe_col_sql(avail_cols, "ndfi_consumer", "ndfi_consumer / 1000.0")} AS ndfi_consumer_m,
               {safe_col_sql(avail_cols, "ndfi_other", "ndfi_other / 1000.0")} AS ndfi_other_m,
               {safe_col_sql(avail_cols, "ndfi_unused_mortgage", "ndfi_unused_mortgage / 1000.0")} AS ndfi_u_mortgage_m,
               {safe_col_sql(avail_cols, "ndfi_unused_business", "ndfi_unused_business / 1000.0")} AS ndfi_u_business_m,
               {safe_col_sql(avail_cols, "ndfi_unused_pe", "ndfi_unused_pe / 1000.0")} AS ndfi_u_pe_m,
               {safe_col_sql(avail_cols, "ndfi_unused_consumer", "ndfi_unused_consumer / 1000.0")} AS ndfi_u_consumer_m,
               {safe_col_sql(avail_cols, "ndfi_unused_other", "ndfi_unused_other / 1000.0")} AS ndfi_u_other_m,
               (ndfi_loans / NULLIF(tier1_capital + acl_loans, 0)) * 100 AS ndfi_cap_pct,
               afs_unrealized_gl / 1000.0 AS afs_gl_m,
               htm_unrealized_gl / 1000.0 AS htm_gl_m,
               {unrl_cet1_expr} AS unrl_gl_cet1_pct,
               (res_1_4_mortgages / NULLIF(total_assets, 0)) * 100 AS res_1_4_pct,
               (rmbs_securities / NULLIF(total_assets, 0)) * 100 AS rmbs_pct
        FROM quarterly_metrics
        WHERE rssd_id = ?
        ORDER BY report_date ASC
        """,
        (active_rssd,),
    )

    if hist.empty:
        st.info("No historical Call Report records found for this bank.")
        st.stop()

    for col in hist.columns:
        if col not in ("report_date", "asset_tier"):
            hist[col] = pd.to_numeric(hist[col], errors="coerce").astype("float64")

    latest = hist.iloc[-1]
    cap_info = classify_bank_capital(latest)
    bank_orders = fetch_enforcement_orders(entity_level="Bank", cert_num=active_cert, rssd_id=active_rssd)
    parent_bhc_orders = (
        fetch_enforcement_orders(entity_level="BHC", rssd_id=active_parent_pid)
        if active_parent_pid
        else pd.DataFrame()
    )
    open_orders_cnt = (
        int((bank_orders["Status"].str.upper() == "OPEN").sum())
        if not bank_orders.empty
        else 0
    )
    open_parent_frb_cnt = (
        int((parent_bhc_orders["Status"].str.upper() == "OPEN").sum())
        if not parent_bhc_orders.empty
        else 0
    )

    sub_ov, sub_c, sub_a, sub_mgmt, sub_e, sub_l, sub_s = st.tabs([
        "1. Summary Tear Sheet (Peer-Percentile)",
        "2. C — Capital Adequacy (2026 CBLR / Basel III)",
        "3. A — Asset Quality & CRE",
        f"4. M — Management & Consent Orders ({open_orders_cnt} Open)" if open_orders_cnt > 0 else "4. M — Management & Consent Orders",
        "5. E — Earnings",
        "6. L — Liquidity & Funding",
        "7. S — Sensitivity to Market Risk",
    ])

    with sub_ov:
        cert_disp = active_cert if active_cert is not None else "N/A"
        opt_v = latest.get("aoci_opt_out")
        opt_txt = "AOCI Opt-Out" if opt_v == 1.0 else ("Incl. AOCI" if opt_v == 0.0 else "")
        opt_bit = f" · {opt_txt}" if opt_txt else ""
        parent_crumb = f"PARENT BHC: {bhc_name} (RSSD #{active_parent_pid})  ▸  " if active_parent_pid else "INDEPENDENT CHARTER  ▸  "

        _a_m = float(latest["assets_m"]) if pd.notna(latest.get("assets_m")) else 0.0
        if _a_m >= 100_000.0:
            _peer_where, tier_val = "total_assets >= 100000000.0", "Large / G-SIB (>$100B)"
        elif _a_m >= 10_000.0:
            _peer_where, tier_val = "(total_assets >= 10000000.0 AND total_assets < 100000000.0)", "Regional ($10B-$100B)"
        elif _a_m >= 1_000.0:
            _peer_where, tier_val = "(total_assets >= 1000000.0 AND total_assets < 10000000.0)", "Mid-Community ($1B-$10B)"
        else:
            _peer_where, tier_val = "total_assets < 1000000.0", "Small Community (<$1B)"

        ord_pills = ""
        if open_orders_cnt > 0:
            ord_pills += f"<span style='background:#FEE2E2;color:#B91C1C;padding:2px 7px;border-radius:3px;font-size:0.72rem;font-weight:700;margin-right:4px;'>{open_orders_cnt} OPEN BANK ORDER</span>"
        if open_parent_frb_cnt > 0:
            ord_pills += f"<span style='background:#FEE2E2;color:#B91C1C;padding:2px 7px;border-radius:3px;font-size:0.72rem;font-weight:700;'>{open_parent_frb_cnt} OPEN FRB BHC ORDER</span>"
        if not ord_pills:
            ord_pills = "<span style='background:#DCFCE7;color:#166534;padding:2px 7px;border-radius:3px;font-size:0.72rem;font-weight:700;'>0 OPEN ORDERS</span>"

        # Option A Dark Charcoal Entity Ribbon Header (100% Public Metadata)
        st.markdown(
            f"""
            <div style="background:#1D262F;color:#FFFFFF;padding:11px 15px;border-radius:6px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                    <span style="font-size:0.70rem;color:#9EB0BE;font-weight:700;letter-spacing:0.04em;">{parent_crumb}BANK SUBSIDIARY</span>
                    <span>{ord_pills}</span>
                </div>
                <div style="font-size:1.25rem;font-weight:700;color:#FFFFFF;margin-top:2px;">
                    {bank_meta['bank_name']} <span style="font-size:0.86rem;font-weight:400;color:#B0BEC5;">— FDIC Cert #{cert_disp} · RSSD #{active_rssd} · {bank_meta['state'] or 'US'}</span>
                </div>
                <div style="font-size:0.78rem;color:#DCE5EC;margin-top:2px;">
                    Supervisor: <strong>{charter_desc}</strong> &nbsp;|&nbsp;
                    Capital Regime: <strong>{cap_info['framework']}{opt_bit}</strong> ({cap_info['pca_status']}) &nbsp;|&nbsp;
                    Tier: <strong>{tier_val}</strong> &nbsp;|&nbsp; Period: <strong>{latest['report_date']}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Option A 6-Card Public Executive KPI Strip
        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.metric(
            "Total Assets",
            f"${latest['assets_m'] / 1000.0:,.2f} B" if latest["assets_m"] >= 1000 else f"${latest['assets_m']:,.1f} M",
            f"Dep: ${latest['deposits_m'] / 1000.0:,.2f}B" if latest["deposits_m"] >= 1000 else f"Dep: ${latest['deposits_m']:,.1f}M",
            delta_color="off",
        )
        if cap_info["is_cblr"]:
            buf = cap_info["buffer_bps"]
            k2.metric(
                "CBLR Tier 1 Lev",
                fmt_pct(latest["leverage_pct"], 2),
                f"{buf:+.0f} bps vs {cap_info['floor_pct']:.0f}%" if pd.notna(buf) else None,
                delta_color="normal" if (pd.notna(buf) and buf > 0) else "inverse",
            )
        else:
            k2.metric("CET1 / T1 Lev", fmt_pct(latest["cet1_pct"], 2), f"Lev {fmt_pct(latest['leverage_pct'], 2)}", delta_color="off")

        atce_lbl, atce_col = metric_status(latest["adj_tce_pct"], lambda x: x < 7.0, lambda x: x < 5.0)
        k3.metric("Adj. TCE (After-Tax)", fmt_pct(latest["adj_tce_pct"], 2), atce_lbl, delta_color=atce_col)

        tx_lbl, tx_col = metric_status(latest["texas_pct"], lambda x: x > TEXAS_RATIO_WATCH, lambda x: x > TEXAS_RATIO_SEVERE)
        k4.metric("Texas Ratio", fmt_pct(latest["texas_pct"], 1), tx_lbl, delta_color=tx_col)

        lu_val = latest.get("liq_unins_pct")
        lu_lbl, lu_col = metric_status(lu_val, lambda x: x < 100.0, lambda x: x < 50.0)
        k5.metric(
            "Liq / Uninsured",
            fmt_pct(lu_val, 0),
            f"Unenc: {fmt_pct(latest.get('unenc_liq_unins_pct'), 0)}" if pd.notna(latest.get("unenc_liq_unins_pct")) else lu_lbl,
            delta_color=lu_col if pd.isna(latest.get("unenc_liq_unins_pct")) else "off",
        )
        k6.metric("ROA / NIM", fmt_pct(latest["roa_pct"], 2), f"NIM {fmt_pct(latest['nim_pct'], 2)}", delta_color="off")

        # Live Peer-Tier Cohort Distribution (100% Public Call Report Ratios via SARGable total_assets bracket)
        peer_cohort = run_query(
            f"""
            SELECT texas_ratio * 100 AS texas_pct,
                   tier1_leverage_ratio * 100 AS leverage_pct,
                   {adj_tce_expr} AS adj_tce_pct,
                   npa_to_assets * 100 AS npa_pct,
                   cre_to_tier1_plus_acl * 100 AS cre_pct,
                   {unrl_cet1_expr} AS unrl_gl_cet1_pct,
                   {liq_unins_expr} AS liq_unins_pct,
                   uninsured_ratio * 100 AS uninsured_pct,
                   loans_to_deposits * 100 AS ltd_pct,
                   roa * 100 AS roa_pct,
                   nim * 100 AS nim_pct,
                   {safe_col_sql(avail_cols, "efficiency_ratio", "efficiency_ratio * 100")} AS efficiency_pct
            FROM quarterly_metrics
            WHERE report_date = ?
              AND {_peer_where}
            """,
            (str(latest["report_date"]),),
        )
        prior_row = hist.iloc[-2] if len(hist) >= 2 else None

        def _peer_stats(col_name: str, val: float, higher_is_better: bool) -> tuple[float, float]:
            if peer_cohort.empty or col_name not in peer_cohort.columns or pd.isna(val):
                return float("nan"), float("nan")
            s = pd.to_numeric(peer_cohort[col_name], errors="coerce").dropna()
            if s.empty:
                return float("nan"), float("nan")
            med = float(s.median())
            pct = float((s <= val).mean() * 100.0) if higher_is_better else float((s >= val).mean() * 100.0)
            return med, pct

        def _qoq_str(col_name: str, val: float, unit: str = "pp") -> str:
            if prior_row is None or pd.isna(val) or pd.isna(prior_row.get(col_name)):
                return "—"
            diff = float(val) - float(prior_row[col_name])
            if unit == "bp":
                return f"{diff * 100.0:+.0f}bp"
            return f"{diff:+.1f}pp"

        def _flag_label(val: float, w_fn, s_fn, c_fn=None) -> str:
            if pd.isna(val):
                return "N/A"
            if c_fn and c_fn(val):
                return "CRITICAL"
            if s_fn(val):
                return "SEVERE"
            if w_fn(val):
                return "WATCH"
            return "OK"

        lev_flag = (
            _flag_label(latest["leverage_pct"], lambda x: x <= 8.5, lambda x: x <= cap_info["floor_pct"], lambda x: x <= CBLR_GRACE_FLOOR)
            if cap_info["is_cblr"]
            else _flag_label(latest["leverage_pct"], lambda x: x < 5.0, lambda x: x < 4.0, lambda x: x <= 2.0)
        )
        sc_specs = [
            ("Texas Ratio (NPAs / TCE+ACL)", "texas_pct", "{:.1f}%", False, "pp", _flag_label(latest["texas_pct"], lambda x: x > 50, lambda x: x > 100)),
            ("Tier 1 Leverage Ratio", "leverage_pct", "{:.2f}%", True, "bp", lev_flag),
            ("Adj. TCE (After-Tax HTM)", "adj_tce_pct", "{:.2f}%", True, "bp", _flag_label(latest["adj_tce_pct"], lambda x: x < 7.0, lambda x: x < 5.0, lambda x: x <= 0.0)),
            ("Noncurrent Assets / Assets", "npa_pct", "{:.2f}%", False, "bp", _flag_label(latest["npa_pct"], lambda x: x > 2.0, lambda x: x > 5.0)),
            ("CRE / (Tier 1 + ACL) [FIL-104]", "cre_pct", "{:.0f}%", False, "pp", _flag_label(latest["cre_pct"], lambda x: x > 250, lambda x: x > 300)),
            ("Unrealized AFS+HTM / CET1", "unrl_gl_cet1_pct", "{:.1f}%", True, "pp", _flag_label(latest["unrl_gl_cet1_pct"], lambda x: x < -25, lambda x: x < -50, lambda x: x <= -100)),
            ("Run Coverage: Liq / Uninsured", "liq_unins_pct", "{:.0f}%", True, "pp", _flag_label(latest["liq_unins_pct"], lambda x: x < 100, lambda x: x < 50)),
            ("Uninsured / Total Deposits", "uninsured_pct", "{:.1f}%", False, "pp", _flag_label(latest["uninsured_pct"], lambda x: x > 40, lambda x: x > 50)),
            ("Loans-to-Deposits Ratio", "ltd_pct", "{:.1f}%", False, "pp", _flag_label(latest["ltd_pct"], lambda x: x > 90, lambda x: x > 100)),
            ("Annualized ROA (UBPR)", "roa_pct", "{:.2f}%", True, "bp", _flag_label(latest["roa_pct"], lambda x: x < 0.50, lambda x: x < 0.0)),
            ("Annualized NIM (UBPR)", "nim_pct", "{:.2f}%", True, "bp", _flag_label(latest["nim_pct"], lambda x: x < 2.25, lambda x: x < 1.50)),
            ("Efficiency Ratio (Cash)", "efficiency_pct", "{:.1f}%", False, "pp", _flag_label(latest["efficiency_pct"], lambda x: x > 65, lambda x: x > 80)),
        ]

        sc_rows = []
        for m_lbl, col_k, fstr, hib, q_unit, flg in sc_specs:
            val = latest.get(col_k)
            p_med, p_pct = _peer_stats(col_k, val, hib)
            sc_rows.append({
                "Supervisory Metric": m_lbl,
                "Current": fstr.format(val) if pd.notna(val) else "—",
                "Peer Med": fstr.format(p_med) if pd.notna(p_med) else "—",
                "Peer Strength": round(p_pct, 0) if pd.notna(p_pct) else None,
                "QoQ Δ": _qoq_str(col_k, val, q_unit),
                "Flag": flg,
            })
        sc_df = pd.DataFrame(sc_rows)

        # Option A 2-Column Tear-Sheet Grid: Left = Peer-Percentile Scorecard | Right = 12Q Risk + Margin + Orders
        ts_left, ts_right = st.columns([1.15, 1.0], gap="medium")

        with ts_left:
            st.markdown(f"#### Supervisory &amp; Peer-Percentile Scorecard *(vs. `{tier_val}` Median)*")
            st.dataframe(
                sc_df,
                key=f"pub_dossier_peer_sc_{active_rssd}_{latest['report_date']}",
                width="stretch",
                height=460,
                hide_index=True,
                column_config={
                    "Peer Strength": st.column_config.ProgressColumn(
                        "Peer %ile (100=Strong)",
                        help="Percentile rank within the bank's asset tier where 100 = strongest/safest.",
                        min_value=0,
                        max_value=100,
                        format="P%.0f",
                    ),
                },
            )
            st.caption(
                f"Unencumbered Liq / Unins: **{fmt_pct(latest.get('unenc_liq_unins_pct'), 0)}** "
                f"(Pledged Sec: **{fmt_pct(latest.get('pledged_sec_pct'), 0)}**) &nbsp;|&nbsp; "
                f"Pre-Tax HTM Adj. TCE Bound: **{fmt_pct(latest.get('adj_tce_pretax_pct'), 2)}**"
            )

        with ts_right:
            plot_multi_box(
                hist,
                {
                    "texas_pct": "Texas Ratio (%)",
                    "uninsured_pct": "Uninsured Dep (%)",
                    "leverage_pct": "Tier 1 Leverage (%)",
                },
                "Trailing 12Q Risk & Capital Trajectory (%)",
                "Percentage (%)",
                refs=[(0.0, "", "dot", BORDER_GREY)],
                note=CHART_NOTES["overview_5gate"],
                show_notes=False,
            )
            plot_multi_box(
                hist,
                {
                    "nim_pct": "Annualized NIM (%)",
                    "cod_pct": "Cost of Deposits (%)",
                    "roa_pct": "Annualized ROA (%)",
                },
                "Trailing 12Q Margin, Funding Cost & ROA (%)",
                "Rate (%)",
                refs=[(0.0, "", "dot", BORDER_GREY)],
                note=CHART_NOTES["nim_cod"],
                show_notes=False,
            )

            # Compact Active Enforcement Summary Card
            if open_orders_cnt > 0 or open_parent_frb_cnt > 0:
                lines_ea = []
                if not bank_orders.empty:
                    for _, er in bank_orders[bank_orders["Status"].str.upper() == "OPEN"].head(2).iterrows():
                        lines_ea.append(f"• <strong>Bank / {er['Agency']}</strong>: {er['Consent Order']} — <em>{str(er['Thematic Summary'])[:70]}</em>")
                if not parent_bhc_orders.empty:
                    for _, er in parent_bhc_orders[parent_bhc_orders["Status"].str.upper() == "OPEN"].head(2).iterrows():
                        lines_ea.append(f"• <strong>Parent BHC / {er['Agency']}</strong>: {er['Consent Order']} — <em>{str(er['Thematic Summary'])[:70]}</em>")
                st.markdown(
                    f"<div style='background:#FEF2F2;border-left:4px solid #B91C1C;padding:8px 10px;border-radius:4px;font-size:0.79rem;color:#1F2937;'>"
                    f"<strong style='color:#991B1B;'>Active Formal Enforcement Orders:</strong><br/>{'<br/>'.join(lines_ea)}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.success("CLEAR: 0 open Bank or Parent Holding Company formal enforcement orders on file.")

        with st.expander("Balance Sheet Trajectory ($ Millions) — Assets, Liabilities, Deposits & Equity", expanded=False):
            plot_multi_box(
                hist,
                {
                    "assets_m": "Total Assets ($M)",
                    "liabilities_m": "Total Liabilities ($M)",
                    "deposits_m": "Total Deposits ($M)",
                    "equity_m": "Total Equity ($M)",
                },
                "Balance Sheet Trajectory ($ Millions)",
                "$ Millions",
                note=CHART_NOTES["overview_bs"],
                show_notes=show_notes,
            )

    with sub_c:
        if cap_info["is_cblr"]:
            buf_bps = cap_info["buffer_bps"]
            flr_pct = cap_info["floor_pct"]
            st.info(
                f"**Community Bank Leverage Ratio (CBLR) Institution — July 1, 2026 Final Rule:** "
                f"{bank_meta['bank_name']} (< $10B assets) elects the CBLR framework and is exempt from "
                f"calculating risk-weighted assets (CET1 and Total RBC are intentionally omitted on Schedule RC-R). "
                f"Under the joint OCC/FRB/FDIC rule effective July 1, 2026 (lowering the CBLR requirement from 9.0% to **8.0%** "
                f"and extending the grace period to 4 quarters, capped at 8 of the prior 20 quarters), its Tier 1 Leverage Ratio of "
                f"**{latest['leverage_pct']:.2f}%** provides a **{buf_bps:+.0f} bps** cushion above the **{flr_pct:.0f}%** floor."
            )
            c_m1, c_m2, c_m3, c_m4 = st.columns(4)
            c_m1.metric("Capital Regime", str(cap_info["framework"]))
            c_m2.metric("Tier 1 Leverage Ratio", fmt_pct(latest["leverage_pct"], 2), f"{buf_bps:+.0f} bps vs {flr_pct:.0f}%")
            c_m3.metric("Risk-Based Ratios (CET1/TRBC)", "N/A (CBLR Exempt)")
            c_m4.metric("Mark-to-Market Adj. TCE", fmt_pct(latest["adj_tce_pct"], 2))

            plot_multi_box(
                hist,
                {
                    "leverage_pct": "CBLR Tier 1 Leverage Ratio (%)",
                    "tce_pct": "Tangible Common Equity / Assets (%)",
                    "adj_tce_pct": "Adj. TCE (After-Tax HTM, %)",
                },
                "CBLR Community Bank Leverage & Mark-to-Market Tangible Equity (%)",
                "Ratio (%)",
                refs=[
                    (CBLR_MIN_POST_JULY_2026, "8.0% CBLR Statutory Floor (Eff. Jul 1, 2026)", "dash", "#B91C1C"),
                    (CBLR_GRACE_FLOOR, "7.0% CBLR Grace Period Floor (4Q max)", "dot", CHARCOAL),
                ],
                note="CBLR-electing community banks maintain a single leverage ratio (>8.0% effective July 1, 2026; 4-quarter grace period down to 7.0%, max 8 of prior 20 quarters), shown alongside mark-to-market Adjusted TCE.",
                show_notes=show_notes,
            )
        else:
            plot_multi_box(
                hist,
                {
                    "total_rbc_pct": "Total Risk-Based Capital (%)",
                    "cet1_pct": "Reported CET1 (%)",
                    "adj_cet1_pct": "Adjusted CET1 (incl. AOCI + After-Tax HTM, %)",
                    "leverage_pct": "Tier 1 Leverage (%)",
                },
                "Regulatory Capital Stack (%)",
                "Ratio (%)",
                refs=[
                    (BASEL_TOTAL_RBC_WELL_CAP, "10% Well-Cap Total RBC", "dot", SLATE_BLUE),
                    (BASEL_CET1_BUFFER, "7% CET1 + Buffer", "dash", CHARCOAL),
                    (PCA_T1_LEV_UNDERCAP, "4% PCA Leverage Floor", "dash", "#B91C1C"),
                ],
                note=CHART_NOTES["cap_stack"],
                show_notes=show_notes,
            )
            plot_multi_box(
                hist,
                {
                    "tce_pct": "Tangible Common Equity (TCE / Tangible Assets, %)",
                    "adj_tce_pct": "After-Tax HTM Adj. TCE (21% Tax Shield, %)",
                    "adj_tce_pretax_pct": "Pre-Tax HTM Adj. TCE (Worst-Case Bound, %)",
                },
                "Tangible Common Equity vs. HTM Mark-to-Market Adjusted TCE (%)",
                "Ratio (%)",
                refs=[
                    (7.0, "7.0% Watch", "dash", SLATE_BLUE),
                    (5.0, "5.0% Severe", "dot", "#B91C1C"),
                ],
                note="GAAP equity (3210) already reflects after-tax AFS AOCI; deducts only after-tax HTM marks (0.79×) to avoid AFS double-counting. Pre-tax bound applies if a bank holds a DTA valuation allowance.",
                show_notes=show_notes,
            )
            opt_val = latest.get("aoci_opt_out")
            opt_lbl = "Yes — Opted Out (AFS Excl. from CET1)" if opt_val == 1.0 else ("No — AOCI Recognized in CET1" if opt_val == 0.0 else "Not Reported")
            st.caption(
                f"**AOCI Opt-Out Election (`P838`):** `{opt_lbl}` &nbsp;|&nbsp; "
                f"*(Dec. 10, 2026 Basel III Endgame ends opt-out for Cat III/IV effective Jan. 1, 2028; optional 5-yr phase-in 2028–2032.)*"
            )

    with sub_a:
        a1, a2 = st.columns(2)
        with a1:
            plot_multi_box(hist, {"cre_pct": "Total CRE / (Tier 1 + ACL) (%)", "cd_pct": "C&D / (Tier 1 + ACL) (%)"}, "CRE & Construction Concentration (% of Tier 1 + ACL)", "% of Tier 1 + ACL", refs=[(CRE_CAP_GUIDANCE, "300% CRE", "dash", "#B91C1C"), (CD_CAP_GUIDANCE, "100% C&D", "dot", CHARCOAL)], note=CHART_NOTES["cre_cd"], show_notes=show_notes)
        with a2:
            plot_multi_box(hist, {"npa_pct": "Noncurrent Assets / Total Assets (%)", "nco_pct": "Annualized Net Charge-Offs (%)"}, "Problem Assets vs. Realized Charge-Offs (%)", "Rate (%)", refs=[(NPA_TO_ASSETS_WATCH, "2.0% NPA", "dash", CHARCOAL), (NCO_RATE_ELEVATED, "1.0% NCO", "dot", "#B91C1C")], note=CHART_NOTES["npa_nco"], show_notes=show_notes)
        cr1, cr2 = st.columns(2)
        with cr1:
            plot_box(hist, "texas_pct", "Texas Ratio (%) — Tangible Equity + ACL", "Texas Ratio (%)", PASTEL_PRIMARY_PALETTE[1], [(TEXAS_RATIO_WATCH, "50% Watch", "dash", SLATE_BLUE), (TEXAS_RATIO_SEVERE, "100% Severe", "dot", CHARCOAL)], note=CHART_NOTES["texas_ratio"], show_notes=show_notes)
        with cr2:
            plot_box(hist, "acl_cov_pct", "Allowance for Credit Losses (ACL) / NPLs (%)", "ACL / NPL (%)", PASTEL_PRIMARY_PALETTE[4], [(ACL_NPL_FULL_COVERAGE, "100% Full", "dash", SLATE_BLUE)], note=CHART_NOTES["acl_npl"], show_notes=show_notes)
        cr3, cr4 = st.columns(2)
        with cr3:
            plot_box(hist, "cre_3yr_growth_pct", "3-Year (12Q) CRE Loan Growth (%)", "3Y CRE Growth (%)", PASTEL_PRIMARY_PALETTE[0], [(CRE_3YR_GROWTH_GUIDANCE, "50% Rapid", "dash", CHARCOAL)], note=CHART_NOTES["cre_growth_3y"], show_notes=show_notes)
        with cr4:
            plot_box(hist, "ndfi_cap_pct", "NDFI Loans / (Tier 1 Capital + ACL) (%)", "NDFI / Cap (%)", PASTEL_PRIMARY_PALETTE[1], [(NDFI_CAP_CONCENTRATION, "100% Cap", "dash", CHARCOAL)], note=CHART_NOTES["ndfi_cap"], show_notes=show_notes)

        ndfi_view = st.radio(
            "NDFI Credit Breakdown View ($ Millions)",
            ["Funded Loans", "Unused Commitments", "Total Exposure (Funded + Unused)"],
            horizontal=True,
            key="t2_ndfi_view",
        )
        funded_cols = ["ndfi_mortgage_m", "ndfi_business_m", "ndfi_pe_m", "ndfi_consumer_m", "ndfi_other_m"]
        unused_cols = ["ndfi_u_mortgage_m", "ndfi_u_business_m", "ndfi_u_pe_m", "ndfi_u_consumer_m", "ndfi_u_other_m"]
        type_labels = ["Mortgage NDFI ($M)", "Business NDFI ($M)", "Pvt. Equity NDFI ($M)", "Consumer NDFI ($M)", "Other NDFI ($M)"]

        plot_df = pd.DataFrame({"report_date": hist["report_date"]})
        if ndfi_view == "Funded Loans":
            for lbl, c in zip(type_labels, funded_cols):
                plot_df[lbl] = hist[c]
        elif ndfi_view == "Unused Commitments":
            for lbl, c in zip(type_labels, unused_cols):
                plot_df[lbl] = hist[c]
        else:
            for lbl, fc, uc in zip(type_labels, funded_cols, unused_cols):
                both_na = hist[fc].isna() & hist[uc].isna()
                plot_df[lbl] = (hist[fc].fillna(0) + hist[uc].fillna(0)).where(~both_na)

        plot_df = plot_df.dropna(subset=type_labels, how="all")
        if plot_df.empty:
            st.info(
                f"**NDFI {ndfi_view} by Type ($ Millions):** Disaggregated Schedule RC-C Memo 10 (`PV05`–`PV09`) "
                "and RC-L Item 1.e.(3) (`PV12`–`PV16`) are reported starting Q4 2024 by banks with ≥ $10B in assets."
            )
        else:
            latest_ndfi_eq = hist["ndfi_equity_pct"].dropna()
            latest_tot_exp = hist["ndfi_tot_exp_cap_pct"].dropna()
            title_notes = []
            if not latest_ndfi_eq.empty:
                title_notes.append(f"NDFI / Equity: {latest_ndfi_eq.iloc[-1]:.1f}%")
            if not latest_tot_exp.empty:
                title_notes.append(f"Total Exposure / Cap: {latest_tot_exp.iloc[-1]:.1f}%")
            suffix = f" — {' | '.join(title_notes)}" if title_notes else ""

            fig_ndfi_mix = px.line(
                plot_df, x="report_date", y=type_labels, markers=True,
                color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
                title=f"NDFI {ndfi_view} by Type ($ Millions){suffix}",
                labels={"value": "$ Millions", "report_date": "Quarter", "variable": "NDFI Type"},
            )
            fig_ndfi_mix.update_traces(line=dict(width=3), marker=dict(size=7))
            st.plotly_chart(style_sla_chart(fig_ndfi_mix), width="stretch")
            if show_notes:
                st.caption(f"💡 {CHART_NOTES['ndfi_mix']}")

    with sub_mgmt:
        st.markdown("#### Operational Discipline &amp; Management Execution Proxies")
        mg1, mg2 = st.columns(2)
        with mg1:
            plot_box(hist, "efficiency_pct", "Efficiency Ratio (%)", "Efficiency (%)", PASTEL_PRIMARY_PALETTE[2], [(EFFICIENCY_STRONG, "65% Strong", "dash", SLATE_BLUE), (EFFICIENCY_WEAK, "80% Weak", "dot", "#B91C1C")], note=CHART_NOTES["efficiency"], show_notes=show_notes)
        with mg2:
            plot_box(hist, "op_lev_pct", "Operating Leverage YoY (%)", "Op. Leverage (%)", PASTEL_PRIMARY_PALETTE[0], [(0.0, "0% Positive", "dash", CHARCOAL)], note=CHART_NOTES["op_lev"], show_notes=show_notes)

        st.divider()
        st.markdown("#### Supervisory Profile &amp; Formal Enforcement Actions (Consent Orders)")
        m_c1, m_c2, m_c3, m_c4 = st.columns(4)
        m_c1.metric("Primary Federal Supervisor", fed_reg)
        m_c2.metric("Charter Classification", charter_desc)
        m_c3.metric("FDIC Cert / RSSD", f"#{active_cert or 'N/A'} / {active_rssd}")
        m_c4.metric(
            "Open Enforcement Orders",
            f"{open_orders_cnt}",
            "Action Required" if open_orders_cnt > 0 else "None Open",
            delta_color="inverse" if open_orders_cnt > 0 else "normal",
        )

        st.caption(
            f"Bank-charter formal enforcement actions (Consent Orders, Cease & Desist Orders, Written Agreements, "
            f"and PCA Directives) issued directly to **{bank_meta['bank_name']}** by {fed_reg}, FDIC, or State supervisors. "
            f"Holding-company Federal Reserve actions are housed under the Parent Holding Company tab (LFI Pillar 3)."
        )

        if open_parent_frb_cnt > 0:
            st.warning(
                f"Parent Holding Company Notice: **{open_parent_frb_cnt} OPEN Federal Reserve (FRB) order(s)** "
                f"are active on the parent BHC — see **Parent Holding Company → LFI Pillar 3 (Governance, Controls & FRB Enforcement)**."
            )

        if not has_enforcement:
            st.info("No `enforcement_actions` table found yet in `public_monitor.db`.")
        elif bank_orders.empty:
            st.success(
                f"No open or historical bank-level formal enforcement actions recorded for **{bank_meta['bank_name']}** "
                f"(Cert #{active_cert})."
            )
        else:
            if open_orders_cnt > 0:
                st.error(f"ACTIVE BANK ENFORCEMENT ALERT: {open_orders_cnt} OPEN bank-level order(s) on file.")
            render_enforcement_table(bank_orders, key_prefix=f"bank_ea_{active_rssd}")

    with sub_e:
        e1, e2 = st.columns(2)
        with e1:
            plot_multi_box(hist, {"ppnr_pct": "PPNR / Assets (%)", "roa_pct": "Annualized ROA (%)"}, "Core Earnings Waterfall: PPNR vs. ROA (% of Assets)", "% of Assets", refs=[(PPNR_STRONG, "1.5% PPNR", "dot", SLATE_BLUE), (ROA_STRONG, "1.0% ROA", "dash", CHARCOAL), (ROA_BREAKEVEN, "0%", "dot", "#B91C1C")], note=CHART_NOTES["ppnr_roa"], show_notes=show_notes)
        with e2:
            plot_multi_box(hist, {"nim_pct": "Annualized NIM (%)", "cod_pct": "Cost of Deposits (%)"}, "Spread vs. Funding Cost: NIM & Cost of Deposits (%)", "Rate (%)", note=CHART_NOTES["nim_cod"], show_notes=show_notes)
        e3, e4 = st.columns(2)
        with e3:
            plot_box(hist, "rotce_pct", "Return on Tangible Common Equity — ROTCE (%)", "ROTCE (%)", PASTEL_PRIMARY_PALETTE[3], [(ROTCE_STRONG, "12% Strong", "dash", SLATE_BLUE), (ROTCE_HURDLE, "8% Hurdle", "dot", CHARCOAL)], note=CHART_NOTES["rotce"], show_notes=show_notes)
        with e4:
            plot_box(hist, "fee_inc_pct", "Fee Income Mix (%)", "Fee Income (%)", PASTEL_PRIMARY_PALETTE[4], note=CHART_NOTES["fee_inc"], show_notes=show_notes)

    with sub_l:
        l1, l2 = st.columns(2)
        with l1:
            plot_multi_box(hist, {"uninsured_pct": "Uninsured Deposits (%)", "nib_pct": "NIB Deposits (%)", "brokered_pct": "Brokered Deposits (%)"}, "Deposit Franchise & Stability (% of Total Deposits)", "% of Deposits", refs=[(UNINSURED_DEP_SEVERE, "50% Uninsured", "dash", "#B91C1C"), (NIB_CORE_BENCHMARK, "20% NIB Core", "dot", SLATE_BLUE)], note=CHART_NOTES["dep_franchise"], show_notes=show_notes)
        with l2:
            plot_multi_box(hist, {"liquid_ratio_pct": "Liquid Assets / Assets (%)", "fhlb_assets_pct": "FHLB Advances / Assets (%)"}, "Liquidity Cushion vs. FHLB Borrowing (% of Assets)", "% of Assets", refs=[(FHLB_ASSETS_WATCH, "15% FHLB", "dash", "#B91C1C"), (LIQUID_ASSETS_THIN, "12% Thin Liq", "dot", CHARCOAL)], note=CHART_NOTES["liq_fhlb"], show_notes=show_notes)
        l3, l4 = st.columns(2)
        with l3:
            plot_multi_box(hist, {"uninsured_m": "Uninsured Deposits ($M)", "liquid_m": "Liquid Assets ($M)"}, "Uninsured Deposits vs. Liquid Assets ($ Millions)", "$ Millions", note=CHART_NOTES["unins_vs_liq"], show_notes=show_notes)
        with l4:
            plot_box(hist, "ltd_pct", "Loans-to-Deposits Ratio (%)", "Loans / Deposits (%)", PASTEL_PRIMARY_PALETTE[2], [(LTD_STRETCH, "90% Stretch", "dash", SLATE_BLUE), (LTD_LOANED_UP, "100% Loaned-Up", "dot", CHARCOAL)], note=CHART_NOTES["ltd"], show_notes=show_notes)
        l5, l6 = st.columns(2)
        with l5:
            plot_multi_box(
                hist,
                {
                    "liq_unins_pct": "Total Liquid Assets / Uninsured (%)",
                    "unenc_liq_unins_pct": "Unencumbered Liq / Uninsured (%)",
                },
                "Run Coverage: Total vs. Unencumbered Liquidity / Uninsured (%)",
                "Coverage (%)",
                refs=[(100.0, "100% Full", "dash", SLATE_BLUE), (50.0, "50% Severe", "dot", "#B91C1C")],
                note="Unencumbered scales total securities MV by (1 − Pledged Share) on a consistent carrying-value basis (RCFD/RCON0416). Note that pre-pledging to FHLB or the Discount Window increases instant emergency borrowing capacity.",
                show_notes=show_notes,
            )
        with l6:
            plot_multi_box(hist, {"repos_m": "Repos / Liabilities ($M)", "rev_repos_m": "Reverse Repos / Assets ($M)"}, "Repurchase & Reverse Repurchase Agreements ($ Millions)", "$ Millions", note=CHART_NOTES["repos"], show_notes=show_notes)
        l7, l8 = st.columns(2)
        with l7:
            plot_box(
                hist,
                "pledged_sec_pct",
                "Pledged Securities / Total Securities Carrying Value (%)",
                "Pledged (%)",
                PASTEL_PRIMARY_PALETTE[3],
                [(50.0, "50% Pledged", "dash", SLATE_BLUE), (75.0, "75% Heavily Pledged", "dot", "#B91C1C")],
                note="Schedule RC-B Memo Item 1 (0416) / (AFS FV + HTM Amortized Cost). High pledging reflects public deposits, repos, or proactive FHLB/Discount Window collateral positioning.",
                show_notes=show_notes,
            )
        with l8:
            plot_multi_box(
                hist,
                {"ndfi_m": "Funded NDFI Loans ($M)", "ndfi_unused_m": "Unused NDFI Commitments ($M)"},
                "Contingent Draw Risk: NDFI Funded Loans vs. Unused Commitments ($ Millions)",
                "$ Millions",
                note=CHART_NOTES["ndfi_vol"],
                show_notes=show_notes,
            )

    with sub_s:
        s1, s2 = st.columns(2)
        with s1:
            plot_multi_box(hist, {"afs_gl_m": "AFS Unrealized G/L ($M)", "htm_gl_m": "HTM Unrealized G/L ($M)"}, "Unrealized AFS & HTM Securities Gain/Loss ($ Millions)", "Unrealized G/L ($M)", refs=[(0.0, "Zero Line", "dash", CHARCOAL)], note=CHART_NOTES["unrl_dollars"], show_notes=show_notes)
        with s2:
            plot_box(hist, "unrl_gl_cet1_pct", "Combined AFS + HTM Unrealized G/L (% of CET1 Capital)", "% of CET1 Capital", PASTEL_PRIMARY_PALETTE[4], [(UNRL_GL_CET1_WATCH, "-25% Watch", "dash", SLATE_BLUE), (UNRL_GL_CET1_SEVERE, "-50% Severe", "dot", CHARCOAL), (UNRL_GL_CET1_FULL_EROSION, "-100% Full", "dot", "#B91C1C")], note=CHART_NOTES["unrl_cet1"], show_notes=show_notes)
        plot_multi_box(hist, {"res_1_4_pct": "1–4 Family Residential Mortgages (% Assets)", "rmbs_pct": "RMBS (% Assets)"}, "Long-Duration Residential Exposure (% of Total Assets)", "% of Assets", refs=[(RES_DURATION_WATCH, "25% Watch", "dash", CHARCOAL)], note=CHART_NOTES["res_duration"], show_notes=show_notes)
