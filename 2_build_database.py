#!/usr/bin/env python3
"""
Short Line | Bank Monitor Research (Public Portfolio Edition)
Regulatory Banking Database Builder & 2026 CBLR (8%) Capital Engine (2_build_database.py)

Builds `public_monitor.db` from normalized FFIEC Call Report, FR Y-9C / Y-9LP,
and stablecoin market staging data to power the 6-tab public Streamlit dashboard:
  1. Industry & Peer Tier Pulse (quarterly_metrics)
  2. BHC Industry & Peer Pulse (bhc_quarterly_metrics — Fed LFI-aligned)
  3. Bank & BHC 12Q Dossier (2026 CBLR 8% capital handling + enforcement_actions)
  4. Stablecoins & Deposit Tokens (stablecoin_market + GENIUS Act Q1 2027 schema)
  5. Brokered Deposit Market (FFIEC Schedules RC-E & RC-O)
  6. International & Trade Finance (FFIEC Schedules RC-C, RC-E Part II, & RC-L)

Key Regulatory Logic Included:
  - 2026 Community Bank Leverage Ratio (CBLR) Final Rule (effective July 1, 2026):
      * Detects CBLR-electing institutions (< $10B assets) via Schedule RC-R Part I
        Item 31.a or structural RC-R Part I reporting signature (Tier 1 Leverage
        reported while risk-based ratios CET1 / Tier 1 RBC / Total RBC are omitted).
      * Applies the > 8.0% Tier 1 Leverage minimum (from July 1, 2026 onward; > 9.0%
        prior) and 7.0% grace-period floor, computing exact leverage buffers in bps
        and Prompt Corrective Action (PCA) status.
  - Peer-Tier Benchmarking:
      * Computes within-(report_date, asset_tier) percentile rankings (0–100) across
        capital, asset quality, earnings, liquidity, and funding metrics.

Usage:
    # Run with built-in multi-quarter sample data (incl. CBLR 8% community banks):
    python 2_build_database.py --demo

    # Build from staged parquet/CSV files:
    python 2_build_database.py \
        --bank-input data/staged_ffiec_banks.parquet \
        --bhc-input data/staged_fry9c_bhcs.parquet \
        --stablecoin-input data/staged_defillama.parquet
"""

import argparse
import os
import sqlite3
from typing import Optional, Tuple

import numpy as np
import pandas as pd

# =============================================================================
# 1. REGULATORY CONSTANTS (2026 CBLR FINAL RULE)
# =============================================================================
CBLR_RULE_EFFECTIVE_DATE = "2026-07-01"  # Joint FDIC/OCC/FRB Final Rule
CBLR_MIN_POST_JULY_2026 = 8.0            # > 8.0% Tier 1 Leverage Ratio
CBLR_MIN_PRE_JULY_2026 = 9.0             # > 9.0% prior to July 1, 2026
CBLR_GRACE_FLOOR = 7.0                   # <= 7.0% exits CBLR grace period

PUBLIC_BANK_COLUMNS = [
    # Identifiers & Charter / Regulator Metadata (for Consent Order joins)
    "cert_number",
    "rssd_id",
    "parent_rssd_id",
    "bank_name",
    "city",
    "state",
    "charter_class",             # 'N', 'SM', 'NM', 'SB', 'OI'
    "primary_federal_regulator", # 'OCC', 'FDIC', 'FRB'
    "report_date",
    "asset_tier",
    "total_assets",              # $ thousands
    "total_deposits",            # $ thousands
    "total_loans",               # $ thousands
    # 2026 CBLR (8%) vs. Standardized Basel III Capital Framework
    "is_cblr_bank",
    "capital_framework",
    "cblr_min_threshold",
    "cblr_buffer_bps",
    "pca_capital_status",
    "capital_display_summary",
    "cet1_ratio",
    "tier1_rbc_ratio",
    "total_rbc_ratio",
    "tier1_leverage_ratio",
    "tce_ratio",
    "adj_tce_ratio",
    # Standard Credit, Earnings & Liquidity Ratios
    "npa_to_assets",
    "texas_ratio",
    "cre_to_tier1_acl",
    "acl_to_npl",
    "roa",
    "roe",
    "nim",
    "cost_of_funds",
    "efficiency_ratio",
    "ltd_ratio",
    "liquid_assets_to_assets",
    "liq_to_uninsured",
    # Tab 5: Brokered Deposit Market (Schedule RC-E & RC-O)
    "uninsured_deposits",
    "uninsured_dep_pct",
    "brokered_deposits",
    "brokered_dep_pct",
    "reciprocal_deposits",
    "reciprocal_dep_pct",
    "wholesale_funding_pct",
    # Tab 6: International & Trade Finance (Schedules RC-C, RC-E Part II, RC-L)
    "foreign_office_deposits",
    "foreign_dep_pct",
    "foreign_loans",
    "foreign_loans_pct",
    "trade_finance_loans",
    "standby_letters_of_credit",
    "commercial_letters_of_credit",
    "total_trade_lc_exposure",
    # Peer-Tier Percentiles (0–100 within asset_tier & report_date)
    "pct_tier1_leverage",
    "pct_npa_to_assets",
    "pct_texas_ratio",
    "pct_cre_concentration",
    "pct_roa",
    "pct_ltd_ratio",
    "pct_uninsured_dep",
    "pct_brokered_dep",
]


# =============================================================================
# 2. PEER TIERS, CHARTER MAPPING & 2026 CBLR (8%) CAPITAL ENGINE
# =============================================================================
def assign_asset_tier(total_assets_thousands: pd.Series) -> pd.Series:
    """Assigns standard 4-bucket supervisory asset tiers from total assets ($ thousands)."""
    conditions = [
        total_assets_thousands >= 100_000_000,
        (total_assets_thousands >= 10_000_000) & (total_assets_thousands < 100_000_000),
        (total_assets_thousands >= 1_000_000) & (total_assets_thousands < 10_000_000),
    ]
    choices = ["≥ $100B", "$10B–$100B", "$1B–$10B"]
    return pd.Series(np.select(conditions, choices, default="< $1B"), index=total_assets_thousands.index)


def infer_primary_regulator(charter_class: pd.Series) -> pd.Series:
    """Maps FFIEC BKCLASS codes to primary federal banking supervisor."""
    mapping = {
        "N": "OCC",   # National Bank
        "SB": "OCC",  # Federal Savings Association
        "SM": "FRB",  # State Member Bank
        "NM": "FDIC", # State Non-Member Bank
        "OI": "FDIC", # Insured State Branch / Other Insured
    }
    return charter_class.astype(str).str.upper().map(mapping).fillna("FDIC")


def apply_cblr_and_pca_logic(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detects Community Bank Leverage Ratio (CBLR) institutions and computes
    2026 statutory thresholds (8.0% effective July 1, 2026; 9.0% prior),
    leverage buffers in bps, and PCA capital status.
    """
    df = df.copy()

    if "cblr_election_flag" in df.columns:
        explicit = df["cblr_election_flag"].fillna(0).astype(int) == 1
    else:
        explicit = pd.Series(False, index=df.index)

    inferred = (
        (df["total_assets"] < 10_000_000)
        & df["tier1_leverage_ratio"].notna()
        & df["cet1_ratio"].isna()
        & df["total_rbc_ratio"].isna()
    )
    df["is_cblr_bank"] = (explicit | inferred).astype(int)

    r_dates = df["report_date"].astype(str)
    df["cblr_min_threshold"] = np.where(
        df["is_cblr_bank"] == 1,
        np.where(r_dates >= CBLR_RULE_EFFECTIVE_DATE, CBLR_MIN_POST_JULY_2026, CBLR_MIN_PRE_JULY_2026),
        np.nan,
    )

    df["cblr_buffer_bps"] = np.where(
        df["is_cblr_bank"] == 1,
        (df["tier1_leverage_ratio"] - df["cblr_min_threshold"]) * 100.0,
        np.nan,
    )

    frameworks, pca_statuses, summaries = [], [], []
    for _, row in df.iterrows():
        if row["is_cblr_bank"] == 1:
            thresh = row["cblr_min_threshold"]
            lev = row["tier1_leverage_ratio"]
            buf = row["cblr_buffer_bps"]
            fw = f"CBLR ({thresh:.0f}%)"
            if pd.isna(lev):
                st, summ = "Unreported", f"{fw}: Lev N/A"
            elif lev > thresh:
                st, summ = "Well Capitalized (CBLR)", f"{fw}: {lev:.1f}% Lev ({buf:+.0f} bps)"
            elif lev > CBLR_GRACE_FLOOR:
                st, summ = "CBLR Grace Period", f"{fw} Grace: {lev:.1f}% Lev ({buf:+.0f} bps)"
            else:
                st, summ = "Below CBLR Floor", f"{fw} Breach: {lev:.1f}% Lev ({buf:+.0f} bps)"
        else:
            fw = "Standardized (Basel III)"
            cet1 = row.get("cet1_ratio", np.nan)
            t1_rbc = row.get("tier1_rbc_ratio", np.nan)
            trbc = row.get("total_rbc_ratio", np.nan)
            lev = row.get("tier1_leverage_ratio", np.nan)

            well_cap = (
                (pd.notna(cet1) and cet1 >= 6.5)
                and (pd.isna(t1_rbc) or t1_rbc >= 8.0)
                and (pd.notna(trbc) and trbc >= 10.0)
                and (pd.notna(lev) and lev >= 5.0)
            )
            adeq_cap = (
                (pd.notna(cet1) and cet1 >= 4.5)
                and (pd.isna(t1_rbc) or t1_rbc >= 6.0)
                and (pd.notna(trbc) and trbc >= 8.0)
                and (pd.notna(lev) and lev >= 4.0)
            )
            if well_cap:
                st = "Well Capitalized"
            elif adeq_cap:
                st = "Adequately Capitalized"
            else:
                st = "Undercapitalized"

            cet1_s = f"{cet1:.1f}%" if pd.notna(cet1) else "N/A"
            lev_s = f"{lev:.1f}%" if pd.notna(lev) else "N/A"
            summ = f"Basel III: {cet1_s} CET1 | {lev_s} Lev"

        frameworks.append(fw)
        pca_statuses.append(st)
        summaries.append(summ)

    df["capital_framework"] = frameworks
    df["pca_capital_status"] = pca_statuses
    df["capital_display_summary"] = summaries
    return df


# =============================================================================
# 3. PEER-TIER PERCENTILE RANKINGS
# =============================================================================
def compute_peer_percentiles(df: pd.DataFrame) -> pd.DataFrame:
    """Computes within-(report_date, asset_tier) percentile ranks (0–100)."""
    df = df.copy()
    pct_map = {
        "tier1_leverage_ratio": "pct_tier1_leverage",
        "npa_to_assets": "pct_npa_to_assets",
        "texas_ratio": "pct_texas_ratio",
        "cre_to_tier1_acl": "pct_cre_concentration",
        "roa": "pct_roa",
        "ltd_ratio": "pct_ltd_ratio",
        "uninsured_dep_pct": "pct_uninsured_dep",
        "brokered_dep_pct": "pct_brokered_dep",
    }
    grp = df.groupby(["report_date", "asset_tier"], observed=True)
    for raw_col, pct_col in pct_map.items():
        if raw_col in df.columns:
            df[pct_col] = grp[raw_col].rank(pct=True) * 100.0
        else:
            df[pct_col] = np.nan
    return df


# =============================================================================
# 4. SUPPORTING TABLES (BHC LFI, ENFORCEMENT ORDERS, STABLECOINS & TOKENS)
# =============================================================================
def create_supporting_tables(
    conn: sqlite3.Connection,
    bhc_df: Optional[pd.DataFrame],
    stable_df: Optional[pd.DataFrame],
) -> None:
    """Creates supporting tables for BHC Pulse, 12Q Dossier Management, and Stablecoins tabs."""
    if bhc_df is not None and not bhc_df.empty:
        bhc_df.to_sql("bhc_quarterly_metrics", conn, if_exists="replace", index=False)
    else:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bhc_quarterly_metrics (
                rssd_id INTEGER,
                bhc_name TEXT,
                city TEXT,
                state TEXT,
                report_date TEXT,
                asset_tier TEXT,
                consolidated_assets REAL,
                cet1_ratio REAL,
                tier1_leverage_ratio REAL,
                slr_ratio REAL,
                tce_ratio REAL,
                adj_tce_ratio REAL,
                liquid_assets_to_st_wholesale REAL,
                uninsured_dep_pct REAL,
                double_leverage_ratio REAL,
                parent_cash_to_st_debt REAL,
                efficiency_ratio REAL,
                roa REAL,
                open_frb_enforcement_count INTEGER DEFAULT 0,
                PRIMARY KEY (rssd_id, report_date)
            )
        """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS enforcement_actions (
            action_id TEXT PRIMARY KEY,
            cert_number INTEGER,
            rssd_id INTEGER,
            entity_level TEXT,
            institution_name TEXT,
            regulator TEXT,
            action_type TEXT,
            status TEXT,
            issue_date TEXT,
            termination_date TEXT,
            docket_number TEXT,
            summary TEXT,
            source_url TEXT
        )
    """)

    if stable_df is not None and not stable_df.empty:
        stable_df.to_sql("stablecoin_market", conn, if_exists="replace", index=False)
    else:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stablecoin_market (
                symbol TEXT,
                issuer_name TEXT,
                peg_currency TEXT,
                as_of_date TEXT,
                circulating_supply_usd REAL,
                change_7d_pct REAL,
                change_30d_pct REAL,
                peg_price_usd REAL,
                primary_reserve_custodian TEXT,
                custodian_cert_number INTEGER,
                PRIMARY KEY (symbol, as_of_date)
            )
        """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS ppsi_filings (
            filing_id TEXT PRIMARY KEY,
            issuer_name TEXT,
            parent_cert_number INTEGER,
            parent_rssd_id INTEGER,
            primary_regulator TEXT,
            form_type TEXT,
            report_date TEXT,
            outstanding_issuance_usd REAL,
            mint_volume_usd REAL,
            redemption_volume_usd REAL,
            reserve_insured_deposits_usd REAL,
            reserve_treasuries_usd REAL,
            reserve_repo_usd REAL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS deposit_tokens (
            token_name TEXT PRIMARY KEY,
            network_operator TEXT,
            issuing_bank_name TEXT,
            cert_number INTEGER,
            ledger_architecture TEXT,
            fdic_insured_deposit_status TEXT,
            launch_status TEXT,
            use_case_focus TEXT
        )
    """)


# =============================================================================
# 5. SYNTHETIC DEMO STAGING DATA
# =============================================================================
def generate_synthetic_staging() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generates sample multi-quarter data including CBLR (8%) community banks."""
    rng = np.random.default_rng(42)
    dates = ["2026-03-31", "2026-06-30", "2026-09-30"]
    banks = [
        (99001, 1001, 2001, "Heartland Commercial Bank", "Omaha", "NE", "NM", 4_200_000, False),
        (99002, 1002, 2002, "Meridian State Bank", "Austin", "TX", "SM", 2_850_000, False),
        (99003, 1003, 2003, "Pacific Coast Commerce", "San Francisco", "CA", "N", 24_500_000, False),
        (99004, 1004, 2004, "Valley Trust & Savings", "Boise", "ID", "NM", 680_000, True),
        (99005, 1005, 2005, "Summit National Bank", "New York", "NY", "N", 210_000_000, False),
        (99006, 1006, 2006, "Prairie Community Bank", "Des Moines", "IA", "NM", 420_000, True),
    ]

    rows = []
    for cert, rssd, prssd, name, city, st, bk, base_assets, is_cblr in banks:
        for q_idx, rdate in enumerate(dates):
            assets = base_assets * (1 + 0.015 * q_idx)
            deposits = assets * 0.84
            loans = deposits * rng.uniform(0.72, 0.92)
            if is_cblr:
                cet1, t1_rbc, trbc = np.nan, np.nan, np.nan
                lev = 10.6 + 0.1 * q_idx if cert == 99004 else 8.35 + 0.05 * q_idx
            else:
                cet1 = 11.4 - 0.1 * q_idx
                t1_rbc = cet1 + 0.4
                trbc = cet1 + 1.6
                lev = 9.1 - 0.05 * q_idx

            rows.append({
                "cert_number": cert, "rssd_id": rssd, "parent_rssd_id": prssd,
                "bank_name": name, "city": city, "state": st, "charter_class": bk,
                "report_date": rdate,
                "total_assets": round(assets, 1),
                "total_deposits": round(deposits, 1),
                "total_loans": round(loans, 1),
                "cet1_ratio": round(cet1, 2) if pd.notna(cet1) else np.nan,
                "tier1_rbc_ratio": round(t1_rbc, 2) if pd.notna(t1_rbc) else np.nan,
                "total_rbc_ratio": round(trbc, 2) if pd.notna(trbc) else np.nan,
                "tier1_leverage_ratio": round(lev, 2),
                "tce_ratio": round(lev - 0.3, 2),
                "adj_tce_ratio": round(lev - 1.0, 2),
                "npa_to_assets": 1.15, "texas_ratio": 14.2, "cre_to_tier1_acl": 162.0,
                "acl_to_npl": 152.0, "roa": 1.04, "roe": 10.6, "nim": 3.31,
                "cost_of_funds": 2.24, "efficiency_ratio": 58.2,
                "ltd_ratio": round((loans / deposits) * 100.0, 1),
                "liquid_assets_to_assets": 22.4, "liq_to_uninsured": 134.0,
                "uninsured_deposits": round(deposits * 0.34, 1), "uninsured_dep_pct": 34.0,
                "brokered_deposits": round(deposits * 0.085, 1), "brokered_dep_pct": 8.5,
                "reciprocal_deposits": round(deposits * 0.035, 1), "reciprocal_dep_pct": 3.5,
                "wholesale_funding_pct": 12.7,
                "foreign_office_deposits": round(deposits * (0.14 if cert == 99005 else 0.0), 1),
                "foreign_dep_pct": 14.0 if cert == 99005 else 0.0,
                "foreign_loans": round(loans * (0.18 if cert == 99005 else 0.0), 1),
                "foreign_loans_pct": 18.0 if cert == 99005 else 0.0,
                "trade_finance_loans": round(loans * (0.09 if cert == 99005 else 0.005), 1),
                "standby_letters_of_credit": round(assets * (0.045 if cert == 99005 else 0.004), 1),
                "commercial_letters_of_credit": round(assets * (0.022 if cert == 99005 else 0.001), 1),
                "total_trade_lc_exposure": round(assets * (0.12 if cert == 99005 else 0.009), 1),
            })

    bhc_df = pd.DataFrame([{
        "rssd_id": 2005, "bhc_name": "Summit Bancorp", "city": "New York", "state": "NY",
        "report_date": "2026-09-30", "asset_tier": "≥ $100B", "consolidated_assets": 225_000_000,
        "cet1_ratio": 13.4, "tier1_leverage_ratio": 9.1, "slr_ratio": 6.4,
        "tce_ratio": 8.9, "adj_tce_ratio": 8.7,
        "liquid_assets_to_st_wholesale": 185.0, "uninsured_dep_pct": 41.2,
        "double_leverage_ratio": 102.4, "parent_cash_to_st_debt": 240.0,
        "efficiency_ratio": 55.2, "roa": 1.18, "open_frb_enforcement_count": 0,
    }])

    stable_df = pd.DataFrame([{
        "symbol": "USDC", "issuer_name": "Circle Internet Financial", "peg_currency": "USD",
        "as_of_date": "2026-12-15", "circulating_supply_usd": 44_200_000_000,
        "change_7d_pct": 1.4, "change_30d_pct": 5.8, "peg_price_usd": 1.0000,
        "primary_reserve_custodian": "Bank of New York Mellon / BlackRock", "custodian_cert_number": 639,
    }])

    return pd.DataFrame(rows), bhc_df, stable_df


# =============================================================================
# 6. BUILD PIPELINE & CLI
# =============================================================================
def build_public_database(
    bank_df: pd.DataFrame,
    bhc_df: Optional[pd.DataFrame] = None,
    stable_df: Optional[pd.DataFrame] = None,
    public_db: str = "public_monitor.db",
) -> None:
    bank_df = bank_df.copy()
    bank_df["asset_tier"] = assign_asset_tier(bank_df["total_assets"])
    if "primary_federal_regulator" not in bank_df.columns and "charter_class" in bank_df.columns:
        bank_df["primary_federal_regulator"] = infer_primary_regulator(bank_df["charter_class"])

    bank_df = apply_cblr_and_pca_logic(bank_df)
    bank_df = compute_peer_percentiles(bank_df)

    keep_cols = [c for c in PUBLIC_BANK_COLUMNS if c in bank_df.columns]
    export_df = bank_df[keep_cols].sort_values(["cert_number", "report_date"]).reset_index(drop=True)

    if os.path.exists(public_db):
        os.remove(public_db)

    conn = sqlite3.connect(public_db)
    try:
        export_df.to_sql("quarterly_metrics", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX idx_qm_cert_date ON quarterly_metrics (cert_number, report_date)")
        conn.execute("CREATE INDEX idx_qm_tier_date ON quarterly_metrics (asset_tier, report_date)")
        create_supporting_tables(conn, bhc_df, stable_df)
        conn.commit()
    finally:
        conn.close()

    print(f"[OK] Built public_monitor.db: {public_db} ({len(export_df)} rows, {len(export_df.columns)} cols)")


def _load_table(path: Optional[str]) -> Optional[pd.DataFrame]:
    if not path or not os.path.exists(path):
        return None
    return pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Short Line — Public Portfolio Database Builder")
    parser.add_argument("--demo", action="store_true", help="Run with built-in multi-quarter sample data")
    parser.add_argument("--bank-input", type=str, help="Staged FFIEC bank metrics (.parquet or .csv)")
    parser.add_argument("--bhc-input", type=str, help="Staged FR Y-9C / Y-9LP BHC metrics (.parquet or .csv)")
    parser.add_argument("--stablecoin-input", type=str, help="Staged DefiLlama stablecoin feed (.parquet or .csv)")
    parser.add_argument("--public-db", type=str, default="public_monitor.db", help="Public SQLite output path")
    args = parser.parse_args()

    if args.demo or not args.bank_input:
        bank_df, bhc_df, stable_df = generate_synthetic_staging()
    else:
        bank_df = _load_table(args.bank_input)
        bhc_df = _load_table(args.bhc_input)
        stable_df = _load_table(args.stablecoin_input)

    build_public_database(bank_df, bhc_df, stable_df, public_db=args.public_db)


if __name__ == "__main__":
    main()
