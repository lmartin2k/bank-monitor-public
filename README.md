# Short Line | Bank Monitor Research (Public Portfolio Edition)

An end-to-end regulatory banking analytics and financial surveillance platform built with **Python, SQLite, and Streamlit**. Designed to ingest and normalize **FFIEC Call Reports**, **Federal Reserve FR Y-9C / Y-9LP** holding-company filings, federal enforcement feeds, and stablecoin market data into an interactive, peer-benchmarked research application.

---

## Core Capabilities & Dashboard Architecture

The public Streamlit application (`app_public.py`) is organized into six analytical modules powered by `public_monitor.db`:

1. **Industry & Peer Tier Pulse (`FFIEC Call Reports`)**
   * Segments ~4,500 U.S. depository institutions into four supervisory asset tiers (`≥ $100B`, `$10B–$100B`, `$1B–$10B`, `< $1B`).
   * Implements the **July 1, 2026 Community Bank Leverage Ratio (CBLR) Final Rule**, automatically detecting CBLR-electing community banks (`< $10B` assets) from Schedule RC-R Part I signatures and evaluating them against the **> 8.0% Tier 1 Leverage minimum** (and **7.0% grace-period floor**) rather than Standardized Basel III risk-based capital minimums.
2. **BHC Industry & Peer Pulse (`FR Y-9C / Y-9LP`)**
   * Evaluates Bank Holding Companies across pillars aligned with the Federal Reserve's **Large Financial Institution (LFI) Rating System**:
     * *Capital Planning & Positions:* Consolidated CET1, Tier 1 Leverage, and Adjusted TCE (including AOCI).
     * *Liquidity Risk Management & Parent-Only Metrics:* Consolidated liquid assets to short-term wholesale funding plus parent-only **Double Leverage Ratio** and **Parent Cash / Short-Term Debt** (`FR Y-9LP`).
     * *Governance & Controls:* Efficiency ratios, ROA, and open FRB enforcement tracking.
3. **Bank & BHC 12Q Dossier**
   * Institution-level multi-quarter diagnostic featuring **CBLR (8%) vs. Basel III** framework badges, within-peer-tier percentile rankings (`0–100`), parent holding-company LFI roll-ups, and a **Management & Regulatory Enforcement** subtab tracking open and historical **OCC, FDIC, FRB, and State Consent Orders**.
4. **Stablecoins & Deposit Tokens (`GENIUS Act Surveillance`)**
   * Combines live USD stablecoin supply and reserve-custodian tracking with pre-staged relational schemas (`ppsi_filings` and `deposit_tokens`) aligned to **FDIC FIL-79-2026 & FIL-80-2026** (effective January 18, 2027; weekly **Form PS-01** starting January 25, 2027; quarterly **Form PS-02** due April 30, 2027).
5. **Brokered Deposit Market (`Schedules RC-E & RC-O`)**
   * Tracks brokered deposits, reciprocal deposits, uninsured deposit concentrations, and Loan-to-Deposit (LTD) ratios alongside statutory Prompt Corrective Action (PCA) status.
6. **International & Trade Finance (`Schedules RC-C, RC-E Part II & RC-L`)**
   * Monitors foreign-office deposits/loans, trade-finance lending, and off-balance-sheet Standby and Commercial Letters of Credit.

---

## Repository Structure

```text
bank-monitor-public/
├── app_public.py          # 6-tab Streamlit application
├── 2_build_database.py    # Regulatory ETL, 2026 CBLR (8%) engine & SQLite schema builder
├── data/
│   └── public_monitor.db  # Pre-built SQLite database (sanitized public schema)
├── requirements.txt       # Python dependencies
└── README.md
```

---

## Quickstart (Run Locally)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Generate a fresh multi-quarter sample database incl. CBLR (8%) banks
python 2_build_database.py --demo

# 3. Launch the Streamlit dashboard
streamlit run app_public.py
```

---

## Commercial Risk Engine (Private Repository)

While this public repository showcases the full regulatory ETL pipeline, 2026 CBLR (8%) capital detection, LFI holding-company analytics, and interactive 6-tab UI, **Short Line's** proprietary multi-factor distress scoring, factor-attribution waterfall engine, early-warning velocity surveillance, and automated board-ready PDF Counterparty Risk Audit generator are maintained in a separate private commercial repository.