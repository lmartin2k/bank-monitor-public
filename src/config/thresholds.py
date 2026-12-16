"""Centralized regulatory, supervisory, and private-analyst threshold constants.

Serving as a single source of truth for both pandas Styler cell highlighting
and Plotly ``add_hline`` reference lines ensures visual alerts never drift
out of sync across Bank Subsidiary and Parent Holding Company pages.
"""

from __future__ import annotations

# ==========================================
# BANK SUBSIDIARY PEER ASSET TIERS
# ==========================================
TIER_LARGE: str = "Large / G-SIB (>$100B)"
TIER_REGIONAL: str = "Regional ($10B-$100B)"
TIER_MID_COMMUNITY: str = "Mid-Community ($1B-$10B)"
TIER_SMALL_COMMUNITY: str = "Small Community (<$1B)"
TIER_ORDER: list[str] = [
    TIER_LARGE,
    TIER_REGIONAL,
    TIER_MID_COMMUNITY,
    TIER_SMALL_COMMUNITY,
]

ASSET_TIER_LARGE_MIN_M: float = 100_000.0        # $100B in $ Millions
ASSET_TIER_REGIONAL_MIN_M: float = 10_000.0      # $10B in $ Millions
ASSET_TIER_MID_COMMUNITY_MIN_M: float = 1_000.0  # $1B in $ Millions

# ==========================================
# BHC FEDERAL RESERVE TAILORING TIERS (FR Y-9C)
# ==========================================
BHC_TIER_GSIB: str = "G-SIB / Cat I–II (≥$250B)"
BHC_TIER_LARGE_REG: str = "Large Regional / Cat III–IV ($100B–$250B)"
BHC_TIER_MIDSIZE: str = "Mid-Size Regional ($10B–$100B)"
BHC_TIER_SMALL: str = "Small BHC ($3B–$10B)"
BHC_TIER_ORDER: list[str] = [
    BHC_TIER_GSIB,
    BHC_TIER_LARGE_REG,
    BHC_TIER_MIDSIZE,
    BHC_TIER_SMALL,
]

# ==========================================
# 1. CAPITAL ADEQUACY & PCA THRESHOLDS (%)
# ==========================================
PCA_T1_LEV_WELL_CAP: float = 5.0
PCA_T1_LEV_UNDERCAP: float = 4.0
PCA_T1_LEV_CRITICAL: float = 2.0
BROKERED_T1_LEV_BUFFER: float = 5.5

BASEL_CET1_BUFFER: float = 7.0
BASEL_CET1_UNDERCAP: float = 4.5
BASEL_TOTAL_RBC_WELL_CAP: float = 10.0
BASEL_TOTAL_RBC_UNDERCAP: float = 8.0

# Private-Analyst Adjusted Tangible Common Equity (%)
ADJ_TCE_WATCH: float = 7.0
ADJ_TCE_SEVERE: float = 5.0
ADJ_TCE_CRITICAL: float = 0.0

# Unrealized AFS + HTM G/L as % of CET1 Capital
UNRL_GL_CET1_WATCH: float = -25.0
UNRL_GL_CET1_SEVERE: float = -50.0
UNRL_GL_CET1_FULL_EROSION: float = -100.0

# ==========================================
# 2. ASSET QUALITY & CRE CONCENTRATION (%)
# ==========================================
TEXAS_RATIO_WATCH: float = 50.0
TEXAS_RATIO_SEVERE: float = 100.0

NPA_TO_ASSETS_WATCH: float = 2.0
NPA_TO_ASSETS_SEVERE: float = 5.0

CRE_CAP_WATCH: float = 250.0
CRE_CAP_GUIDANCE: float = 300.0        # FDIC FIL-104-2006
CD_CAP_GUIDANCE: float = 100.0         # FDIC FIL-104-2006
CRE_3YR_GROWTH_GUIDANCE: float = 50.0  # FDIC FIL-104-2006

NCO_RATE_ELEVATED: float = 1.0
ACL_NPL_FULL_COVERAGE: float = 100.0
NDFI_CAP_CONCENTRATION: float = 100.0

# ==========================================
# 3. EARNINGS & EFFICIENCY
# ==========================================
ROA_STRONG: float = 1.0
ROA_WEAK: float = 0.5
ROA_BREAKEVEN: float = 0.0

PPNR_STRONG: float = 1.5
PPNR_THIN: float = 0.75

ROTCE_STRONG: float = 12.0
ROTCE_HURDLE: float = 8.0

EFFICIENCY_STRONG: float = 65.0
EFFICIENCY_WEAK: float = 80.0

NIM_4Q_CHG_WATCH_BPS: float = -25.0
NIM_4Q_CHG_SEVERE_BPS: float = -50.0

# ==========================================
# 4. LIQUIDITY, FUNDING & MARKET RISK
# ==========================================
UNINSURED_DEP_WATCH: float = 40.0
UNINSURED_DEP_SEVERE: float = 50.0

LIQ_TO_UNINSURED_WATCH: float = 100.0
LIQ_TO_UNINSURED_SEVERE: float = 50.0

LTD_STRETCH: float = 90.0
LTD_LOANED_UP: float = 100.0
LTD_SURPLUS_STRONG: float = 60.0

LIQUID_ASSETS_THIN: float = 12.0
LIQUID_ASSETS_SURPLUS_STRONG: float = 30.0

BROKERED_DEP_WATCH: float = 15.0
BROKERED_DEP_HIGH: float = 20.0
BROKERED_ROLLOVER_ACTIVE_M: float = 25.0
BROKERED_ROLLOVER_STRONG_M: float = 100.0

FHLB_ASSETS_ACTIVE: float = 10.0
FHLB_ASSETS_WATCH: float = 15.0
FHLB_ASSETS_SEVERE: float = 20.0

NIB_CORE_BENCHMARK: float = 20.0
RES_DURATION_WATCH: float = 25.0

# ==========================================
# 5. COMPOSITE DISTRESS & ANOMALY SCORES
# ==========================================


# ==========================================
# 6. PARENT HOLDING COMPANY (FR Y-9LP) THRESHOLDS
# ==========================================
DOUBLE_LEVERAGE_WATCH: float = 120.0     # Federal Reserve supervisory red flag
DOUBLE_LEVERAGE_SEVERE: float = 135.0
PARENT_DTE_WATCH: float = 25.0           # Parent-only debt / parent equity (%)
PARENT_DTE_SEVERE: float = 40.0
PARENT_CASH_RUNWAY_WATCH: float = 1.0    # Years of parent operating + interest expense
PARENT_CASH_RUNWAY_SEVERE: float = 0.5
SUB_DIV_RELIANCE_WATCH: float = 80.0     # Bank dividends / parent total income (%)
SUB_DIV_RELIANCE_SEVERE: float = 100.0
NONBANK_SHARE_WATCH: float = 15.0        # Non-bank assets / consolidated BHC assets (%)
NONBANK_SHARE_SEVERE: float = 30.0
