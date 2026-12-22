"""Zone 1: 4-Segment Brokered & Reciprocal Deposit Market Workstation (v6.4 — Axis Title Spacing & High-Contrast Canvas).

Enhancements in v6.4 (built non-destructively on v6.3):
  - Eliminates Plotly axis-title / tick-number overlap on all 4 Segment Frontier Charts:
      * Adds explicit `standoff=16` on both X-axis and Y-axis titles so the Y-axis title sits
        well to the left of tick numbers and the X-axis title sits clearly below tick labels.
      * Sets `automargin=True` on both axes, widens base margins (`l=68, b=58, r=16, t=66`),
        and increases chart height to 325px for crisp, uncrowded spacing.

Prior v6.3 Foundation:

Enhancements in v6.3 (built non-destructively on v6.2):
  - High-Contrast Typography Fix across the Segment Intelligence & Sizing Canvas and Playbook:
      * Injects scoped high-contrast CSS darkening `st.metric` labels/values/deltas, widget labels,
        slider ticks, and `st.caption` text to crisp dark slate/ink (`#0F172A` / `#1E293B`, opacity 1.0).
      * Passes `theme=None` to `st.plotly_chart` and explicitly sets dark `#0F172A` / `#111827`
        fonts on chart titles, axis titles, tick labels, legends, and boxed annotations so Streamlit
        never washes out Plotly labels.
      * Replaces faint `st.caption` outputs inside all 4 Segment Sizer boxes with crisp dark
        `#0F172A` narrative summaries.
      * Applies `style_workstation_table` + `ProgressColumn` to the State 2 Custom Execution Basket
        mini-table for consistent bold dark readability.

Prior v6.2 Foundation:

Enhancements in v6.2 (built non-destructively on v6.1):
  - Eliminates State 1 right-pane redundancy (0 rows checked): replaces the duplicate Top-10/25
    mini-table with a Segment Intelligence & Sizing Canvas tailored to each of the 4 markets:
      1. Segment-specific interactive Plotly Frontier Scatter Chart across the matching universe.
      2. Three actionable Cohort Bucket cards (bank counts & $B capacity across full universe).
      3. Interactive Placement / Program Sizer with tailored Calling List / Slate CSV export.
      4. Full-universe search-to-jump 12Q Dossier launcher.
  - Preserves State 2 (Custom Execution Basket, 2+ rows checked), State 3 (Single-Bank Deep
    Playbook, 1 row checked), Global Workspace Lens hooks, and 100% Public Zero-Leak parity.

Prior v6.1 & v6 Foundation:

Enhancements in v6.1 (built non-destructively on v6):
  - Global Workspace Lens hook (`src.config.lenses.resolve_lens` with safe public fallback):
    switching personas in Private auto-selects matching segment, Maker/Taker perspective, and
    column group while preserving 100% free 1-click local overrides.
  - Native Streamlit 1.66+ polish: `required=True` segmented controls (version-safe wrapper),
    `border=True` KPI cards, `divider=True` Master-Detail split-pane, native Markdown badges,
    and `ProgressColumn` visual bars on `Target Score` and `Recip. Cap Used (%)`.

Upgrades in v6 (Dec 2026):
  1. 4 Core Market Segment Presets (`st.segmented_control`):
       - 1. DTC Brokered CDs (Term)         -> Rollover wall <=1Y, NSFR < 100%, Funding Gap, L/D >= 85%
       - 2. Reciprocal & Sec. 902           -> Eliminates 70%–85% L/D dead zone; Untapped Sec. 902 Runway,
                                               Uninsured %, Pledged Sec %, RCONG803 Safe-Harbor Breach alert
       - 3. Sweep & Custodial (Sec. 901)    -> Strict durability gates (0 Orders, Texas <=35%, Adj. TCE >=7%),
                                               FDIC Proposed Rule FIL-69-2026 / Pub. L. 119-101 Sec. 901
                                               (<$10B assets, 20% of liabilities non-brokered custodial cap)
       - 4. Surplus Placers & Listing       -> Excess liquidity (L/D <=70%, Liquid >=20%), Deposit Surplus ($M)
  2. Full Live Universe (No 300-row cap) + SARGable B-Tree Indexed SQL (~10–20 ms across ~4,200+ banks).
  3. 3-State Dynamic Playbook Drawer (`st.dataframe(on_select="rerun", selection_mode="multi-row")`):
       - 0 Rows Checked  -> Auto-Ranked Optimal Target List (Top 10 / 25) + Calling List CSV Export
       - 2+ Rows Checked -> Custom Execution Basket Aggregator + Side-by-Side Comparison + Basket CSV
       - 1 Row Checked   -> Single-Bank Deep Playbook (Sec. 902 Tiered Cap Meter, Maker vs. Taker Plan,
                            1-Click Jump to Full 12Q Institution Dossier)
  4. Tier 1 Existing DB Columns & Phase 2B Diagnostic Proxies (Zero Schema Change Required):
       - Uninsured (%), Liq / Uninsured (%), Unenc. Liq / Unins (%), Pledged Sec. (%),
         After-Tax HTM Adj. TCE (%), NIB (%), CBLR/PCA Buffer (bps), Untapped Sec. 902 ($M),
         Sec. 901 Est. Cap ($M), plus clearly labeled `LCR Proxy (%) [Est]` & `NSFR Proxy (%) [Est]`.
  5. 100% Public-Safe: Zero proprietary CAMELS Z / SCOR / Merton DD columns; deploys cleanly to both
     `bank-monitor-dashboard` and `bank-monitor-public`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config.glossaries import BROKERED_DEPOSITS_GLOSSARY_MD
from src.config.thresholds import (
    ADJ_TCE_SEVERE,
    ADJ_TCE_WATCH,
    BROKERED_DEP_HIGH,
    BROKERED_DEP_WATCH,
    BROKERED_ROLLOVER_ACTIVE_M,
    BROKERED_ROLLOVER_STRONG_M,
    BROKERED_T1_LEV_BUFFER,
    CRE_CAP_GUIDANCE,
    FHLB_ASSETS_ACTIVE,
    FHLB_ASSETS_SEVERE,
    LIQ_TO_UNINSURED_SEVERE,
    LIQ_TO_UNINSURED_WATCH,
    LIQUID_ASSETS_SURPLUS_STRONG,
    LIQUID_ASSETS_THIN,
    LTD_LOANED_UP,
    LTD_STRETCH,
    LTD_SURPLUS_STRONG,
    PCA_T1_LEV_WELL_CAP,
    TEXAS_RATIO_SEVERE,
    TEXAS_RATIO_WATCH,
    UNINSURED_DEP_SEVERE,
    UNINSURED_DEP_WATCH,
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

try:
    from src.config.lenses import resolve_lens as _resolve_lens
except ImportError:
    _resolve_lens = None


def _segmented_required(label: str, options: list[str], default: str, key: str, **kwargs) -> str:
    """Version-safe `st.segmented_control` enforcing `required=True` on Streamlit 1.56+."""
    try:
        val = st.segmented_control(
            label, options=options, default=default, key=key, required=True, **kwargs
        )
    except TypeError:
        val = st.segmented_control(label, options=options, default=default, key=key, **kwargs)
    return val if val else default


def _columns_divided(spec, **kwargs):
    """Version-safe `st.columns(..., divider=True)` for Streamlit 1.66+."""
    try:
        return st.columns(spec, divider=True, **kwargs)
    except TypeError:
        return st.columns(spec, **kwargs)

# =============================================================================
# SEGMENT DEFINITIONS & STATUTORY CONSTANTS
# =============================================================================
SEG_DTC = "1. DTC Brokered CDs (Term)"
SEG_RECIP = "2. Reciprocal & Sec. 902"
SEG_SWEEP = "3. Sweep & Custodial (Sec. 901)"
SEG_SURPLUS = "4. Surplus Placers & Listing"

SEGMENT_OPTIONS = [SEG_DTC, SEG_RECIP, SEG_SWEEP, SEG_SURPLUS]

SEGMENT_META = {
    SEG_DTC: {
        "short": "dtc",
        "caption": (
            "Origination screen for loaned-up banks needing term DTC brokered CDs or facing <=1Y rollover walls "
            "(highlights NSFR Proxy < 100% banks with structural incentive to issue >1Y term CDs for 100% ASF credit)."
        ),
        "default_min_assets": 250,
        "default_max_assets": 25000,
        "default_max_texas": 50,
        "default_excl_orders": True,
        "default_col_group": "Optimal Overview",
        "maker_goal": "Identify healthy, Sec. 29-eligible borrowers paying top CD coupons with scheduled <=1Y refinancing demand.",
        "taker_goal": "Term out <=1Y maturity walls into 2–5Y DTC CDs to close NSFR < 100% gaps while preserving FHLB collateral lines.",
    },
    SEG_RECIP: {
        "short": "recip",
        "caption": (
            "Captures relationship banks across ALL L/D tiers (solving the 70%–85% L/D blind spot) with high uninsured deposits, "
            "heavy securities pledging, or active reciprocal books under the 2026 ROAD Act Sec. 902 tiered cap (up to $30B, CAMELS 1–3)."
        ),
        "default_min_assets": 250,
        "default_max_assets": 100000,
        "default_max_texas": 50,
        "default_excl_orders": True,
        "default_col_group": "Reciprocal & Sec. 902 / 901",
        "maker_goal": "Match reciprocal network deposits into clean banks (<80% Sec. 902 used, $0 RCONG803 breaches) with ample capacity.",
        "taker_goal": "Convert uninsured commercial/municipal deposits into non-brokered Sec. 902 reciprocal balances and free up pledged Treasuries/MBS.",
    },
    SEG_SWEEP: {
        "short": "sweep",
        "caption": (
            "Strict counterparty-durability screen for overnight brokered sweeps, wealth/trust programs, and qualifying custodial "
            "deposits under Pub. L. 119-101 Sec. 901 / FDIC Proposed Rule FIL-69-2026 (<$10B banks, up to 20% of liabilities, no placement fee)."
        ),
        "default_min_assets": 250,
        "default_max_assets": 10000,
        "default_max_texas": 35,
        "default_excl_orders": True,
        "default_col_group": "Capital, Liquidity & Credit",
        "maker_goal": "Onboard ultra-durable program banks (0 open orders, >=7% Adj. TCE, <=35% Texas, strong Tier 1 buffer) for multi-year sweep stability.",
        "taker_goal": "Qualify for non-brokered custodial/PPE sweep capacity (<$10B Sec. 901 20% cap) without triggering Section 29 rate caps.",
    },
    SEG_SURPLUS: {
        "short": "surplus",
        "caption": (
            "Screens deposit-rich, high-liquidity banks (low Loans/Deposits, strong liquid assets) positioned as one-way "
            "network placers, reciprocal liquidity partners, or institutional direct-CD buyers."
        ),
        "default_min_assets": 250,
        "default_max_assets": 0,
        "default_max_texas": 50,
        "default_excl_orders": True,
        "default_col_group": "Optimal Overview",
        "maker_goal": "Benchmark surplus-liquidity peers and locate cash-rich reciprocal or one-way deposit placement partners.",
        "taker_goal": "Identify deposit-surplus regional banks for reciprocal balancing, correspondent funding, or competitive deposit pricing intel.",
    },
}


# =============================================================================
# DIAGNOSTIC PROXY & OPTIMAL TARGET SCORING ENGINE (IN-MEMORY, 100% PUBLIC)
# =============================================================================
def _compute_derived_workstation_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Computes Tier 1 derived fields, Phase 2B LCR/NSFR [Est] proxies, and Sec. 901/902 runway."""
    out = df.copy()
    if out.empty:
        return out

    def _num(col: str, default: float = np.nan) -> pd.Series:
        if col in out.columns:
            return pd.to_numeric(out[col], errors="coerce")
        return pd.Series(default, index=out.index, dtype="float64")

    assets_m = _num("Assets ($M)").replace(0, np.nan)
    liab_m = _num("_liabilities_m").clip(lower=0.0)
    dep_m = _num("Deposits ($M)").fillna(0.0).clip(lower=0.0)
    loans_m = _num("_loans_m").fillna(0.0).clip(lower=0.0)
    unins_m = _num("_uninsured_m").fillna(dep_m * (_num("Uninsured (%)").fillna(25.0) / 100.0))
    unins_m = unins_m.clip(lower=0.0, upper=dep_m)
    ins_m = (dep_m - unins_m).clip(lower=0.0)

    # 1. Untapped Sec. 902 Runway ($M) & Deposit Surplus ($M)
    recip_cap_m = _num("Recip. Cap ($M)").fillna(0.0).clip(lower=0.0)
    tot_recip_m = _num("Total Reciprocal ($M)").fillna(0.0).clip(lower=0.0)
    out["Untapped Sec. 902 ($M)"] = (recip_cap_m - tot_recip_m).clip(lower=0.0).round(1)
    out["Deposit Surplus ($M)"] = (dep_m - loans_m).clip(lower=0.0).round(1)
    out["_unused902_to_unins_pct"] = (
        (out["Untapped Sec. 902 ($M)"] / unins_m.replace(0, np.nan)) * 100.0
    ).clip(0.0, 350.0).round(1)

    # 2. Section 901 Qualifying Custodial Est. Cap ($M): 20% of Liabilities for IDIs < $10B
    is_sec901 = assets_m < 10000.0
    out["Sec. 901 Eligible"] = np.where(is_sec901, "Yes (<$10B)", "No (>=$10B)")
    out["Sec. 901 Cap ($M)"] = np.where(is_sec901, (liab_m * 0.20).round(1), np.nan)

    # 3. CBLR / PCA Tier 1 Leverage Cushion (bps)
    t1_lev = _num("Tier 1 Lev (%)")
    is_cblr = out["Capital Framework"].astype(str).str.contains("CBLR", na=False)
    floor_pct = np.where(is_cblr, 8.0, 5.0)
    out["T1 Buffer (bps)"] = ((t1_lev - floor_pct) * 100.0).round(0)

    # 4. Simplified Basel III Call Report Proxies: LCR Proxy (%) [Est] & NSFR Proxy (%) [Est]
    #    Explicitly labeled [Est]; kept strictly diagnostic (never overwrites Liq/Uninsured).
    liq_m = _num("_liquid_m").fillna(0.0).clip(lower=0.0)
    unenc_m = _num("_unenc_liquid_m")
    hqla_base_m = unenc_m.where(unenc_m.notna(), liq_m).clip(lower=0.0)
    hqla_est_m = hqla_base_m * 0.92  # Blended L1/L2A haircut

    brok_m = _num("Brokered ($M)").fillna(0.0).clip(lower=0.0)
    brok_1y_m = _num("Brok. Mat ≤1Y ($M)")
    brok_out_m = np.where(brok_1y_m.notna(), brok_1y_m.fillna(0.0) * 0.50, brok_m * 0.25)

    fhlb_m = (_num("FHLB / Assets (%)").fillna(0.0).clip(lower=0.0) / 100.0) * assets_m.fillna(0.0)
    repos_m = _num("_repos_m").fillna(0.0).clip(lower=0.0)
    ndfi_u_m = _num("_ndfi_unused_m").fillna(0.0).clip(lower=0.0)

    outflows_30d_m = (
        0.05 * ins_m
        + 0.35 * unins_m
        + brok_out_m
        + 0.25 * repos_m
        + 0.10 * ndfi_u_m
    ).replace(0, np.nan)
    out["LCR Proxy (%) [Est]"] = ((hqla_est_m / outflows_30d_m) * 100.0).clip(0.0, 500.0).round(0)

    cap_m = _num("_tier1_cap_m").combine_first(_num("_equity_m")).fillna(0.0).clip(lower=0.0)
    asf_m = cap_m + 0.92 * ins_m + 0.50 * unins_m + 0.50 * brok_m + 0.50 * fhlb_m

    res_1_4_m = _num("_res_1_4_m").fillna(0.0).clip(lower=0.0).clip(upper=loans_m)
    other_loans_m = (loans_m - res_1_4_m).clip(lower=0.0)
    other_assets_m = (assets_m.fillna(0.0) - hqla_base_m - loans_m).clip(lower=0.0)
    rsf_m = (0.10 * hqla_base_m + 0.65 * res_1_4_m + 0.85 * other_loans_m + 1.00 * other_assets_m).replace(0, np.nan)
    out["NSFR Proxy (%) [Est]"] = ((asf_m / rsf_m) * 100.0).clip(0.0, 300.0).round(0)

    return out


def _score_optimal_targets(df: pd.DataFrame, segment: str) -> pd.DataFrame:
    """Computes a transparent 0–100 segment-specific Optimal Target Score and guardrail pass flag.

    Safety guardrails (0 Open Orders, Sec. 29 Well-Cap with cushion, clean Texas Ratio,
    no RCONG803 safe-harbor breach for Reciprocal) strictly gate the Optimal Target List so
    distressed institutions never float to the top of commercial calling lists.
    """
    out = df.copy()
    if out.empty:
        out["Target Score"] = pd.Series(dtype="float64")
        out["_guardrail_pass"] = pd.Series(dtype="bool")
        return out

    def _pct(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
        s = pd.to_numeric(series, errors="coerce")
        if s.notna().sum() <= 1:
            return pd.Series(0.5, index=out.index)
        r = s.rank(pct=True, ascending=higher_is_better)
        return r.fillna(0.5)

    eo = pd.to_numeric(out["Open Orders"], errors="coerce").fillna(0)
    tx = pd.to_numeric(out["Texas Ratio (%)"], errors="coerce").fillna(0)
    t1_buf = pd.to_numeric(out["T1 Buffer (bps)"], errors="coerce").fillna(-999)
    is_cblr = out["Capital Framework"].astype(str).str.contains("CBLR", na=False)
    min_buf = np.where(is_cblr, 50.0, 100.0)
    brecip = pd.to_numeric(out["Brokered Recip ($M)"], errors="coerce").fillna(0)
    atce = pd.to_numeric(out["Adj. TCE (%)"], errors="coerce")
    unrl = pd.to_numeric(out["Unrl G/L / CET1 (%)"], errors="coerce")

    base_safe = (eo == 0) & (t1_buf >= min_buf) & (tx <= 50.0)

    if segment == SEG_DTC:
        brok_pct = pd.to_numeric(out["Brokered / Dep (%)"], errors="coerce").fillna(0)
        sweet_spot = np.where((brok_pct >= 1.0) & (brok_pct <= 15.0), 1.0, np.where(brok_pct <= 20.0, 0.65, 0.20))
        nsfr_bonus = np.where(pd.to_numeric(out["NSFR Proxy (%) [Est]"], errors="coerce") < 100.0, 1.0, 0.35)
        raw = (
            0.30 * _pct(out["Brok. Mat ≤1Y ($M)"], True)
            + 0.25 * _pct(out["Funding Gap ($M)"].clip(lower=0), True)
            + 0.15 * _pct(out["Loans / Dep (%)"], True)
            + 0.15 * pd.Series(nsfr_bonus, index=out.index)
            + 0.15 * pd.Series(sweet_spot, index=out.index)
        )
        guardrail = base_safe
    elif segment == SEG_RECIP:
        raw = (
            0.35 * _pct(out["Untapped Sec. 902 ($M)"], True)
            + 0.30 * _pct(out["Uninsured (%)"], True)
            + 0.20 * _pct(out["Pledged Sec. (%)"], True)
            + 0.15 * _pct(out["T1 Buffer (bps)"], True)
        )
        guardrail = base_safe & (brecip <= 0.0)
    elif segment == SEG_SWEEP:
        s901_bonus = np.where(out["Sec. 901 Eligible"] == "Yes (<$10B)", 1.0, 0.45)
        raw = (
            0.30 * _pct(out["Adj. TCE (%)"], True)
            + 0.25 * _pct(out["T1 Buffer (bps)"], True)
            + 0.20 * _pct(out["Liq / Unins (%)"], True)
            + 0.15 * _pct(out["Texas Ratio (%)"], False)
            + 0.10 * pd.Series(s901_bonus, index=out.index)
        )
        guardrail = (
            base_safe
            & (tx <= 35.0)
            & (atce.isna() | (atce >= 7.0))
            & (unrl.isna() | (unrl > -25.0))
        )
    else:  # SEG_SURPLUS
        raw = (
            0.35 * _pct(out["Deposit Surplus ($M)"], True)
            + 0.25 * _pct(out["Liquid / Assets (%)"], True)
            + 0.20 * _pct(out["Total Reciprocal ($M)"], True)
            + 0.20 * _pct(out["Loans / Dep (%)"], False)
        )
        guardrail = base_safe

    # Penalize banks failing guardrails by -35 pts so clean targets always lead
    score = (raw * 100.0) - np.where(guardrail, 0.0, 35.0)
    out["Target Score"] = score.clip(0.0, 100.0).round(1)
    out["_guardrail_pass"] = guardrail
    return out


# =============================================================================
# PAGE HEADER & SEGMENT SELECTOR
# =============================================================================
st.markdown(
    f'<div class="sla-section-title">{ICON_TARGET}Brokered &amp; Reciprocal Deposit Market Workstation '
    f'(4-Segment Dual-Perspective)</div>',
    unsafe_allow_html=True,
)

# High-contrast label & canvas typography overrides (prevents faint gray labels/deltas/captions)
st.markdown(
    """
    <style>
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricLabel"] label {
        color: #0F172A !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }
    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        color: #0F172A !important;
        font-weight: 800 !important;
    }
    [data-testid="stMetricDelta"],
    [data-testid="stMetricDelta"] div,
    [data-testid="stMetricDelta"] svg {
        color: #1E293B !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label {
        color: #0F172A !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #1E293B !important;
        opacity: 1 !important;
    }
    [data-testid="stTickBarMin"],
    [data-testid="stTickBarMax"],
    [data-testid="stThumbValue"] {
        color: #0F172A !important;
        font-weight: 600 !important;
        opacity: 1 !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #94A3B8 !important;
    }
    </style>
    """,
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

# Tier-1 Global Workspace Lens Hook (Private) with zero-dependency Public fallback
_raw_lens = st.session_state.get("sla_workspace_lens")
_lens_profile = _resolve_lens(_raw_lens) if (_resolve_lens is not None and _raw_lens) else None
_active_lens_key = _lens_profile.key if _lens_profile is not None else "__PUBLIC__"

_lens_seg_default = (
    _lens_profile.page5_default_segment
    if (_lens_profile is not None and _lens_profile.page5_default_segment in SEGMENT_OPTIONS)
    else SEG_DTC
)
_lens_persp_default = (
    _lens_profile.page5_default_perspective
    if (_lens_profile is not None and _lens_profile.page5_default_perspective in ("Deposit Maker (Placer)", "Deposit Taker (Issuer)"))
    else "Deposit Maker (Placer)"
)
_lens_col_default = (
    _lens_profile.page5_default_col_group
    if _lens_profile is not None
    else SEGMENT_META[_lens_seg_default]["default_col_group"]
)

# Snap local Page 5 defaults ONLY when the global Workspace Lens changes (preserves local overrides!)
if st.session_state.get("_bd_v6_applied_lens") != _active_lens_key:
    st.session_state["_bd_v6_applied_lens"] = _active_lens_key
    st.session_state["bd_v6_segment"] = _lens_seg_default
    st.session_state["bd_v6_perspective"] = _lens_persp_default
    _def_short = SEGMENT_META[_lens_seg_default]["short"]
    st.session_state[f"bd_v6_colgroup_{_def_short}"] = _lens_col_default

if _lens_profile is not None and _lens_profile.key != "Full Platform":
    st.markdown(
        f":blue-badge[{_lens_profile.short_label} Lens] &nbsp; "
        f"<span style='font-size:0.80rem;color:#0F172A;font-weight:500;'>{_lens_profile.liquidity_lead_note}</span>",
        unsafe_allow_html=True,
    )

top_seg_col, top_persp_col = st.columns([2.6, 1.15], vertical_alignment="bottom")
with top_seg_col:
    active_segment = _segmented_required(
        "Core Wholesale Deposit Market Segment",
        options=SEGMENT_OPTIONS,
        default=_lens_seg_default,
        key="bd_v6_segment",
    )

with top_persp_col:
    playbook_perspective = _segmented_required(
        "Playbook Perspective",
        options=["Deposit Maker (Placer)", "Deposit Taker (Issuer)"],
        default=_lens_persp_default,
        key="bd_v6_perspective",
    )

seg_meta = SEGMENT_META[active_segment]
seg_key = seg_meta["short"]
is_maker = playbook_perspective.startswith("Deposit Maker")
st.caption(seg_meta["caption"])

# =============================================================================
# COMPACT FILTER BAR + SEGMENT-SPECIFIC 1-CLICK TOGGLES
# =============================================================================
fc1, fc2, fc3, fc4, fc5 = st.columns([1.05, 1.0, 1.0, 1.15, 1.25])
with fc1:
    b_selected_q = st.selectbox("Reporting Quarter", quarters, index=0, key="bd_v6_q")
with fc2:
    b_min_assets = st.number_input(
        "Min Assets ($M)",
        min_value=0,
        value=int(seg_meta["default_min_assets"]),
        step=50,
        key=f"bd_v6_min_a_{seg_key}",
    )
with fc3:
    b_max_assets = st.number_input(
        "Max Assets ($M, 0=No Cap)",
        min_value=0,
        value=int(seg_meta["default_max_assets"]),
        step=500,
        key=f"bd_v6_max_a_{seg_key}",
    )
with fc4:
    b_state = st.selectbox("State", ["All States"] + states_list, index=0, key="bd_v6_state")
with fc5:
    b_pca_gate = st.selectbox(
        "FDIC Sec. 29 / CBLR (8%) Gate",
        [
            "Well-Capitalized Only (Basel >=5% | CBLR >8%)",
            "Include Adequately Cap / CBLR Grace",
            "All Institutions (No PCA Filter)",
        ],
        index=0,
        key=f"bd_v6_pca_{seg_key}",
    )

# Second compact row: segment-tailored sliders + popover for advanced guardrails
sc1, sc2, sc3, sc4 = st.columns([1.35, 1.35, 1.25, 1.25], vertical_alignment="bottom")

b_brok_range = (0.0, 100.0)
b_ltd_min = 0
b_ltd_max = 999
b_min_liq = 0
b_min_unins = 0
b_min_pledged = 0
b_min_atce = -100.0
only_nsfr_lt100 = False
only_rcong803_breach = False
only_sec901_lt10b = False
only_active_network = False

if active_segment == SEG_DTC:
    with sc1:
        b_ltd_min = st.slider("Min Loans / Deposits (%)", 0, 130, 85, 5, key="bd_v6_dtc_ltd")
    with sc2:
        b_brok_range = st.slider("Brokered / Deposits (%)", 0.0, 100.0, (0.0, 20.0), 1.0, key="bd_v6_dtc_brok")
    with sc3:
        only_nsfr_lt100 = st.toggle("Only NSFR Proxy < 100% (>1Y CD Need)", value=False, key="bd_v6_dtc_nsfr")
    sort_options = [
        "Optimal Target Score (High)",
        "Brokered Maturing <=1Y ($M) (High)",
        "Funding Gap ($M) (High)",
        "NSFR Proxy [Est] (Low)",
        "Loans / Deposits (%) (High)",
        "Cost of Deposits (%) (High)",
        "FHLB / Assets (%) (High)",
    ]
elif active_segment == SEG_RECIP:
    with sc1:
        b_min_unins = st.slider("Min Uninsured Deposits (%)", 0, 80, 30, 5, key="bd_v6_rec_unins")
    with sc2:
        b_min_pledged = st.slider("OR Min Pledged Sec. (%)", 0, 90, 40, 5, key="bd_v6_rec_plg")
    with sc3:
        only_rcong803_breach = st.toggle("Only RCONG803 > $0 (Safe-Harbor Breach)", value=False, key="bd_v6_rec_breach")
    sort_options = [
        "Optimal Target Score (High)",
        "Untapped Sec. 902 ($M) (High)",
        "Total Reciprocal ($M) (High)",
        "Recip. Cap Used (%) (High)",
        "Uninsured Deposits (%) (High)",
        "Pledged Securities (%) (High)",
    ]
elif active_segment == SEG_SWEEP:
    with sc1:
        b_min_atce = st.slider("Min After-Tax Adj. TCE (%)", 0.0, 15.0, 7.0, 0.5, key="bd_v6_swp_atce")
    with sc2:
        only_sec901_lt10b = st.toggle("Sec. 901 Eligible Only (<$10B Assets)", value=True, key="bd_v6_swp_901")
    with sc3:
        b_min_liq = st.slider("Min Liquid / Assets (%)", 0, 50, 12, 2, key="bd_v6_swp_liq")
    sort_options = [
        "Optimal Target Score (High)",
        "After-Tax Adj. TCE (%) (High)",
        "T1 Buffer (bps) (High)",
        "Sec. 901 Cap ($M) (High)",
        "Liq / Uninsured (%) (High)",
        "Assets ($M) (High)",
    ]
else:  # SEG_SURPLUS
    with sc1:
        b_ltd_max = st.slider("Max Loans / Deposits (%)", 20, 100, 70, 5, key="bd_v6_sur_ltd")
    with sc2:
        b_min_liq = st.slider("Min Liquid / Assets (%)", 0, 60, 20, 5, key="bd_v6_sur_liq")
    with sc3:
        only_active_network = st.toggle("Only Active Reciprocal / Brokered", value=False, key="bd_v6_sur_net")
    sort_options = [
        "Optimal Target Score (High)",
        "Deposit Surplus ($M) (High)",
        "Total Reciprocal ($M) (High)",
        "Liquid / Assets (%) (High)",
        "Loans / Deposits (%) (Low)",
        "Deposits ($M) (High)",
    ]

with sc4:
    with st.popover("Guardrails & Ranking", width="stretch"):
        b_sort = st.selectbox("Rank Full Table By", sort_options, index=0, key=f"bd_v6_sort_{seg_key}")
        b_max_texas = st.slider(
            "Max Texas Ratio Guardrail (%)",
            10,
            200,
            int(seg_meta["default_max_texas"]),
            5,
            key=f"bd_v6_tx_{seg_key}",
        )
        b_exclude_open_ea = st.checkbox(
            "Exclude Open Regulatory Orders (Sec. 29 Guardrail)",
            value=bool(seg_meta["default_excl_orders"]),
            key=f"bd_v6_excl_ea_{seg_key}",
        )
        b_search = st.text_input(
            "Quick Search Bank Name or Cert #",
            value="",
            placeholder="e.g. Western Alliance or 57512",
            key=f"bd_v6_search_{seg_key}",
        )


# =============================================================================
# SARGABLE SQLITE QUERY (RETURNS ALL MATCHING BANKS — NO 300-ROW TRUNCATION)
# =============================================================================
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

_fallback_cap_k = """
CASE WHEN m.report_date >= '2026-07-11' THEN
    MIN(
        30000000.0,
        MIN(MAX(COALESCE(m.total_liabilities, 0.0), 0.0), 1000000.0) * 0.50
      + MIN(MAX(COALESCE(m.total_liabilities, 0.0) - 1000000.0, 0.0), 9000000.0) * 0.40
      + MAX(COALESCE(m.total_liabilities, 0.0) - 10000000.0, 0.0) * 0.30
    )
ELSE
    MIN(5000000.0, MAX(COALESCE(m.total_liabilities, 0.0), 0.0) * 0.20)
END
"""

recip_cap_sql = safe_col_sql(
    avail_cols,
    "reciprocal_general_cap",
    "ROUND(m.reciprocal_general_cap / 1000.0, 1)",
    f"ROUND(({_fallback_cap_k}) / 1000.0, 1)",
)
recip_util_sql = safe_col_sql(
    avail_cols,
    "reciprocal_cap_utilization",
    "ROUND(m.reciprocal_cap_utilization * 100.0, 1)",
    f"ROUND((m.reciprocal_deposits / NULLIF({_fallback_cap_k}, 0)) * 100.0, 1)"
    if "reciprocal_deposits" in avail_cols
    else "NULL",
)
adj_tce_sql = safe_col_sql(
    avail_cols,
    "adj_tce_ratio",
    "ROUND(m.adj_tce_ratio * 100.0, 2)",
    "ROUND(((COALESCE(m.tangible_equity, m.total_equity) + 0.79 * COALESCE(m.htm_unrealized_gl, 0)) "
    "/ NULLIF(m.total_assets - COALESCE(m.intangible_assets, 0), 0)) * 100.0, 2)",
)
unrl_sql = safe_col_sql(
    avail_cols,
    "unrealized_gl_to_cet1",
    "ROUND(m.unrealized_gl_to_cet1 * 100.0, 1)",
    "ROUND(((m.afs_unrealized_gl + m.htm_unrealized_gl) / NULLIF(COALESCE(NULLIF(m.cet1_capital, 0), m.tier1_capital), 0)) * 100.0, 1)",
)
liq_unins_sql = safe_col_sql(
    avail_cols,
    "liq_to_uninsured",
    "ROUND(m.liq_to_uninsured * 100.0, 0)",
    "ROUND((m.liquid_assets / NULLIF(m.uninsured_deposits, 0)) * 100.0, 0)",
)

where_clauses: list[str] = [
    "m.report_date = ?",
    "m.total_assets >= ?",
    "COALESCE(m.texas_ratio * 100.0, 0.0) <= ?",
]
params: list[object] = [b_selected_q, float(b_min_assets) * 1000.0, float(b_max_texas)]

if b_max_assets > 0:
    where_clauses.append("m.total_assets <= ?")
    params.append(float(b_max_assets) * 1000.0)

if active_segment == SEG_DTC:
    where_clauses.append("COALESCE(m.loans_to_deposits * 100.0, 0.0) >= ?")
    where_clauses.append("COALESCE(m.brokered_ratio * 100.0, 0.0) BETWEEN ? AND ?")
    params.extend([float(b_ltd_min), float(b_brok_range[0]), float(b_brok_range[1])])
elif active_segment == SEG_RECIP:
    if only_rcong803_breach and "brokered_reciprocal_deposits" in avail_cols:
        where_clauses.append("COALESCE(m.brokered_reciprocal_deposits, 0.0) > 0.0")
    else:
        or_parts = ["COALESCE(m.uninsured_ratio * 100.0, 0.0) >= ?"]
        params.append(float(b_min_unins))
        if "pledged_sec_ratio" in avail_cols:
            or_parts.append("COALESCE(m.pledged_sec_ratio * 100.0, 0.0) >= ?")
            params.append(float(b_min_pledged))
        if "reciprocal_deposits" in avail_cols:
            or_parts.append("COALESCE(m.reciprocal_deposits, 0.0) > 0.0")
        where_clauses.append(f"({' OR '.join(or_parts)})")
elif active_segment == SEG_SWEEP:
    if only_sec901_lt10b:
        where_clauses.append("m.total_assets < 10000000.0")
    where_clauses.append("COALESCE(m.liquid_assets_ratio * 100.0, 0.0) >= ?")
    params.append(float(b_min_liq))
    if "adj_tce_ratio" in avail_cols and b_min_atce > 0:
        where_clauses.append("COALESCE(m.adj_tce_ratio * 100.0, 0.0) >= ?")
        params.append(float(b_min_atce))
else:  # SEG_SURPLUS
    where_clauses.append("COALESCE(m.loans_to_deposits * 100.0, 999.0) <= ?")
    where_clauses.append("COALESCE(m.liquid_assets_ratio * 100.0, 0.0) >= ?")
    params.extend([float(b_ltd_max), float(b_min_liq)])
    if only_active_network:
        if "reciprocal_deposits" in avail_cols:
            where_clauses.append("(COALESCE(m.reciprocal_deposits, 0.0) > 0.0 OR COALESCE(m.brokered_deposits, 0.0) > 0.0)")
        else:
            where_clauses.append("COALESCE(m.brokered_deposits, 0.0) > 0.0")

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
            SELECT cert_number AS cert_num,
                   COUNT(*) AS open_order_cnt,
                   GROUP_CONCAT(DISTINCT regulator) AS order_agencies
            FROM enforcement_actions
            WHERE UPPER(status) = 'OPEN'
              AND UPPER(COALESCE(entity_level, 'Bank')) = 'BANK'
              AND cert_number IS NOT NULL
              {role_filter}
            GROUP BY cert_number
        ) ea ON b.cert_number = ea.cert_num
    """
    ea_select_sql = 'COALESCE(ea.open_order_cnt, 0) AS "Open Orders", ea.order_agencies AS "Order Agency",'
    if b_exclude_open_ea:
        where_clauses.append("COALESCE(ea.open_order_cnt, 0) = 0")

b_sql = f"""
    SELECT m.rssd_id AS _rssd_id,
           b.cert_number AS "FDIC Cert",
           b.bank_name AS "Bank Name",
           b.state AS "State",
           {fw_label_sql} AS "Capital Framework",
           {ea_select_sql}
           ROUND(m.total_assets / 1000.0, 1) AS "Assets ($M)",
           ROUND(m.total_deposits / 1000.0, 1) AS "Deposits ($M)",
           ROUND(m.loans_to_deposits * 100.0, 1) AS "Loans / Dep (%)",
           {safe_col_sql(avail_cols, "funding_gap", "ROUND(m.funding_gap / 1000.0, 1)", "ROUND((m.total_loans - m.total_deposits) / 1000.0, 1)")} AS "Funding Gap ($M)",
           ROUND(m.brokered_deposits / 1000.0, 1) AS "Brokered ($M)",
           ROUND(m.brokered_ratio * 100.0, 1) AS "Brokered / Dep (%)",
           {safe_col_sql(avail_cols, "brokered_mat_le_1yr", "ROUND(m.brokered_mat_le_1yr / 1000.0, 1)")} AS "Brok. Mat ≤1Y ($M)",
           {safe_col_sql(avail_cols, "reciprocal_deposits", "ROUND(m.reciprocal_deposits / 1000.0, 1)")} AS "Total Reciprocal ($M)",
           {recip_cap_sql} AS "Recip. Cap ($M)",
           {recip_util_sql} AS "Recip. Cap Used (%)",
           {safe_col_sql(avail_cols, "brokered_reciprocal_deposits", "ROUND(m.brokered_reciprocal_deposits / 1000.0, 1)")} AS "Brokered Recip ($M)",
           {safe_col_sql(avail_cols, "reciprocal_to_deposits", "ROUND(m.reciprocal_to_deposits * 100.0, 1)")} AS "Reciprocal / Dep (%)",
           ROUND(m.uninsured_ratio * 100.0, 1) AS "Uninsured (%)",
           {liq_unins_sql} AS "Liq / Unins (%)",
           {safe_col_sql(avail_cols, "unenc_liq_to_uninsured", "ROUND(m.unenc_liq_to_uninsured * 100.0, 0)")} AS "Unenc. Liq / Unins (%)",
           {safe_col_sql(avail_cols, "pledged_sec_ratio", "ROUND(m.pledged_sec_ratio * 100.0, 1)")} AS "Pledged Sec. (%)",
           {safe_col_sql(avail_cols, "nib_to_deposits", "ROUND(m.nib_to_deposits * 100.0, 1)")} AS "NIB / Dep (%)",
           {safe_col_sql(avail_cols, "cost_of_deposits", "ROUND(m.cost_of_deposits * 100.0, 2)")} AS "Cost of Dep (%)",
           {safe_col_sql(avail_cols, "deposit_growth_yoy", "ROUND(m.deposit_growth_yoy * 100.0, 1)")} AS "Dep Growth YoY (%)",
           {safe_col_sql(avail_cols, "fhlb_to_assets", "ROUND(m.fhlb_to_assets * 100.0, 1)")} AS "FHLB / Assets (%)",
           ROUND(m.liquid_assets_ratio * 100.0, 1) AS "Liquid / Assets (%)",
           ROUND(m.tier1_leverage_ratio * 100.0, 2) AS "Tier 1 Lev (%)",
           {adj_tce_sql} AS "Adj. TCE (%)",
           ROUND(m.texas_ratio * 100.0, 1) AS "Texas Ratio (%)",
           ROUND(m.cre_to_tier1_plus_acl * 100.0, 0) AS "CRE / Cap (%)",
           {unrl_sql} AS "Unrl G/L / CET1 (%)",
           -- Hidden raw helper columns ($M) for exact in-memory LCR/NSFR proxy & Sec. 901 cap
           m.total_liabilities / 1000.0 AS _liabilities_m,
           m.total_loans / 1000.0 AS _loans_m,
           m.uninsured_deposits / 1000.0 AS _uninsured_m,
           m.liquid_assets / 1000.0 AS _liquid_m,
           {safe_col_sql(avail_cols, "unencumbered_liquid_assets", "m.unencumbered_liquid_assets / 1000.0")} AS _unenc_liquid_m,
           {safe_col_sql(avail_cols, "repos", "m.repos / 1000.0")} AS _repos_m,
           {safe_col_sql(avail_cols, "ndfi_unused_commitments", "m.ndfi_unused_commitments / 1000.0")} AS _ndfi_unused_m,
           m.tier1_capital / 1000.0 AS _tier1_cap_m,
           m.total_equity / 1000.0 AS _equity_m,
           {safe_col_sql(avail_cols, "res_1_4_mortgages", "m.res_1_4_mortgages / 1000.0")} AS _res_1_4_m
    FROM quarterly_metrics m
    JOIN banks b ON m.rssd_id = b.rssd_id
    {ea_join_sql}
    WHERE {" AND ".join(where_clauses)}
"""

raw_df = run_query(b_sql, tuple(params))
broker_df = _compute_derived_workstation_fields(raw_df)

# Post-query in-memory refinements (NSFR toggle, quick text search)
if not broker_df.empty:
    if only_nsfr_lt100:
        broker_df = broker_df[pd.to_numeric(broker_df["NSFR Proxy (%) [Est]"], errors="coerce") < 100.0].copy()
    if b_search.strip():
        qtxt = b_search.strip().lower()
        name_hit = broker_df["Bank Name"].astype(str).str.lower().str.contains(qtxt, na=False)
        cert_hit = broker_df["FDIC Cert"].astype(str).str.contains(qtxt, na=False)
        broker_df = broker_df[name_hit | cert_hit].copy()

broker_df = _score_optimal_targets(broker_df, active_segment)

# Apply selected ranking order & reset index cleanly so multi-row selection indices match 1:1
sort_col_map: dict[str, tuple[str, bool]] = {
    "Optimal Target Score (High)": ("Target Score", False),
    "Brokered Maturing <=1Y ($M) (High)": ("Brok. Mat ≤1Y ($M)", False),
    "Funding Gap ($M) (High)": ("Funding Gap ($M)", False),
    "NSFR Proxy [Est] (Low)": ("NSFR Proxy (%) [Est]", True),
    "Loans / Deposits (%) (High)": ("Loans / Dep (%)", False),
    "Loans / Deposits (%) (Low)": ("Loans / Dep (%)", True),
    "Cost of Deposits (%) (High)": ("Cost of Dep (%)", False),
    "FHLB / Assets (%) (High)": ("FHLB / Assets (%)", False),
    "Untapped Sec. 902 ($M) (High)": ("Untapped Sec. 902 ($M)", False),
    "Total Reciprocal ($M) (High)": ("Total Reciprocal ($M)", False),
    "Recip. Cap Used (%) (High)": ("Recip. Cap Used (%)", False),
    "Uninsured Deposits (%) (High)": ("Uninsured (%)", False),
    "Pledged Securities (%) (High)": ("Pledged Sec. (%)", False),
    "After-Tax Adj. TCE (%) (High)": ("Adj. TCE (%)", False),
    "T1 Buffer (bps) (High)": ("T1 Buffer (bps)", False),
    "Sec. 901 Cap ($M) (High)": ("Sec. 901 Cap ($M)", False),
    "Liq / Uninsured (%) (High)": ("Liq / Unins (%)", False),
    "Assets ($M) (High)": ("Assets ($M)", False),
    "Deposit Surplus ($M) (High)": ("Deposit Surplus ($M)", False),
    "Liquid / Assets (%) (High)": ("Liquid / Assets (%)", False),
    "Deposits ($M) (High)": ("Deposits ($M)", False),
}

if not broker_df.empty:
    s_col, s_asc = sort_col_map.get(b_sort, ("Target Score", False))
    if s_col in broker_df.columns:
        broker_df = broker_df.sort_values(
            by=[s_col, "Assets ($M)"],
            ascending=[s_asc, False],
            na_position="last",
        ).reset_index(drop=True)
    else:
        broker_df = broker_df.reset_index(drop=True)

# =============================================================================
# SEGMENT-AWARE TOP 4 KPI SUMMARY STRIP (FULL MATCHING UNIVERSE)
# =============================================================================
k1, k2, k3, k4 = st.columns(4)
n_total = len(broker_df)
n_optimal_pass = int(broker_df["_guardrail_pass"].sum()) if not broker_df.empty else 0

k1.metric(
    "Full Matching Universe",
    f"{n_total:,} Banks",
    f"{n_optimal_pass:,} pass all safety guardrails" if n_total else None,
    delta_color="off",
    border=True,
)

if not broker_df.empty:
    if active_segment == SEG_DTC:
        pos_gap_b = broker_df["Funding Gap ($M)"].clip(lower=0).sum() / 1000.0
        mat_1y_b = broker_df["Brok. Mat ≤1Y ($M)"].dropna().sum() / 1000.0
        nsfr_lt100_n = int((pd.to_numeric(broker_df["NSFR Proxy (%) [Est]"], errors="coerce") < 100.0).sum())
        k2.metric("Combined Positive Funding Gap", f"${pos_gap_b:,.2f} B", border=True)
        k3.metric("Brokered Maturing <=1Y Wall", f"${mat_1y_b:,.2f} B", border=True)
        k4.metric("Banks w/ NSFR Proxy < 100%", f"{nsfr_lt100_n:,}", "Prime >1Y term CD issuers", delta_color="off", border=True)
    elif active_segment == SEG_RECIP:
        untapped_b = broker_df["Untapped Sec. 902 ($M)"].dropna().sum() / 1000.0
        tot_rec_b = broker_df["Total Reciprocal ($M)"].dropna().sum() / 1000.0
        breach_n = int((pd.to_numeric(broker_df["Brokered Recip ($M)"], errors="coerce") > 0).sum())
        k2.metric("Untapped Sec. 902 Runway", f"${untapped_b:,.1f} B", border=True)
        k3.metric("Active Reciprocal Balances", f"${tot_rec_b:,.2f} B", border=True)
        k4.metric("RCONG803 Safe-Harbor Breaches", f"{breach_n:,}", "Recip. classified as brokered" if breach_n else "0 Breaches", delta_color="inverse" if breach_n else "normal", border=True)
    elif active_segment == SEG_SWEEP:
        s901_cap_b = broker_df["Sec. 901 Cap ($M)"].dropna().sum() / 1000.0
        med_atce = broker_df["Adj. TCE (%)"].median()
        med_buf = broker_df["T1 Buffer (bps)"].median()
        k2.metric("Est. Sec. 901 Custodial Cap", f"${s901_cap_b:,.1f} B", "<$10B banks @ 20% Liab.", delta_color="off", border=True)
        k3.metric("Median After-Tax Adj. TCE", f"{med_atce:.2f}%" if pd.notna(med_atce) else "N/A", border=True)
        k4.metric("Median Tier 1 Buffer", f"+{med_buf:,.0f} bps" if pd.notna(med_buf) else "N/A", border=True)
    else:  # SEG_SURPLUS
        surplus_b = broker_df["Deposit Surplus ($M)"].dropna().sum() / 1000.0
        tot_rec_b = broker_df["Total Reciprocal ($M)"].dropna().sum() / 1000.0
        med_liq = broker_df["Liquid / Assets (%)"].median()
        k2.metric("Combined Deposit Surplus", f"${surplus_b:,.1f} B", border=True)
        k3.metric("Active Reciprocal Pool", f"${tot_rec_b:,.2f} B", border=True)
        k4.metric("Median Liquid / Assets", f"{med_liq:.1f}%" if pd.notna(med_liq) else "N/A", border=True)

# =============================================================================
# COLUMN DEFINITIONS, STYLER & FORMATTER
# =============================================================================
EXPORT_COLS = [
    "Bank Name", "FDIC Cert", "State", "Target Score", "Assets ($M)", "Deposits ($M)",
    "Capital Framework", "Open Orders", "Order Agency", "T1 Buffer (bps)",
    "Loans / Dep (%)", "Funding Gap ($M)", "Deposit Surplus ($M)",
    "Brokered ($M)", "Brokered / Dep (%)", "Brok. Mat ≤1Y ($M)",
    "Total Reciprocal ($M)", "Recip. Cap ($M)", "Untapped Sec. 902 ($M)",
    "Recip. Cap Used (%)", "Brokered Recip ($M)", "Reciprocal / Dep (%)",
    "Sec. 901 Eligible", "Sec. 901 Cap ($M)",
    "Uninsured (%)", "Liq / Unins (%)", "Unenc. Liq / Unins (%)", "Pledged Sec. (%)",
    "LCR Proxy (%) [Est]", "NSFR Proxy (%) [Est]",
    "NIB / Dep (%)", "Cost of Dep (%)", "Dep Growth YoY (%)",
    "FHLB / Assets (%)", "Liquid / Assets (%)",
    "Tier 1 Lev (%)", "Adj. TCE (%)", "Texas Ratio (%)", "CRE / Cap (%)", "Unrl G/L / CET1 (%)",
]

COL_GROUP_OPTS = [
    "Optimal Overview",
    "Core Funding & Rollover",
    "Reciprocal & Sec. 902 / 901",
    "Capital, Liquidity & Credit",
    "All Columns (Scroll →)",
]


def _get_display_columns(segment: str, col_group: str) -> list[str]:
    anchor = ["Bank Name", "FDIC Cert", "State", "Target Score", "Assets ($M)"]
    if col_group == "Optimal Overview":
        if segment == SEG_DTC:
            return anchor + [
                "Loans / Dep (%)", "Funding Gap ($M)", "Brok. Mat ≤1Y ($M)", "Brokered / Dep (%)",
                "NSFR Proxy (%) [Est]", "FHLB / Assets (%)", "Cost of Dep (%)", "T1 Buffer (bps)", "Open Orders",
            ]
        if segment == SEG_RECIP:
            return anchor + [
                "Uninsured (%)", "Pledged Sec. (%)", "Total Reciprocal ($M)", "Recip. Cap ($M)",
                "Untapped Sec. 902 ($M)", "Recip. Cap Used (%)", "Brokered Recip ($M)", "T1 Buffer (bps)", "Open Orders",
            ]
        if segment == SEG_SWEEP:
            return anchor + [
                "Sec. 901 Eligible", "Sec. 901 Cap ($M)", "Adj. TCE (%)", "Tier 1 Lev (%)",
                "T1 Buffer (bps)", "Liq / Unins (%)", "LCR Proxy (%) [Est]", "Texas Ratio (%)", "Open Orders",
            ]
        return anchor + [
            "Deposits ($M)", "Deposit Surplus ($M)", "Loans / Dep (%)", "Liquid / Assets (%)",
            "Total Reciprocal ($M)", "Untapped Sec. 902 ($M)", "Cost of Dep (%)", "T1 Buffer (bps)", "Open Orders",
        ]
    if col_group == "Core Funding & Rollover":
        return anchor + [
            "Deposits ($M)", "Loans / Dep (%)", "Funding Gap ($M)", "Deposit Surplus ($M)",
            "Brokered ($M)", "Brokered / Dep (%)", "Brok. Mat ≤1Y ($M)",
            "FHLB / Assets (%)", "NIB / Dep (%)", "Cost of Dep (%)", "Dep Growth YoY (%)",
        ]
    if col_group == "Reciprocal & Sec. 902 / 901":
        return anchor + [
            "Capital Framework", "Open Orders", "Total Reciprocal ($M)", "Recip. Cap ($M)",
            "Untapped Sec. 902 ($M)", "Recip. Cap Used (%)", "Brokered Recip ($M)",
            "Reciprocal / Dep (%)", "Sec. 901 Eligible", "Sec. 901 Cap ($M)", "Pledged Sec. (%)",
        ]
    if col_group == "Capital, Liquidity & Credit":
        return anchor + [
            "Capital Framework", "Open Orders", "Order Agency", "Tier 1 Lev (%)", "T1 Buffer (bps)",
            "Adj. TCE (%)", "Uninsured (%)", "Liq / Unins (%)", "Unenc. Liq / Unins (%)",
            "LCR Proxy (%) [Est]", "NSFR Proxy (%) [Est]", "Texas Ratio (%)", "CRE / Cap (%)", "Unrl G/L / CET1 (%)",
        ]
    return EXPORT_COLS


def style_workstation_table(df: pd.DataFrame) -> pd.DataFrame:
    normal = "background-color: #F4F7FA; color: #1A1A1A; font-family: 'Inter', sans-serif; font-weight: 600;"
    strong = "background-color: #DCFCE7; color: #166534; font-family: 'Inter', sans-serif; font-weight: 700;"
    active = "background-color: #DBEAFE; color: #1E40AF; font-family: 'Inter', sans-serif; font-weight: 700;"
    moderate = "background-color: #FEF3C7; color: #C2410C; font-family: 'Inter', sans-serif; font-weight: 700;"
    severe = "background-color: #FEE2E2; color: #B91C1C; font-family: 'Inter', sans-serif; font-weight: 700;"

    styles = pd.DataFrame(normal, index=df.index, columns=df.columns)

    if "Target Score" in df.columns:
        v = pd.to_numeric(df["Target Score"], errors="coerce")
        styles.loc[v >= 70.0, "Target Score"] = strong
        styles.loc[(v >= 50.0) & (v < 70.0), "Target Score"] = active
        styles.loc[v < 35.0, "Target Score"] = moderate

    if "Loans / Dep (%)" in df.columns:
        v = pd.to_numeric(df["Loans / Dep (%)"], errors="coerce")
        if active_segment == SEG_SURPLUS:
            styles.loc[v <= LTD_SURPLUS_STRONG, "Loans / Dep (%)"] = strong
        else:
            styles.loc[v >= LTD_STRETCH, "Loans / Dep (%)"] = active
            styles.loc[v >= LTD_LOANED_UP, "Loans / Dep (%)"] = strong

    if "Brokered / Dep (%)" in df.columns:
        v = pd.to_numeric(df["Brokered / Dep (%)"], errors="coerce")
        styles.loc[(v >= 1.0) & (v <= BROKERED_DEP_WATCH), "Brokered / Dep (%)"] = strong
        styles.loc[v > BROKERED_DEP_HIGH, "Brokered / Dep (%)"] = moderate

    if "Brok. Mat ≤1Y ($M)" in df.columns:
        v = pd.to_numeric(df["Brok. Mat ≤1Y ($M)"], errors="coerce")
        styles.loc[v >= BROKERED_ROLLOVER_ACTIVE_M, "Brok. Mat ≤1Y ($M)"] = active
        styles.loc[v >= BROKERED_ROLLOVER_STRONG_M, "Brok. Mat ≤1Y ($M)"] = strong

    if "NSFR Proxy (%) [Est]" in df.columns:
        v = pd.to_numeric(df["NSFR Proxy (%) [Est]"], errors="coerce")
        styles.loc[v < 100.0, "NSFR Proxy (%) [Est]"] = active if active_segment == SEG_DTC else moderate
        styles.loc[v < 90.0, "NSFR Proxy (%) [Est]"] = moderate

    if "LCR Proxy (%) [Est]" in df.columns:
        v = pd.to_numeric(df["LCR Proxy (%) [Est]"], errors="coerce")
        styles.loc[v < 100.0, "LCR Proxy (%) [Est]"] = moderate
        styles.loc[v < 75.0, "LCR Proxy (%) [Est]"] = severe

    if "Untapped Sec. 902 ($M)" in df.columns:
        v = pd.to_numeric(df["Untapped Sec. 902 ($M)"], errors="coerce")
        styles.loc[v >= 250.0, "Untapped Sec. 902 ($M)"] = active
        styles.loc[v >= 1000.0, "Untapped Sec. 902 ($M)"] = strong

    if "Recip. Cap Used (%)" in df.columns:
        v = pd.to_numeric(df["Recip. Cap Used (%)"], errors="coerce")
        styles.loc[v >= 80.0, "Recip. Cap Used (%)"] = moderate
        styles.loc[v >= 100.0, "Recip. Cap Used (%)"] = severe

    if "Brokered Recip ($M)" in df.columns:
        v = pd.to_numeric(df["Brokered Recip ($M)"], errors="coerce")
        styles.loc[v > 0.0, "Brokered Recip ($M)"] = severe

    if "Uninsured (%)" in df.columns:
        v = pd.to_numeric(df["Uninsured (%)"], errors="coerce")
        styles.loc[v > UNINSURED_DEP_WATCH, "Uninsured (%)"] = moderate
        styles.loc[v > UNINSURED_DEP_SEVERE, "Uninsured (%)"] = severe

    if "Liq / Unins (%)" in df.columns:
        v = pd.to_numeric(df["Liq / Unins (%)"], errors="coerce")
        styles.loc[v < LIQ_TO_UNINSURED_WATCH, "Liq / Unins (%)"] = moderate
        styles.loc[v < LIQ_TO_UNINSURED_SEVERE, "Liq / Unins (%)"] = severe

    if "Pledged Sec. (%)" in df.columns:
        v = pd.to_numeric(df["Pledged Sec. (%)"], errors="coerce")
        styles.loc[v >= 50.0, "Pledged Sec. (%)"] = active if active_segment == SEG_RECIP else moderate

    if "FHLB / Assets (%)" in df.columns:
        v = pd.to_numeric(df["FHLB / Assets (%)"], errors="coerce")
        styles.loc[(v >= FHLB_ASSETS_ACTIVE) & (v <= FHLB_ASSETS_SEVERE), "FHLB / Assets (%)"] = active
        styles.loc[v > FHLB_ASSETS_SEVERE, "FHLB / Assets (%)"] = moderate

    if "Liquid / Assets (%)" in df.columns:
        v = pd.to_numeric(df["Liquid / Assets (%)"], errors="coerce")
        if active_segment == SEG_SURPLUS:
            styles.loc[v >= LIQUID_ASSETS_SURPLUS_STRONG, "Liquid / Assets (%)"] = strong
        else:
            styles.loc[v < LIQUID_ASSETS_THIN, "Liquid / Assets (%)"] = active

    if "T1 Buffer (bps)" in df.columns:
        v = pd.to_numeric(df["T1 Buffer (bps)"], errors="coerce")
        styles.loc[v < 100.0, "T1 Buffer (bps)"] = moderate
        styles.loc[v <= 0.0, "T1 Buffer (bps)"] = severe

    if "Tier 1 Lev (%)" in df.columns:
        lev = pd.to_numeric(df["Tier 1 Lev (%)"], errors="coerce")
        is_cblr = (
            df["Capital Framework"].astype(str).str.contains("CBLR", na=False)
            if "Capital Framework" in df.columns
            else pd.Series(False, index=df.index)
        )
        styles.loc[(~is_cblr) & (lev < BROKERED_T1_LEV_BUFFER), "Tier 1 Lev (%)"] = moderate
        styles.loc[(~is_cblr) & (lev < PCA_T1_LEV_WELL_CAP), "Tier 1 Lev (%)"] = severe
        styles.loc[is_cblr & (lev <= 8.5), "Tier 1 Lev (%)"] = moderate
        styles.loc[is_cblr & (lev <= 8.0), "Tier 1 Lev (%)"] = severe

    if "Adj. TCE (%)" in df.columns:
        v = pd.to_numeric(df["Adj. TCE (%)"], errors="coerce")
        styles.loc[v < ADJ_TCE_WATCH, "Adj. TCE (%)"] = moderate
        styles.loc[v < ADJ_TCE_SEVERE, "Adj. TCE (%)"] = severe

    if "Open Orders" in df.columns:
        eo = pd.to_numeric(df["Open Orders"], errors="coerce")
        styles.loc[eo > 0, "Open Orders"] = severe
        if "Order Agency" in df.columns:
            styles.loc[eo > 0, "Order Agency"] = severe

    if "Texas Ratio (%)" in df.columns:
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


FMT_MAP = {
    "Target Score": "{:.1f}",
    "Open Orders": "{:.0f}",
    "T1 Buffer (bps)": "{:+.0f}",
    "Assets ($M)": "{:,.1f}",
    "Deposits ($M)": "{:,.1f}",
    "Loans / Dep (%)": "{:.1f}",
    "Funding Gap ($M)": "{:,.1f}",
    "Deposit Surplus ($M)": "{:,.1f}",
    "Brokered ($M)": "{:,.1f}",
    "Brokered / Dep (%)": "{:.1f}",
    "Brok. Mat ≤1Y ($M)": "{:,.1f}",
    "Total Reciprocal ($M)": "{:,.1f}",
    "Recip. Cap ($M)": "{:,.1f}",
    "Untapped Sec. 902 ($M)": "{:,.1f}",
    "Recip. Cap Used (%)": "{:.1f}",
    "Brokered Recip ($M)": "{:,.1f}",
    "Reciprocal / Dep (%)": "{:.1f}",
    "Sec. 901 Cap ($M)": "{:,.1f}",
    "Uninsured (%)": "{:.1f}",
    "Liq / Unins (%)": "{:.0f}",
    "Unenc. Liq / Unins (%)": "{:.0f}",
    "Pledged Sec. (%)": "{:.1f}",
    "LCR Proxy (%) [Est]": "{:.0f}",
    "NSFR Proxy (%) [Est]": "{:.0f}",
    "NIB / Dep (%)": "{:.1f}",
    "Cost of Dep (%)": "{:.2f}",
    "Dep Growth YoY (%)": "{:.1f}",
    "FHLB / Assets (%)": "{:.1f}",
    "Liquid / Assets (%)": "{:.1f}",
    "Tier 1 Lev (%)": "{:.2f}",
    "Adj. TCE (%)": "{:.2f}",
    "Texas Ratio (%)": "{:.1f}",
    "CRE / Cap (%)": "{:.0f}",
    "Unrl G/L / CET1 (%)": "{:.1f}",
}


# =============================================================================
# SEGMENT-SPECIFIC FRONTIER SCATTER CHARTS (STATE 1 INTELLIGENCE CANVAS)
# =============================================================================
def _build_segment_frontier_chart(df: pd.DataFrame, segment: str):
    """Builds a compact, high-contrast Plotly scatter frontier tailored to the active market segment."""
    if df.empty:
        return None

    # Cap plotted bubbles at top 300 by Target Score / Assets for crisp hover responsiveness
    plot_df = df.sort_values(by=["Target Score", "Assets ($M)"], ascending=[False, False]).head(300).copy()
    plot_df["_pass_lbl"] = np.where(plot_df["_guardrail_pass"], "Guardrail Clean", "Watch / Order")

    ink = "#0F172A"
    sub_ink = "#1E293B"
    grid_col = "#CBD5E1"
    axis_col = "#475569"

    def _apply_dark_chrome(fig, title_txt: str, x_title: str, y_title: str):
        fig.update_layout(
            height=325,
            margin=dict(l=68, r=16, t=66, b=58),
            plot_bgcolor="#F8FAFC",
            paper_bgcolor="#FFFFFF",
            font=dict(family="Inter, sans-serif", size=11.5, color=ink),
            title=dict(
                text=f"<b>{title_txt}</b>",
                x=0.01,
                xanchor="left",
                y=0.97,
                yanchor="top",
                font=dict(family="Inter, sans-serif", size=13, color=ink),
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0.0,
                title_text="",
                font=dict(family="Inter, sans-serif", size=10.5, color=ink),
                bgcolor="rgba(255,255,255,0.85)",
            ),
            hoverlabel=dict(
                bgcolor="#0F172A",
                bordercolor="#334155",
                font=dict(family="Inter, sans-serif", size=11, color="#FFFFFF"),
            ),
        )
        fig.update_xaxes(
            title=dict(
                text=f"<b>{x_title}</b>",
                font=dict(size=11.5, color=ink),
                standoff=16,
            ),
            tickfont=dict(size=10.5, color=sub_ink),
            automargin=True,
            ticks="outside",
            ticklen=4,
            tickcolor=axis_col,
            showgrid=True,
            gridcolor=grid_col,
            linecolor=axis_col,
            linewidth=1.2,
            zeroline=False,
        )
        fig.update_yaxes(
            title=dict(
                text=f"<b>{y_title}</b>",
                font=dict(size=11.5, color=ink),
                standoff=16,
            ),
            tickfont=dict(size=10.5, color=sub_ink),
            automargin=True,
            ticks="outside",
            ticklen=4,
            tickcolor=axis_col,
            showgrid=True,
            gridcolor=grid_col,
            linecolor=axis_col,
            linewidth=1.2,
            zeroline=False,
        )
        fig.update_traces(marker=dict(opacity=0.86, line=dict(width=0.9, color="#0F172A")))
        return fig

    if segment == SEG_DTC:
        p = plot_df.dropna(subset=["NSFR Proxy (%) [Est]", "Cost of Dep (%)"]).copy()
        if p.empty:
            return None
        p["_nsfr_plot"] = pd.to_numeric(p["NSFR Proxy (%) [Est]"], errors="coerce").clip(55.0, 155.0)
        p["_cod_plot"] = pd.to_numeric(p["Cost of Dep (%)"], errors="coerce").clip(0.0, 6.0)
        p["_sz"] = pd.to_numeric(p["Brok. Mat ≤1Y ($M)"], errors="coerce").fillna(0.0).clip(lower=0.0) + 12.0
        p["_cohort"] = np.where(
            (~p["_guardrail_pass"]),
            "Watch / Order",
            np.where(p["NSFR Proxy (%) [Est]"] < 100.0, "Clean · NSFR <100%", "Clean · NSFR >=100%"),
        )
        fig = px.scatter(
            p,
            x="_nsfr_plot",
            y="_cod_plot",
            size="_sz",
            size_max=22,
            color="_cohort",
            color_discrete_map={
                "Clean · NSFR <100%": "#1D4ED8",
                "Clean · NSFR >=100%": "#1E293B",
                "Watch / Order": "#B91C1C",
            },
            hover_name="Bank Name",
            hover_data={
                "State": True,
                "Assets ($M)": ":,.1f",
                "Brok. Mat ≤1Y ($M)": ":,.1f",
                "Funding Gap ($M)": ":,.1f",
                "Loans / Dep (%)": ":.1f",
                "T1 Buffer (bps)": ":+.0f",
                "_nsfr_plot": False,
                "_cod_plot": False,
                "_sz": False,
                "_cohort": False,
            },
        )
        fig.add_vline(x=100.0, line_dash="dash", line_color="#1E3A8A", line_width=1.4)
        fig.add_annotation(
            x=99.0,
            y=float(p["_cod_plot"].max()),
            text="<b>← >1Y CD Need</b>",
            showarrow=False,
            xanchor="right",
            yanchor="top",
            bgcolor="rgba(255,255,255,0.92)",
            bordercolor="#1E3A8A",
            borderwidth=0.8,
            borderpad=2,
            font=dict(size=10, color="#1E3A8A"),
        )
        return _apply_dark_chrome(fig, "Funding Urgency vs. Cost (Size = <=1Y Wall)", "NSFR Proxy (%) [Est]", "Cost of Dep (%)")

    if segment == SEG_RECIP:
        p = plot_df.dropna(subset=["_unused902_to_unins_pct", "Pledged Sec. (%)"]).copy()
        if p.empty:
            return None
        p["_sz"] = pd.to_numeric(p["Untapped Sec. 902 ($M)"], errors="coerce").fillna(0.0).clip(lower=0.0) + 25.0
        brecip = pd.to_numeric(p["Brokered Recip ($M)"], errors="coerce").fillna(0.0)
        p["_cohort"] = np.where(
            brecip > 0.0,
            "RCONG803 Breach (>$0)",
            np.where(p["_guardrail_pass"], "Clean Sec. 902 Target", "Watch / Order"),
        )
        fig = px.scatter(
            p,
            x="_unused902_to_unins_pct",
            y="Pledged Sec. (%)",
            size="_sz",
            size_max=22,
            color="_cohort",
            color_discrete_map={
                "Clean Sec. 902 Target": "#15803D",
                "RCONG803 Breach (>$0)": "#B91C1C",
                "Watch / Order": "#B45309",
            },
            hover_name="Bank Name",
            hover_data={
                "State": True,
                "Untapped Sec. 902 ($M)": ":,.1f",
                "Uninsured (%)": ":.1f",
                "Pledged Sec. (%)": ":.1f",
                "Recip. Cap Used (%)": ":.1f",
                "Brokered Recip ($M)": ":,.1f",
                "_sz": False,
                "_cohort": False,
            },
        )
        fig.add_vline(x=100.0, line_dash="dash", line_color="#14532D", line_width=1.4)
        fig.add_hline(y=40.0, line_dash="dot", line_color="#334155", line_width=1.2)
        fig.add_annotation(
            x=103.0,
            y=min(98.0, float(p["Pledged Sec. (%)"].max())),
            text="<b>100%+ Coverable & High Pledged ↗</b>",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            bgcolor="rgba(255,255,255,0.92)",
            bordercolor="#14532D",
            borderwidth=0.8,
            borderpad=2,
            font=dict(size=10, color="#14532D"),
        )
        return _apply_dark_chrome(fig, "Sec. 902 Coverage vs. Pledged Collateral (Size = Runway)", "Unused Sec. 902 / Uninsured (%)", "Pledged Sec. (%)")

    if segment == SEG_SWEEP:
        p = plot_df.dropna(subset=["Adj. TCE (%)", "T1 Buffer (bps)"]).copy()
        if p.empty:
            return None
        p["_atce_plot"] = pd.to_numeric(p["Adj. TCE (%)"], errors="coerce").clip(0.0, 20.0)
        p["_buf_plot"] = pd.to_numeric(p["T1 Buffer (bps)"], errors="coerce").clip(-100.0, 900.0)
        p["_sz"] = pd.to_numeric(p["Sec. 901 Cap ($M)"], errors="coerce").fillna(
            pd.to_numeric(p["Assets ($M)"], errors="coerce").fillna(100.0) * 0.15
        ).clip(lower=10.0)
        tx = pd.to_numeric(p["Texas Ratio (%)"], errors="coerce").fillna(0.0)
        is901 = p["Sec. 901 Eligible"] == "Yes (<$10B)"
        p["_cohort"] = np.where(
            p["_guardrail_pass"] & is901 & (p["_atce_plot"] >= 9.0) & (tx <= 20.0),
            "Fortress <$10B (Sec. 901)",
            np.where(p["_guardrail_pass"] & is901, "Eligible <$10B (Sec. 901)", "Large (>=$10B) / Watch"),
        )
        fig = px.scatter(
            p,
            x="_atce_plot",
            y="_buf_plot",
            size="_sz",
            size_max=22,
            color="_cohort",
            color_discrete_map={
                "Fortress <$10B (Sec. 901)": "#15803D",
                "Eligible <$10B (Sec. 901)": "#1D4ED8",
                "Large (>=$10B) / Watch": "#334155",
            },
            hover_name="Bank Name",
            hover_data={
                "State": True,
                "Assets ($M)": ":,.1f",
                "Sec. 901 Cap ($M)": ":,.1f",
                "Adj. TCE (%)": ":.2f",
                "T1 Buffer (bps)": ":+.0f",
                "Texas Ratio (%)": ":.1f",
                "_atce_plot": False,
                "_buf_plot": False,
                "_sz": False,
                "_cohort": False,
            },
        )
        fig.add_vline(x=9.0, line_dash="dash", line_color="#14532D", line_width=1.4)
        fig.add_hline(y=200.0, line_dash="dot", line_color="#14532D", line_width=1.2)
        fig.add_annotation(
            x=9.2,
            y=float(p["_buf_plot"].max()),
            text="<b>Fortress Zone ↗</b>",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            bgcolor="rgba(255,255,255,0.92)",
            bordercolor="#14532D",
            borderwidth=0.8,
            borderpad=2,
            font=dict(size=10, color="#14532D"),
        )
        return _apply_dark_chrome(fig, "Fortress Durability Frontier (Size = Sec. 901 Cap)", "After-Tax Adj. TCE (%)", "Tier 1 Buffer (bps)")

    # SEG_SURPLUS
    p = plot_df.dropna(subset=["Loans / Dep (%)", "Liquid / Assets (%)"]).copy()
    if p.empty:
        return None
    p["_sz"] = pd.to_numeric(p["Deposit Surplus ($M)"], errors="coerce").fillna(0.0).clip(lower=0.0) + 25.0
    active_net = (
        pd.to_numeric(p["Total Reciprocal ($M)"], errors="coerce").fillna(0.0) > 0.0
    ) | (
        pd.to_numeric(p["Brokered ($M)"], errors="coerce").fillna(0.0) > 0.0
    )
    p["_cohort"] = np.where(active_net, "Active Network Placer", "Greenfield Surplus ($0 Net)")
    fig = px.scatter(
        p,
        x="Loans / Dep (%)",
        y="Liquid / Assets (%)",
        size="_sz",
        size_max=22,
        color="_cohort",
        color_discrete_map={
            "Active Network Placer": "#1D4ED8",
            "Greenfield Surplus ($0 Net)": "#15803D",
        },
        hover_name="Bank Name",
        hover_data={
            "State": True,
            "Deposit Surplus ($M)": ":,.1f",
            "Liquid / Assets (%)": ":.1f",
            "Loans / Dep (%)": ":.1f",
            "Total Reciprocal ($M)": ":,.1f",
            "Cost of Dep (%)": ":.2f",
            "_sz": False,
            "_cohort": False,
        },
    )
    fig.add_vline(x=65.0, line_dash="dot", line_color="#334155", line_width=1.2)
    fig.add_hline(y=25.0, line_dash="dot", line_color="#14532D", line_width=1.2)
    return _apply_dark_chrome(fig, "Surplus Cash vs. Network Adoption (Size = Surplus $M)", "Loans / Dep (%)", "Liquid / Assets (%)")


# =============================================================================
# MASTER-DETAIL SPLIT-PANE: FULL UNIVERSE TABLE (LEFT) + 3-STATE PLAYBOOK (RIGHT)
# =============================================================================
def _jump_to_dossier(row: pd.Series) -> None:
    """Routes cleanly to Institution Tear Sheet in BOTH Private and Public apps."""
    rssd = int(row["_rssd_id"])
    cert_v = int(float(row["FDIC Cert"])) if pd.notna(row["FDIC Cert"]) else "N/A"
    st_lbl = str(row["State"] or "")
    bank_nm = str(row["Bank Name"])
    public_entity_label = f"🏦 Bank | {bank_nm} ({st_lbl} - Cert #{cert_v})"

    st.session_state["dossier_target_rssd"] = rssd
    st.session_state["dossier_selected_entity"] = public_entity_label
    st.session_state["dossier_unified_select"] = public_entity_label
    st.switch_page("pages/3_entity_dossier.py")


if broker_df.empty:
    st.info("No banks match the active segment filters and guardrails. Relax a threshold or switch segments above.")
else:
    col_left, col_right = _columns_divided([1.62, 1.0], gap="medium")

    with col_left:
        bd_col_view = _segmented_required(
            "Column Group",
            options=COL_GROUP_OPTS,
            default=seg_meta["default_col_group"],
            key=f"bd_v6_colgroup_{seg_key}",
            label_visibility="collapsed",
        )

        display_cols = [c for c in _get_display_columns(active_segment, bd_col_view) if c in broker_df.columns]
        disp_df = broker_df[display_cols].copy()
        # Omit ProgressColumn keys from Styler .format() so native progress bars receive raw floats cleanly
        _prog_cols = {"Target Score", "Recip. Cap Used (%)"}
        active_fmt = {k: v for k, v in FMT_MAP.items() if k in disp_df.columns and k not in _prog_cols}

        tbl_event = st.dataframe(
            disp_df.style.apply(style_workstation_table, axis=None).format(active_fmt, na_rep="—"),
            key=f"bd_v6_tbl_{seg_key}_{b_selected_q}_{bd_col_view}",
            width="stretch",
            height=540,
            hide_index=True,
            on_select="rerun",
            selection_mode="multi-row",
            column_config={
                "Bank Name": st.column_config.TextColumn(
                    "Bank Name",
                    pinned=True,
                    width="medium",
                    help="Pinned on the left while scrolling horizontally. Check 1 row for Deep Playbook or 2+ rows for a Custom Execution Basket.",
                ),
                "Target Score": st.column_config.ProgressColumn(
                    "Target Score",
                    min_value=0.0,
                    max_value=100.0,
                    format="%.1f",
                    help="0–100 segment-specific composite ranking (guardrail breaches penalized -35 pts).",
                ),
                "Recip. Cap Used (%)": st.column_config.ProgressColumn(
                    "Recip. Cap Used (%)",
                    min_value=0.0,
                    max_value=100.0,
                    format="%.1f%%",
                    help="Utilization of 2026 ROAD Act Sec. 902 tiered non-brokered reciprocal cap (up to $30B).",
                ),
                "LCR Proxy (%) [Est]": st.column_config.NumberColumn(
                    "LCR Proxy (%) [Est]",
                    help="Call Report 30-day liquidity approximation (cannot observe operational vs. non-operational deposit splits or unused FHLB/DW lines).",
                ),
                "NSFR Proxy (%) [Est]": st.column_config.NumberColumn(
                    "NSFR Proxy (%) [Est]",
                    help="Call Report 1-year structural funding approximation. <100% indicates structural incentive to issue >1Y term CDs (100% ASF weight).",
                ),
            },
        )

        selected_idx = [
            i for i in (tbl_event.selection.rows if tbl_event and hasattr(tbl_event, "selection") else [])
            if 0 <= i < len(broker_df)
        ]

        st.caption(
            f"Showing **all {len(broker_df):,} matching banks** ({b_selected_q}). "
            "With **0 rows** checked, use the Segment Intelligence & Sizing Canvas on the right; "
            "check **1 row** for a Single-Bank Playbook or **2+ rows** for a Custom Execution Basket."
        )

        export_cols_avail = [c for c in EXPORT_COLS if c in broker_df.columns]
        st.download_button(
            label=f"Download Full Filtered Universe ({len(broker_df):,} Banks — All {len(export_cols_avail)} Columns CSV)",
            data=broker_df[export_cols_avail].to_csv(index=False).encode("utf-8"),
            file_name=f"short_line_{seg_key}_universe_{b_selected_q}.csv",
            mime="text/csv",
            key=f"bd_v6_dl_all_{seg_key}",
        )

    # =========================================================================
    # RIGHT PANE: 3-STATE DYNAMIC PLAYBOOK DRAWER
    # =========================================================================
    with col_right:
        n_sel = len(selected_idx)

        # ---------------------------------------------------------------------
        # STATE 1 (DEFAULT): SEGMENT INTELLIGENCE & SIZING CANVAS (0 ROWS CHECKED)
        # ---------------------------------------------------------------------
        if n_sel == 0:
            clean_pool = broker_df[broker_df["_guardrail_pass"]].sort_values(
                by=["Target Score", "Assets ($M)"], ascending=[False, False]
            )
            st.markdown(
                f"""
                <div style="background:#1D262F;color:#FFFFFF;padding:10px 13px;border-radius:6px;margin-bottom:8px;">
                    <div style="font-size:0.69rem;color:#E2E8F0;font-weight:700;letter-spacing:0.05em;">
                        SEGMENT INTELLIGENCE &amp; SIZING CANVAS &nbsp;&bull;&nbsp; {playbook_perspective.upper()}
                    </div>
                    <div style="font-size:1.03rem;font-weight:700;color:#FFFFFF;margin-top:2px;">
                        {active_segment}
                    </div>
                    <div style="font-size:0.75rem;color:#F8FAFC;margin-top:2px;">
                        {seg_meta["maker_goal"] if is_maker else seg_meta["taker_goal"]}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # 1. Interactive Segment Frontier Scatter Chart
            frontier_fig = _build_segment_frontier_chart(broker_df, active_segment)
            if frontier_fig is not None:
                st.plotly_chart(
                    frontier_fig,
                    theme=None,
                    width="stretch",
                    config={"displayModeBar": False},
                    key=f"bd_v64_frontier_{seg_key}_{b_selected_q}",
                )

            # 2. Three Actionable Cohort Buckets (Full Matching Universe — Zero Duplication)
            b1, b2, b3 = st.columns(3)
            exp_cols = [c for c in EXPORT_COLS if c in broker_df.columns]

            if active_segment == SEG_DTC:
                c_refi = broker_df[pd.to_numeric(broker_df["Brok. Mat ≤1Y ($M)"], errors="coerce") >= 100.0]
                c_nsfr = broker_df[pd.to_numeric(broker_df["NSFR Proxy (%) [Est]"], errors="coerce") < 100.0]
                c_fhlb = broker_df[
                    (pd.to_numeric(broker_df["FHLB / Assets (%)"], errors="coerce") >= 15.0)
                    & (pd.to_numeric(broker_df["Brokered / Dep (%)"], errors="coerce") <= 10.0)
                ]
                b1.metric("Refi Wall >=$100M", f"{len(c_refi):,}", f"${c_refi['Brok. Mat ≤1Y ($M)'].sum()/1000.0:,.1f}B wall", delta_color="off", border=True)
                b2.metric("NSFR <100% (>1Y)", f"{len(c_nsfr):,}", f"${c_nsfr['Funding Gap ($M)'].clip(lower=0).sum()/1000.0:,.1f}B gap", delta_color="off", border=True)
                b3.metric("FHLB-Sub Targets", f"{len(c_fhlb):,}", "FHLB>=15% · Brok<=10%", delta_color="off", border=True)

                # 3. Interactive CD Origination Sizer
                with st.container(border=True):
                    st.markdown("**CD Origination Pipeline Sizer**")
                    sz1, sz2 = st.columns(2)
                    target_pipe_m = sz1.number_input("Target Pipeline ($M)", min_value=10, value=250, step=50, key="bd_v62_dtc_pipe")
                    min_wall_m = sz2.number_input("Min <=1Y Wall ($M)", min_value=0, value=25, step=10, key="bd_v62_dtc_wall")
                    sized_df = clean_pool[pd.to_numeric(clean_pool["Brok. Mat ≤1Y ($M)"], errors="coerce").fillna(0.0) >= float(min_wall_m)].copy()
                    if not sized_df.empty:
                        cum_wall = pd.to_numeric(sized_df["Brok. Mat ≤1Y ($M)"], errors="coerce").fillna(0.0).cumsum()
                        hit_pos = int((cum_wall < float(target_pipe_m)).sum()) + 1
                        slate_df = sized_df.head(min(hit_pos, len(sized_df)))
                        slate_wall = pd.to_numeric(slate_df["Brok. Mat ≤1Y ($M)"], errors="coerce").sum()
                        st.markdown(
                            f"<div style='font-size:0.84rem;color:#0F172A;font-weight:500;margin:4px 0 8px 0;line-height:1.4;'>"
                            f"<strong>{len(slate_df):,} clean issuers</strong> cover <strong>${slate_wall:,.0f}M</strong> of &le;1Y rollovers "
                            f"(out of <strong>{len(sized_df):,}</strong> qualified banks with &ge;${min_wall_m:,}M walls).</div>",
                            unsafe_allow_html=True,
                        )
                        st.download_button(
                            f"Export Sized Calling List ({len(slate_df):,} Banks CSV)",
                            data=slate_df[exp_cols].to_csv(index=False).encode("utf-8"),
                            file_name=f"short_line_dtc_sized_{len(slate_df)}banks_{b_selected_q}.csv",
                            mime="text/csv",
                            width="stretch",
                            key="bd_v62_dl_dtc_sized",
                        )
                    else:
                        st.markdown("<div style='font-size:0.83rem;color:#0F172A;font-weight:600;margin:4px 0;'>No guardrail-clean banks meet this minimum &le;1Y rollover wall.</div>", unsafe_allow_html=True)

            elif active_segment == SEG_RECIP:
                c_cov = broker_df[pd.to_numeric(broker_df["_unused902_to_unins_pct"], errors="coerce") >= 100.0]
                c_plg = broker_df[
                    (pd.to_numeric(broker_df["Pledged Sec. (%)"], errors="coerce") >= 40.0)
                    & (pd.to_numeric(broker_df["Untapped Sec. 902 ($M)"], errors="coerce") >= 50.0)
                ]
                c_brk = broker_df[pd.to_numeric(broker_df["Brokered Recip ($M)"], errors="coerce") > 0.0]
                b1.metric("100% Coverable", f"{len(c_cov):,}", f"${c_cov['Untapped Sec. 902 ($M)'].sum()/1000.0:,.1f}B runway", delta_color="off", border=True)
                b2.metric("Collateral-Freeing", f"{len(c_plg):,}", "Pledged>=40% + Runway", delta_color="off", border=True)
                b3.metric("RCONG803 Watch", f"{len(c_brk):,}", f"${c_brk['Brokered Recip ($M)'].sum():,.0f}M breach", delta_color="inverse" if len(c_brk) else "normal", border=True)

                # 3. Interactive Reciprocal Opportunity Sizer
                with st.container(border=True):
                    st.markdown("**Sec. 902 Uninsured Conversion Sizer**")
                    sz1, sz2 = st.columns(2)
                    conv_pct = sz1.slider("Target Uninsured Conv. (%)", 10, 100, 35, 5, key="bd_v62_rec_conv")
                    min_runway_m = sz2.number_input("Min Untapped 902 ($M)", min_value=0, value=100, step=50, key="bd_v62_rec_run")
                    sized_df = clean_pool[pd.to_numeric(clean_pool["Untapped Sec. 902 ($M)"], errors="coerce").fillna(0.0) >= float(min_runway_m)].copy()
                    if not sized_df.empty:
                        est_conv_m = np.minimum(
                            pd.to_numeric(sized_df["_uninsured_m"], errors="coerce").fillna(0.0) * (conv_pct / 100.0),
                            pd.to_numeric(sized_df["Untapped Sec. 902 ($M)"], errors="coerce").fillna(0.0),
                        )
                        sized_df["Est. Convertible ($M)"] = est_conv_m.round(1)
                        st.markdown(
                            f"<div style='font-size:0.84rem;color:#0F172A;font-weight:500;margin:4px 0 8px 0;line-height:1.4;'>"
                            f"<strong>{len(sized_df):,} clean banks</strong> unlock <strong>${est_conv_m.sum()/1000.0:,.1f}B</strong> in non-brokered "
                            f"Sec. 902 capacity at {conv_pct}% uninsured conversion (median pledged: <strong>{sized_df['Pledged Sec. (%)'].median():.0f}%</strong>).</div>",
                            unsafe_allow_html=True,
                        )
                        dl_cols = [c for c in ["Bank Name", "FDIC Cert", "State", "Est. Convertible ($M)"] + exp_cols if c in sized_df.columns]
                        dl_cols = list(dict.fromkeys(dl_cols))
                        st.download_button(
                            f"Export Sec. 902 Pitch Slate ({len(sized_df):,} Banks CSV)",
                            data=sized_df[dl_cols].to_csv(index=False).encode("utf-8"),
                            file_name=f"short_line_sec902_slate_{len(sized_df)}banks_{b_selected_q}.csv",
                            mime="text/csv",
                            width="stretch",
                            key="bd_v62_dl_rec_sized",
                        )
                    else:
                        st.markdown("<div style='font-size:0.83rem;color:#0F172A;font-weight:600;margin:4px 0;'>No clean banks meet this minimum untapped Sec. 902 runway.</div>", unsafe_allow_html=True)

            elif active_segment == SEG_SWEEP:
                is901_all = broker_df["Sec. 901 Eligible"] == "Yes (<$10B)"
                c_fort = broker_df[
                    broker_df["_guardrail_pass"]
                    & is901_all
                    & (pd.to_numeric(broker_df["Adj. TCE (%)"], errors="coerce") >= 9.0)
                    & (pd.to_numeric(broker_df["Texas Ratio (%)"], errors="coerce") <= 20.0)
                ]
                c_std = broker_df[broker_df["_guardrail_pass"] & is901_all]
                c_lrg = broker_df[~is901_all]
                b1.metric("Fortress <$10B", f"{len(c_fort):,}", f"${c_fort['Sec. 901 Cap ($M)'].sum()/1000.0:,.1f}B cap", delta_color="off", border=True)
                b2.metric("All Clean <$10B", f"{len(c_std):,}", "Sec. 901 20% Liab.", delta_color="off", border=True)
                b3.metric("Large (>=$10B)", f"{len(c_lrg):,}", "PPE-dependent", delta_color="off", border=True)

                # 3. Interactive Sweep Program Capacity Builder
                with st.container(border=True):
                    st.markdown("**Sweep / Custodial Program Capacity Builder**")
                    sz1, sz2 = st.columns(2)
                    prog_m = sz1.number_input("Program Size ($M)", min_value=25, value=500, step=50, key="bd_v62_swp_prog")
                    max_liab_pct = sz2.slider("Max % of Bank Liab.", 2, 20, 10, 1, key="bd_v62_swp_pct", help="Statutory Sec. 901 cap is 20% of liabilities for <$10B IDIs.")
                    sized_df = clean_pool[clean_pool["Sec. 901 Eligible"] == "Yes (<$10B)"].copy() if only_sec901_lt10b else clean_pool.copy()
                    if not sized_df.empty:
                        per_bank_m = pd.to_numeric(sized_df["_liabilities_m"], errors="coerce").fillna(0.0) * (max_liab_pct / 100.0)
                        sized_df["Program Ticket Cap ($M)"] = per_bank_m.round(1)
                        cum_cap = per_bank_m.cumsum()
                        n_need = int((cum_cap < float(prog_m)).sum()) + 1
                        slate_df = sized_df.head(min(n_need, len(sized_df)))
                        tot_cov = slate_df["Program Ticket Cap ($M)"].sum()
                        st.markdown(
                            f"<div style='font-size:0.84rem;color:#0F172A;font-weight:500;margin:4px 0 8px 0;line-height:1.4;'>"
                            f"Minimum <strong>{len(slate_df):,} top-ranked clean banks</strong> absorb <strong>${tot_cov:,.0f}M</strong> "
                            f"at a {max_liab_pct}% internal liability limit (of <strong>{len(sized_df):,}</strong> eligible banks).</div>",
                            unsafe_allow_html=True,
                        )
                        dl_cols = list(dict.fromkeys([c for c in ["Bank Name", "FDIC Cert", "State", "Program Ticket Cap ($M)"] + exp_cols if c in slate_df.columns]))
                        st.download_button(
                            f"Export Diversified Slate ({len(slate_df):,} Banks CSV)",
                            data=slate_df[dl_cols].to_csv(index=False).encode("utf-8"),
                            file_name=f"short_line_sweep_slate_{len(slate_df)}banks_{b_selected_q}.csv",
                            mime="text/csv",
                            width="stretch",
                            key="bd_v62_dl_swp_sized",
                        )
                    else:
                        st.markdown("<div style='font-size:0.83rem;color:#0F172A;font-weight:600;margin:4px 0;'>No guardrail-clean banks match current sweep durability filters.</div>", unsafe_allow_html=True)

            else:  # SEG_SURPLUS
                act_mask = (
                    pd.to_numeric(broker_df["Total Reciprocal ($M)"], errors="coerce").fillna(0.0) > 0.0
                ) | (
                    pd.to_numeric(broker_df["Brokered ($M)"], errors="coerce").fillna(0.0) > 0.0
                )
                c_act = broker_df[act_mask]
                c_grn = broker_df[
                    (~act_mask)
                    & (pd.to_numeric(broker_df["Loans / Dep (%)"], errors="coerce") <= 65.0)
                    & (pd.to_numeric(broker_df["Liquid / Assets (%)"], errors="coerce") >= 25.0)
                ]
                c_deep = broker_df[pd.to_numeric(broker_df["Deposit Surplus ($M)"], errors="coerce") >= 500.0]
                b1.metric("Active Placers", f"{len(c_act):,}", f"${c_act['Deposit Surplus ($M)'].sum()/1000.0:,.1f}B surplus", delta_color="off", border=True)
                b2.metric("Greenfield Cash", f"{len(c_grn):,}", "L/D<=65% · $0 Net", delta_color="off", border=True)
                b3.metric("Deepest >=$500M", f"{len(c_deep):,}", f"${c_deep['Deposit Surplus ($M)'].sum()/1000.0:,.1f}B pool", delta_color="off", border=True)

                # 3. Interactive Liquidity Partner Sizer
                with st.container(border=True):
                    st.markdown("**Surplus Liquidity Partner Sizer**")
                    sz1, sz2 = st.columns(2)
                    partner_focus = sz1.selectbox(
                        "Cohort Focus",
                        ["All Clean Surplus", "Active Network Placers", "Greenfield Prospects ($0 Net)"],
                        index=0,
                        key="bd_v62_sur_focus",
                    )
                    min_surp_m = sz2.number_input("Min Surplus ($M)", min_value=0, value=100, step=50, key="bd_v62_sur_min")
                    sized_df = clean_pool[pd.to_numeric(clean_pool["Deposit Surplus ($M)"], errors="coerce").fillna(0.0) >= float(min_surp_m)].copy()
                    cp_act = (
                        pd.to_numeric(sized_df["Total Reciprocal ($M)"], errors="coerce").fillna(0.0) > 0.0
                    ) | (
                        pd.to_numeric(sized_df["Brokered ($M)"], errors="coerce").fillna(0.0) > 0.0
                    )
                    if partner_focus == "Active Network Placers":
                        sized_df = sized_df[cp_act]
                    elif partner_focus.startswith("Greenfield"):
                        sized_df = sized_df[~cp_act]

                    if not sized_df.empty:
                        st.markdown(
                            f"<div style='font-size:0.84rem;color:#0F172A;font-weight:500;margin:4px 0 8px 0;line-height:1.4;'>"
                            f"<strong>{len(sized_df):,} clean surplus banks</strong> hold <strong>${sized_df['Deposit Surplus ($M)'].sum()/1000.0:,.1f}B</strong> "
                            f"in combined deposit surplus (median L/D: <strong>{sized_df['Loans / Dep (%)'].median():.1f}%</strong>).</div>",
                            unsafe_allow_html=True,
                        )
                        st.download_button(
                            f"Export Partner List ({len(sized_df):,} Banks CSV)",
                            data=sized_df[exp_cols].to_csv(index=False).encode("utf-8"),
                            file_name=f"short_line_surplus_partners_{len(sized_df)}banks_{b_selected_q}.csv",
                            mime="text/csv",
                            width="stretch",
                            key="bd_v62_dl_sur_sized",
                        )
                    else:
                        st.markdown("<div style='font-size:0.83rem;color:#0F172A;font-weight:600;margin:4px 0;'>No clean surplus banks match this cohort and minimum surplus.</div>", unsafe_allow_html=True)

            # 4. Full-Universe Quick Search-to-Jump Dossier Launcher
            jump_options = (
                broker_df["Bank Name"].astype(str)
                + " ("
                + broker_df["State"].fillna("").astype(str)
                + " · #"
                + broker_df["FDIC Cert"].fillna(0).astype(int).astype(str)
                + ")"
            ).tolist()
            pick_jump = st.selectbox(
                "Quick-Jump Any Filtered Bank to 12Q Dossier",
                options=jump_options,
                index=None,
                placeholder="Type bank name or Cert # to open 12Q Dossier...",
                key=f"bd_v62_jump_any_{seg_key}",
            )
            if pick_jump is not None:
                if st.button("Open Selected Bank in Full 12Q Dossier ↗", width="stretch", key=f"bd_v62_jump_btn_{seg_key}"):
                    j_idx = jump_options.index(pick_jump)
                    _jump_to_dossier(broker_df.iloc[j_idx])

        # ---------------------------------------------------------------------
        # STATE 2: CUSTOM EXECUTION BASKET (2+ ROWS CHECKED)
        # ---------------------------------------------------------------------
        elif n_sel >= 2:
            basket_df = broker_df.iloc[selected_idx].copy()
            ea_hits = int((pd.to_numeric(basket_df["Open Orders"], errors="coerce") > 0).sum())
            breach_hits = int((pd.to_numeric(basket_df["Brokered Recip ($M)"], errors="coerce") > 0).sum())
            thin_buf = int((pd.to_numeric(basket_df["T1 Buffer (bps)"], errors="coerce") < 100).sum())

            st.markdown(
                f"""
                <div style="background:#1D262F;color:#FFFFFF;padding:10px 13px;border-radius:6px;margin-bottom:8px;">
                    <div style="font-size:0.69rem;color:#E2E8F0;font-weight:700;letter-spacing:0.05em;">
                        CUSTOM EXECUTION BASKET ({n_sel} BANKS SELECTED) &nbsp;&bull;&nbsp; {playbook_perspective.upper()}
                    </div>
                    <div style="font-size:1.05rem;font-weight:700;color:#FFFFFF;margin-top:2px;">
                        Combined Basket Capacity &amp; Compliance Roll-Up
                    </div>
                    <div style="font-size:0.76rem;color:#F8FAFC;margin-top:2px;">
                        Combined Assets: <strong>${basket_df['Assets ($M)'].sum() / 1000.0:,.2f}B</strong> &nbsp;|&nbsp;
                        Avg Target Score: <strong>{basket_df['Target Score'].mean():.1f}</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            bm1, bm2, bm3 = st.columns(3)
            bm1.metric("Basket <=1Y Wall", f"${basket_df['Brok. Mat ≤1Y ($M)'].dropna().sum():,.1f}M", border=True)
            bm2.metric("Untapped Sec. 902", f"${basket_df['Untapped Sec. 902 ($M)'].dropna().sum():,.0f}M", border=True)
            bm3.metric("Med. Cost of Dep", f"{basket_df['Cost of Dep (%)'].median():.2f}%" if basket_df["Cost of Dep (%)"].notna().any() else "N/A", border=True)

            if ea_hits > 0 or breach_hits > 0 or thin_buf > 0:
                warn_bits = []
                if ea_hits > 0:
                    warn_bits.append(f"**{ea_hits}** bank(s) with Open Orders")
                if breach_hits > 0:
                    warn_bits.append(f"**{breach_hits}** bank(s) with RCONG803 > $0")
                if thin_buf > 0:
                    warn_bits.append(f"**{thin_buf}** bank(s) with <100 bps Tier 1 buffer")
                st.warning("Basket Compliance Check: " + " · ".join(warn_bits))
            else:
                st.success(f"ALL CLEAR: All {n_sel} selected banks pass Sec. 29 buffer, 0 Open Orders, and clean Reciprocal status.")

            b_cols = [c for c in ["Bank Name", "State", "Target Score", "Brok. Mat ≤1Y ($M)", "Untapped Sec. 902 ($M)", "T1 Buffer (bps)", "Cost of Dep (%)"] if c in basket_df.columns]
            b_fmt = {k: v for k, v in FMT_MAP.items() if k in b_cols and k != "Target Score"}
            st.dataframe(
                basket_df[b_cols].style.apply(style_workstation_table, axis=None).format(b_fmt, na_rep="—"),
                width="stretch",
                height=300,
                hide_index=True,
                key=f"bd_v6_basket_tbl_{seg_key}_{n_sel}",
                column_config={
                    "Bank Name": st.column_config.TextColumn("Bank Name", pinned=True),
                    "Target Score": st.column_config.ProgressColumn(
                        "Target Score", min_value=0.0, max_value=100.0, format="%.1f"
                    ),
                },
            )

            exp_cols = [c for c in EXPORT_COLS if c in basket_df.columns]
            st.download_button(
                label=f"Download Custom Basket ({n_sel} Banks — All Columns CSV)",
                data=basket_df[exp_cols].to_csv(index=False).encode("utf-8"),
                file_name=f"short_line_custom_basket_{n_sel}banks_{b_selected_q}.csv",
                mime="text/csv",
                width="stretch",
                key=f"bd_v6_dl_basket_{seg_key}",
            )

        # ---------------------------------------------------------------------
        # STATE 3: SINGLE-BANK DEEP PLAYBOOK (EXACTLY 1 ROW CHECKED)
        # ---------------------------------------------------------------------
        else:
            r = broker_df.iloc[selected_idx[0]]
            cert_disp = int(float(r["FDIC Cert"])) if pd.notna(r["FDIC Cert"]) else "N/A"
            eo_cnt = int(r["Open Orders"]) if pd.notna(r["Open Orders"]) else 0
            t1_buf_v = float(r["T1 Buffer (bps)"]) if pd.notna(r["T1 Buffer (bps)"]) else float("nan")
            sec29_ok = (eo_cnt == 0) and pd.notna(t1_buf_v) and (t1_buf_v > 0)
            st.markdown(
                f"""
                <div style="background:#1D262F;color:#FFFFFF;padding:11px 13px;border-radius:6px;margin-bottom:6px;">
                    <div style="font-size:0.68rem;color:#E2E8F0;font-weight:700;letter-spacing:0.05em;">
                        SINGLE-BANK PLAYBOOK &nbsp;&bull;&nbsp; TARGET SCORE {r['Target Score']:.1f} / 100
                    </div>
                    <div style="font-size:1.10rem;font-weight:700;color:#FFFFFF;margin-top:3px;">
                        {r['Bank Name']}
                    </div>
                    <div style="font-size:0.76rem;color:#F8FAFC;margin-top:2px;">
                        Cert #{cert_disp} &bull; {r['State'] or 'US'} &bull; Assets: <strong>${r['Assets ($M)']:,.1f}M</strong> &bull;
                        Regime: <strong>{r['Capital Framework']}</strong> ({t1_buf_v:+.0f} bps vs floor)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            badge_sec29 = ":green-badge[SEC. 29 WELL-CAP]" if sec29_ok else ":red-badge[SEC. 29 CAUTION / ORDER]"
            badge_ord = (
                f":red-badge[{eo_cnt} OPEN ORDER ({r['Order Agency'] or 'REG'})]"
                if eo_cnt > 0
                else ":gray-badge[0 OPEN ORDERS]"
            )
            badge_901 = (
                ":blue-badge[SEC. 901 ELIGIBLE (<$10B)]"
                if r.get("Sec. 901 Eligible") == "Yes (<$10B)"
                else ":gray-badge[>=$10B ASSET TIER]"
            )
            st.markdown(f"{badge_sec29} {badge_ord} {badge_901}")

            # 2026 ROAD Act Sec. 902 Tiered Reciprocal Cap Meter (HTML progress bar)
            cap_m = float(r["Recip. Cap ($M)"]) if pd.notna(r["Recip. Cap ($M)"]) else 0.0
            used_m = float(r["Total Reciprocal ($M)"]) if pd.notna(r["Total Reciprocal ($M)"]) else 0.0
            untapped_m = float(r["Untapped Sec. 902 ($M)"]) if pd.notna(r["Untapped Sec. 902 ($M)"]) else 0.0
            util_pct = float(r["Recip. Cap Used (%)"]) if pd.notna(r["Recip. Cap Used (%)"]) else 0.0
            bar_w = min(max(util_pct, 0.0), 100.0)
            bar_col = "#B91C1C" if util_pct >= 100 else ("#D97706" if util_pct >= 80 else "#2B3F54")
            brecip_v = float(r["Brokered Recip ($M)"]) if pd.notna(r["Brokered Recip ($M)"]) else 0.0

            st.markdown(
                f"""
                <div style="border:1px solid #CBD5E1;border-radius:5px;padding:9px 11px;background:#F8FAFC;margin-bottom:8px;">
                    <div style="display:flex;justify-content:space-between;font-size:0.76rem;font-weight:700;color:#1D262F;">
                        <span>2026 ROAD Act Sec. 902 Tiered Reciprocal Cap</span>
                        <span>{util_pct:.1f}% Used (${used_m:,.1f}M / ${cap_m:,.1f}M)</span>
                    </div>
                    <div style="background:#E2E8F0;border-radius:4px;height:9px;margin:5px 0;overflow:hidden;">
                        <div style="background:{bar_col};width:{bar_w:.1f}%;height:100%;"></div>
                    </div>
                    <div style="display:flex;justify-content:space-between;font-size:0.76rem;color:#0F172A;font-weight:600;">
                        <span>Untapped Runway: <strong>${untapped_m:,.1f}M</strong></span>
                        <span>RCONG803 Breach: <strong style="color:{'#B91C1C' if brecip_v > 0 else '#166534'};">${brecip_v:,.1f}M</strong></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # 6 compact decision metrics
            d1, d2, d3 = st.columns(3)
            d1.metric("Brok. Mat <=1Y", f"${r['Brok. Mat ≤1Y ($M)']:,.1f}M" if pd.notna(r["Brok. Mat ≤1Y ($M)"]) else "—", border=True)
            d2.metric("NSFR Proxy [Est]", f"{r['NSFR Proxy (%) [Est]']:.0f}%" if pd.notna(r["NSFR Proxy (%) [Est]"]) else "—", border=True)
            d3.metric("LCR Proxy [Est]", f"{r['LCR Proxy (%) [Est]']:.0f}%" if pd.notna(r["LCR Proxy (%) [Est]"]) else "—", border=True)

            d4, d5, d6 = st.columns(3)
            d4.metric("Adj. TCE (Post-Tax)", f"{r['Adj. TCE (%)']:.2f}%" if pd.notna(r["Adj. TCE (%)"]) else "—", border=True)
            d5.metric("Uninsured / Pledged", f"{r['Uninsured (%)']:.0f}% / {r['Pledged Sec. (%)']:.0f}%" if (pd.notna(r["Uninsured (%)"]) and pd.notna(r["Pledged Sec. (%)"])) else "—", border=True)
            d6.metric("Cost of Dep / FHLB", f"{r['Cost of Dep (%)']:.2f}% / {r['FHLB / Assets (%)']:.1f}%" if (pd.notna(r["Cost of Dep (%)"]) and pd.notna(r["FHLB / Assets (%)"])) else "—", border=True)

            # Dynamic Maker vs. Taker Action Card
            ltd_v = float(r["Loans / Dep (%)"]) if pd.notna(r["Loans / Dep (%)"]) else 0.0
            nsfr_v = float(r["NSFR Proxy (%) [Est]"]) if pd.notna(r["NSFR Proxy (%) [Est]"]) else 105.0
            tx_v = float(r["Texas Ratio (%)"]) if pd.notna(r["Texas Ratio (%)"]) else 0.0
            brok_1y_v = float(r["Brok. Mat ≤1Y ($M)"]) if pd.notna(r["Brok. Mat ≤1Y ($M)"]) else 0.0
            fhlb_v = float(r["FHLB / Assets (%)"]) if pd.notna(r["FHLB / Assets (%)"]) else 0.0
            plg_v = float(r["Pledged Sec. (%)"]) if pd.notna(r["Pledged Sec. (%)"]) else 0.0

            if is_maker:
                bullets = []
                if not sec29_ok or brecip_v > 0 or tx_v > 50.0:
                    bullets.append("CAUTION / PASS: Verify Section 29 eligibility, open orders, RCONG803 breach, or elevated Texas Ratio before placing term cash.")
                else:
                    bullets.append(f"ELIGIBLE COUNTERPARTY: Clean Sec. 29 buffer ({t1_buf_v:+.0f} bps), 0 open orders, and {tx_v:.1f}% Texas Ratio.")
                if brok_1y_v >= 25.0:
                    bullets.append(f"ACTIVE REFINANCING PIPELINE: ${brok_1y_v:,.1f}M in brokered CDs maturing <=1Y — strong candidate for laddered DTC CD pitches.")
                if nsfr_v < 100.0:
                    bullets.append(f"TERM-CD PRICING LEVERAGE: NSFR Proxy at {nsfr_v:.0f}% [Est] (<100%) signals appetite for >1Y term CDs.")
                if untapped_m >= 100.0 and brecip_v == 0:
                    bullets.append(f"RECIPROCAL CAPACITY: ${untapped_m:,.1f}M untapped Sec. 902 headroom ({util_pct:.1f}% used) for insured network placement.")
                if r["Sec. 901 Eligible"] == "Yes (<$10B)" and pd.notna(r["Sec. 901 Cap ($M)"]):
                    bullets.append(f"SEC. 901 CUSTODIAL ELIGIBLE (<$10B): Up to ${r['Sec. 901 Cap ($M)']:,.1f}M (20% of liabilities) under FDIC proposed rule FIL-69-2026.")
                card_title = "Deposit Maker (Placer) Verdict"
                card_bg, card_bdr = ("#F0FDF4", "#166534") if (sec29_ok and tx_v <= 50 and brecip_v == 0) else ("#FEF2F2", "#B91C1C")
            else:
                bullets = []
                if pd.notna(t1_buf_v) and t1_buf_v < 100:
                    bullets.append(f"PROTECT STATUTORY CLIFF: Only {t1_buf_v:+.0f} bps above {r['Capital Framework']} floor — build cushion before adding wholesale debt.")
                if nsfr_v < 100.0 or brok_1y_v >= 25.0:
                    bullets.append(f"TERM OUT MATURITIES: Shift ${brok_1y_v:,.1f}M <=1Y rollover wall into 18M–36M DTC CDs (100% ASF credit) to lift {nsfr_v:.0f}% NSFR Proxy.")
                if untapped_m >= 50.0 and (plg_v >= 35.0 or (pd.notna(r["Uninsured (%)"]) and float(r["Uninsured (%)"]) >= 25.0)):
                    bullets.append(f"DEPLOY SEC. 902 RUNWAY: ${untapped_m:,.1f}M untapped non-brokered reciprocal capacity can insure corporate/municipal cash and free {plg_v:.0f}% pledged securities.")
                if fhlb_v >= 15.0:
                    bullets.append(f"PRESERVE FHLB COLLATERAL: FHLB/Assets at {fhlb_v:.1f}% — favor unsecured term brokered CDs or reciprocal deposits over additional FHLB super-liens.")
                if ltd_v <= 70.0:
                    bullets.append(f"MONETIZE SURPLUS LIQUIDITY: {ltd_v:.1f}% L/D with ${r['Deposit Surplus ($M)']:,.1f}M deposit surplus — evaluate one-way network fee sweeps or disciplined asset deployment.")
                if not bullets:
                    bullets.append("BALANCED FUNDING PROFILE: Maintain diversified brokered/reciprocal lines and monitor quarterly deposit beta.")
                card_title = "Deposit Taker (Issuer) ALCO Action Plan"
                card_bg, card_bdr = "#FFFBEB", "#B45309"

            bullet_html = "<br/>".join([f"&bull; {b}" for b in bullets])
            st.markdown(
                f"<div style='background:{card_bg};border-left:4px solid {card_bdr};padding:9px 11px;"
                f"border-radius:4px;font-size:0.78rem;color:#1F2937;margin-bottom:9px;line-height:1.45;'>"
                f"<strong style='color:{card_bdr};'>{card_title}:</strong><br/>{bullet_html}</div>",
                unsafe_allow_html=True,
            )

            if st.button(f"Open {r['Bank Name'][:28]} in Full 12Q Dossier ↗", width="stretch", key=f"bd_v6_jump_single_{int(r['_rssd_id'])}"):
                _jump_to_dossier(r)

with st.expander("Deposit Market Glossary, 2026 ROAD Act Sec. 902 / Sec. 901 & LCR/NSFR Proxy Notes", expanded=False):
    st.markdown(BROKERED_DEPOSITS_GLOSSARY_MD)
    st.markdown(
        """
---
**v6 Workstation Notes (Dec 2026):**
- **Section 901 Qualifying Custodial Deposits (FDIC Proposed Rule FIL-69-2026, Nov. 17/20, 2026; statutory exception eff. July 11, 2026):** Institutions with `< $10B` total assets may exclude qualifying custodial deposits placed without third-party placement fees up to **20% of total liabilities** (shown as `Sec. 901 Cap ($M)`).
- **`LCR Proxy (%) [Est]` & `NSFR Proxy (%) [Est]`:** Simplified Call Report approximations derived in memory from unencumbered liquid assets (`0416`-adjusted), insured/uninsured deposit splits, `<=1Y` brokered maturities, repos, unused NDFI commitments, Tier 1 capital, and loan composition. Public Call Reports do not separate operational vs. non-operational wholesale deposits or unused FHLB/Discount Window lines; always confirm covered Category I–IV BHCs against official Reg WW / Pillar 3 disclosures.
"""
    )
