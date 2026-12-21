"""Contextual "What This Unlocks" chart insight captions for Entity Dossier views.

Keeping all analytical captions in a single module allows wording updates
without modifying Streamlit layout code.
"""

from __future__ import annotations

CHART_NOTES: dict[str, str] = {
    # Overview & 5-Gate Scorecard
    "overview_5gate": (
        "Flags simultaneous multi-pillar breakdown—especially when Unrealized Losses "
        "(< -25%) converge with high Uninsured Deposits (> 40%)."
    ),
    "overview_bs": (
        "Separates organic balance-sheet expansion from defensive shrinking or "
        "deposit outflows forcing wholesale borrowing."
    ),

    # C — Capital Adequacy
    "cap_stack": (
        "Reveals Tier 2 debt reliance (Total RBC vs. CET1), mark-to-market AOCI/HTM "
        "erosion (Reported vs. Adjusted CET1), and headroom above the 4% PCA leverage floor."
    ),
    "scor_proxy": (
        "Signals rising probability of a confidential CAMELS downgrade to 3–5 well "
        "ahead of on-site exam cycles (≥ 50 Watch, ≥ 75 High Risk)."
    ),
    "camels_z": (
        "Measures multi-pillar peer divergence within the bank's asset tier "
        "(> +1.50 flags a statistical distress outlier)."
    ),
    "bank_z": (
        "Quantifies distance to default—how many standard deviations of earnings "
        "volatility would wipe out the equity buffer (< 10 signals thin resilience)."
    ),
    "altman_z": (
        "Tracks directional insolvency pressure across liquidity, retained earnings, "
        "operating income, and leverage (focus on the slope rather than the 2.60 corporate cutoff)."
    ),

    # A — Asset Quality & CRE
    "cre_cd": (
        "Distinguishes speculative construction risk (C&D ≥ 100%) from stabilized "
        "commercial property concentration (Total CRE ≥ 300%)."
    ),
    "npa_nco": (
        "Exposes the lag between delinquency and loss recognition—rising NPAs with "
        "flat charge-offs can signal delayed write-downs."
    ),
    "texas_ratio": (
        "Tests whether bad assets are outpacing tangible capital plus reserves "
        "(> 50% Watch, > 100% severe solvency strain)."
    ),
    "acl_npl": (
        "Shows reserve adequacy per dollar of nonperforming loans—falling coverage "
        "during rising NPAs signals under-reserving to protect earnings."
    ),
    "cre_growth_3y": (
        "Captures rapid CRE buildup—pairing ≥ 50% 3-year growth with ≥ 300% CRE "
        "triggers heightened interagency supervisory scrutiny."
    ),
    "npl_z": (
        "Detects sudden credit inflection points against the bank's own 3-year baseline "
        "(> +2.0 SD flags an abnormal break even at low absolute levels)."
    ),
    "ndfi_vol": (
        "Surfaces off-balance-sheet draw risk—large Unused Commitments can convert "
        "into sudden liquidity drains during market stress."
    ),
    "ndfi_cap": (
        "Measures shadow-bank capital concentration on the same loss-absorbing basis "
        "as CRE (> 100% of Tier 1 + ACL draws supervisory scrutiny)."
    ),
    "ndfi_mix": (
        "Pinpoints which non-bank sub-sector (Mortgage, Business, PE, Consumer, Other) "
        "drives indirect credit and liquidity exposure."
    ),

    # E — Earnings & Efficiency
    "ppnr_roa": (
        "The spread between PPNR and ROA isolates credit provisions and taxes—"
        "separating a temporary reserve shock from a core revenue collapse."
    ),
    "nim_cod": (
        "Visualizes real-time deposit beta—showing how rapidly rising deposit costs "
        "are compressing net interest margin."
    ),
    "rotce": (
        "Core Wall Street franchise test—shows whether the bank earns above its ~8% "
        "cost of equity on tangible capital (≥ 12% strong franchise)."
    ),
    "efficiency": (
        "Measures operating discipline—how many cents of overhead it costs to generate "
        "$1 of revenue (< 65% strong, > 80% bloated or revenue-starved)."
    ),
    "fee_inc": (
        "Shows revenue diversification—higher fee income cushions earnings when rate "
        "cycles squeeze lending spreads."
    ),
    "op_lev": (
        "Quantitative proxy for Management ('M')—positive values confirm revenue is "
        "growing faster than operating expenses."
    ),

    # L — Liquidity & Funding
    "dep_franchise": (
        "Distinguishes sticky 0%-cost operating accounts (NIB) from runnable uninsured "
        "balances and rate-sensitive brokered hot money."
    ),
    "liq_fhlb": (
        "Reveals whether the liquidity cushion is organic or propped up by "
        "collateralized FHLB borrowing (> 15% FHLB signals strain)."
    ),
    "unins_vs_liq": (
        "Direct run-survival check—if Uninsured Deposits sit far above Liquid Assets, "
        "a rapid outflow requires emergency FHLB or Fed borrowing."
    ),
    "ltd": (
        "Gauges balance-sheet stretch—ratios above 90%–100% indicate the bank is "
        "'loaned up' and reliant on non-deposit funding."
    ),
    "unins_z": (
        "Flags statistically abnormal uninsured deposit flight (< -2.0 SD) or hot-money "
        "inflows (> +2.0 SD) against the bank's 3-year norm."
    ),
    "repos": (
        "Spots urgent short-term wholesale cash needs at regional/community banks "
        "(note: large repo books at G-SIBs reflect normal market-making)."
    ),

    # S — Sensitivity to Market Risk
    "unrl_dollars": (
        "Separates AFS losses (mark-to-market) from HTM losses (locked on the balance "
        "sheet unless tainted) in raw dollar terms."
    ),
    "unrl_cet1": (
        "Measures pre-tax capital drag if securities had to be liquidated "
        "(< -25% Watch, < -50% Severe; typically an earnings drag if funding is sticky)."
    ),
    "res_duration": (
        "Tracks combined long-duration housing exposure (> 25% creates negative "
        "convexity / extension risk when higher rates halt refinancing)."
    ),
}
