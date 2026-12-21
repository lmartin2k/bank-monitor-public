"""Centralized Markdown glossaries and regulatory methodology references for all dashboard pages.

Every derived metric is explicitly synchronized with `2_build_database.py` (v5) and documents:
  1. Analytical use & supervisory signal
  2. Exact mathematical formula and active Federal Reserve MDRM codes (FFIEC 031 `RCFD*` /
     FFIEC 041 & 051 `RCON*` / Schedule RI `RIAD*` / FR Y-9C `BHCK*` / FR Y-9LP `BHCP*`)
  3. Authoritative regulatory source (FFIEC UBPR User's Guide, Federal Reserve BHCPR User's
     Guide, Federal Reserve MDRM Data Dictionary, Interagency CRE Guidance FIL-104-2006,
     July 1, 2026 CBLR 8% Final Rule, ROAD to Housing Act Sec. 902 [91 FR 56022], Dec 4/10, 2026 FFIEC/FDIC CAMELS revisions, and Dec 10, 2026 Basel III Endgame Final Rule)
"""

from __future__ import annotations

INDUSTRY_TRENDS_GLOSSARY_MD: str = """
#### Why Segment by Asset Tier & Use Peer Medians?
Institutional bank research desks and the **FDIC Quarterly Banking Profile (QBP)** separate the U.S. banking system into structural asset tiers because the ~35 banks above `$100B` hold over 70% of industry assets and would otherwise distort system-wide averages:
* **Large / G-SIB (`≥ $100B`):** Diversified fee income, capital-markets/trading desks, international offices (FFIEC 031 `RCFD*`), and Category I–IV stress-test/AOCI rules.
* **Regional (`$10B–$100B`):** Spread-dependent commercial and CRE lenders competing directly with money-market funds for commercial deposits.
* **Community (`< $10B`):** Relationship-driven local lenders (FFIEC 041/051 `RCON*`) funded primarily by core retail deposits; eligible to elect the **Community Bank Leverage Ratio (CBLR)** framework (`> 8.0%` Tier 1 Leverage effective **July 1, 2026** per the joint OCC/FRB/FDIC Final Rule, with a 4-quarter grace period down to `7.0%`, capped at 8 of the prior 20 quarters).

We plot **peer medians** for ratios (eliminating distortion from single failing banks or specialty monolines) and **stacked dollar totals ($B)** for systemic risk pools.

---

#### Macro Trend Metrics, Formulas & Regulatory Sources
*References: **FFIEC UBPR User's Guide** (Summary Ratios Page 1, Income Statement Page 2, Asset Yields Page 3A, Loan Mix Page 7, Liquidity Page 10) and **Federal Reserve MDRM Data Dictionary**.*

| Category | Metric | Exact Calculation & Active MDRM Mapping | Analytical Signal to Watch |
| :--- | :--- | :--- | :--- |
| **Earnings & Margin** | **NIM (%)** | `(RIAD4074 × AnnFactor) / YTD Avg Earning Assets` (Schedule RC-K sum: `3381 + B558 + B559 + B560 + 3365 + 3360 + 3401 + 3484`, coalescing `RCFD`/`RCON`). *Source: FFIEC UBPR Page 1 & 3A.* | Core asset-liability spread; compressing regional NIM vs. G-SIBs signals deposit-beta stress. |
| **Earnings & Margin** | **Cost of Deposits (%)** | `((RIAD4508 + RIAD0093 + RIADHK03 + RIADHK04 + RIAD4172) × AnnFactor) / YTD Avg Total Deposits`. *Source: FFIEC UBPR Income Statement Page 2 (post-2017 deposit interest taxonomy).* | Tracks deposit pricing pressure across transaction, savings/MMDA, time, and foreign-office deposits. |
| **Earnings & Margin** | **ROA (%) & PPNR / Assets (%)** | Annualized YTD Net Income (`RIAD4340`) or Pre-Provision Net Revenue (`RIAD4074 + RIAD4079 − RIAD4093`) divided by **YTD Cumulative Average Assets** (Schedule RC-K `3368`). *Source: FFIEC UBPR Page 1.* | **PPNR / Assets** isolates recurring earnings power before CECL credit provisions. |
| **Earnings & Margin** | **ROTCE (%)** | `(RIAD4340 × AnnFactor) / YTD Avg Tangible Common Equity`, where `TCE = Total Equity (3210) − Intangible Assets (2143)`. | Strips out acquisition goodwill and intangibles to measure true return on tangible capital. |
| **Credit Cycle** | **Noncurrent / Assets (%) & NCO Rate (%)** | `(1407 + 1403 + 2150) / 2170` for NPAs; `((RIAD4635 − RIAD4605) × AnnFactor) / YTD Avg Loans (RC-K 3360)` for NCOs. *Source: FFIEC UBPR Page 7.* | Tracks where credit deterioration surfaces first (consumer/card at `≥$100B` vs. CRE at regionals). |
| **Credit Cycle** | **CRE / (Tier 1 + ACL) (%)** | `(F158 + F159 + 1460 + F161 + 2746) / (Tier 1 Capital 8274 + ACL 3123)`, excluding owner-occupied NFNR (`F160`). *Source: Interagency CRE Guidance (FIL-104-2006).* | Measures non-owner-occupied CRE and C&D concentration against capital + reserves (`300%` threshold). |
| **Funding & Risk Pools** | **Uninsured Dep (%), NIB (%), NDFI ($B), Unrl G/L ($B)** | Uninsured: `RCON5597` (`≥ $1B`) or Schedule RC-O Memo 1 proxy (`< $1B`). NIB: `RCON6631 / Total Deposits`. NDFI: `J454 + J457` (`PV05`–`PV16` by type). Unrl G/L: `(1773 − 1772) + (1771 − 1754)`. | Monitors flight-prone funding, non-interest checking runoff, shadow-bank lending, and bond duration overhang. |
"""

SCREENER_GROUP1_MD: str = """
*Aligned to **FFIEC UBPR User's Guide**, **Interagency FIL-104-2006**, **PCA Rules (12 CFR Part 324)**, and the **July 1, 2026 CBLR (8%) Final Rule**.*

1. **Texas Ratio (%):** `(Nonaccrual 1403 + 90+ DPD 1407 + OREO 2150) / (Tangible Equity [3210 − 2143] + ACL 3123)`. *Convention:* S&P Global Market Intelligence / institutional standard (excludes goodwill & intangibles from the capital cushion). *Thresholds:* **> 50%** Watch; **> 100%** Severe failure risk.
2. **Tier 1 Leverage Ratio (%) & Capital Framework (`CBLR 8%` vs. `Basel III`):** `Tier 1 Capital / Average Total Assets for Leverage` (Schedule RC-R Part I `RCFA7204` / `RCOA7204`).
   * **Standardized (Basel III) PCA Floors:** **< 5.0%** below Well-Capitalized; **< 4.0%** Undercapitalized; **≤ 2.0%** Critically Undercapitalized.
   * **CBLR-Electing Community Banks (`< $10B`, `RCFAH311/RCOAH311 = 1`):** Exempt from risk-weighted asset ratios (CET1/TRBC omitted). Effective **July 1, 2026**, requires **> 8.0%** Tier 1 Leverage for Well-Capitalized status (with a 4-quarter grace period down to **7.0%**, capped at 8 of prior 20 quarters). *Highlighting:* **≤ 8.5%** Watch; **≤ 8.0%** Severe; **≤ 7.0%** Critical.
3. **Noncurrent Assets / Total Assets (%):** `(1403 + 1407 + 2150) / 2170` (row-wise `RCFD`/`RCON`). *Thresholds:* **> 2.0%** Watch; **> 5.0%** Severe asset-quality stress.
4. **CRE / Cap (%):** `(F158 + F159 + 1460 + F161 + 2746) / (Tier 1 Capital [8274] + ACL [3123])` — row-wise `RCFD`/`RCON` coalescing. *Source:* **2006 Interagency CRE Concentration Guidance (FIL-104-2006)** (excludes owner-occupied NFNR `F160`; includes unsecured CRE/C&D `2746`). *Threshold:* **> 300%** (or C&D **> 100%**) triggers heightened supervisory scrutiny.
5. **Unrl G/L / CET1 (%):** `((AFS FV 1773 − AFS Cost 1772) + (HTM FV 1771 − HTM Cost 1754)) / CET1 Capital (P859)` (falls back to Tier 1 Capital `8274` for CBLR banks). Pre-tax; negative = paper loss. *Thresholds:* **< -25%** Watch; **< -50%** Severe; **< -100%** losses exceed regulatory capital buffer.
"""

SCREENER_GROUP2_MD: str = """
Public Call Report proxies developed for mark-to-market solvency, bank-run liquidity, and margin-compression stress testing:

* **Adj. TCE (%) — *After-Tax HTM Mark-to-Market Solvency*:** `(Tangible Equity [3210 − 2143] + 0.79 × HTM Unrealized G/L [1771 − 1754]) / (Total Assets 2170 − Intangible Assets 2143)`. Because GAAP equity (`3210`) already reflects after-tax AFS AOCI (`B530`), v5 deducts **only after-tax HTM losses** (eliminating double-counting). *Caveat:* Deeply distressed banks carrying a DTA valuation allowance lose the 21% tax shield; inspect `adj_tce_pretax_ratio` for the worst-case bound. *Thresholds:* **< 7.0%** Watch; **< 5.0%** Severe; **≤ 0.0%** Critical.
* **Adjusted CET1 (%) & AOCI Opt-Out (`P838` / `P844`):** Basel III banks only (`NaN` for CBLR banks; exact RWA `A223`). If `P838 = 1` (opted out), adds RC-R Item 9.a AFS adjustment (`P844`, fallback `B530`) plus `0.79 × HTM G/L` to CET1; if `P838 = 0`, adds only `0.79 × HTM G/L`. **Regulatory Update (Dec 10, 2026 Final Rule):** U.S. banking agencies finalized Basel III Endgame (effective **Jan 1, 2028**), ending the AOCI opt-out for Category III & IV banks (`≥ $100B`) with an optional **5-year phase-in (2028–2032)**.
* **Liq / Unins (%) — *On-Balance-Sheet Run Coverage*:** `Liquid Assets / Uninsured Deposits`.
  * **Liquid Assets:** Cash & Due (`0081 + 0071`) + Fed Funds Sold & Reverse Repos (`B987 + B989`) + U.S. Treasuries (`0211 + 1287`) + U.S. Gov't Agency & GSE Obligations (`HT50 + HT53`, Schedule RC-B post-2018 codes).
  * **Uninsured Deposits:** Direct Schedule RC-O Memo 2 (`RCON5597`) for banks `≥ $1B`; official Schedule RC-O Memo 1 proxy (`max(0, RCONF051 − 250×RCONF052) + max(0, RCONF047 − 250×RCONF048)`) for banks `< $1B`.
  * **Pledged Securities (`0416`) & Unencumbered Liq / Unins (Diagnostic):** Schedule RC-B Memo 1 (`RCFD0416`/`RCON0416`) reports pledged securities at carrying value (`AFS FV + HTM Amortized Cost`). v5 computes `pledged_share = clip(0416 / (AFS FV + HTM Cost), 0, 1)` and scales total securities MV by `(1 − pledged_share)` before adding cash & Fed funds/reverse repos. *Important:* Proactive pre-pledging to FHLB/Discount Window raises `0416` to *boost* emergency run liquidity, so `liq_to_uninsured` remains the primary `L` score input.
  * *Thresholds:* **< 100%** Watch; **< 50%** Severe (off-balance-sheet FHLB/Discount Window borrowing capacity is not disclosed in Call Reports).
* **Loans / Dep (%) — *Funding Stretch*:** `Gross Loans & Leases (2122) / Total Deposits (2200)`. *(Note: FDIC's `LNLSDEPR` uses Net Loans minus ACL; gross loans typically run ~0.7–1.2 pp higher.)* *Thresholds:* **> 90%** Watch; **> 100%** Severe.
* **Uninsured (%) — *Depositor Flight Risk*:** `Uninsured Deposits / Total Deposits (2200)`. *Thresholds:* **> 40%** Watch; **> 50%** High run risk.
* **NIM 4Q Chg (bps) — *Margin Compression Test*:** Current quarter UBPR-aligned annualized NIM (`RIAD4074 × AnnFactor / YTD Avg Earning Assets`) minus the same quarter 4 quarters prior, in basis points. *Thresholds:* **< -25 bps** Watch; **< -50 bps** Severe.
"""

SCREENER_GROUP3_MD: str = """
* **SCOR Proxy (`0–100`):** Peer-tier calibrated supervisory downgrade-risk index inspired by the FDIC's Statistical CAMELS Off-Site Rating (SCOR) methodology. Applies unit-sum weights across winsorized peer-tier Z-scores (`0.20 Capital [After-Tax HTM Adj. TCE/TA] + 0.17 NPA + 0.20 Texas + 0.15 ROA + 0.16 Liquidity [Liq/Unins] + 0.12 Uninsured`) via `100 / (1 + exp(-(-3.00 + 2.00 × weighted_z)))` so `0.0 SD ≈ 4.7`, `+1.5 SD = 50.0` (**Watch**), and `+2.0 SD ≈ 73.1` (**≥ 75.0 Severe**).
* **CAMELS Z & CAMELS N (`X/6`):** Equal-weighted peer-tier Z-score across Capital (-), NPA/Assets (+), Texas Ratio (+), ROA (-), Liq/Uninsured (-), and Uninsured Dep. (+). *Thresholds:* **> +1.50** Watch; **> +2.00** Severe. **`CAMELS N`** shows how many of the 6 components were populated.
* **Management & Enforcement (`Open Orders`, `Order Agency`, `Order Themes`):** Live count of active, non-terminated institutional formal enforcement actions (Consent Orders, C&D Orders, Written Agreements, PCA Directives) matched from OCC EASearch, FDIC ED&O, FRB, and State registries—closing the qualitative **"M" (Management)** blind spot before financial ratios deteriorate. *(Note: On **Dec 4, 2026**, the FFIEC finalized revisions to the UFIRS/CAMELS rating system—adopted by the FDIC on **Dec 10, 2026** for exams starting **Feb 15, 2027**—anchoring ratings on material financial risks, removing reputation risk, and reducing standalone prominence of the Management component.)*
"""

BHC_PULSE_GLOSSARY_MD: str = """
#### Why Segment Holding Companies by Federal Reserve Tailoring Tiers?
Bank Holding Companies (`≥ $3B` consolidated assets filing quarterly **FR Y-9C** and **FR Y-9LP**) are supervised under the Federal Reserve's **Tailoring Rules** and two rating frameworks—**LFI** (`≥ $100B`, revised Nov. 2025 so a firm remains "well managed" with at most one `Deficient-1` component rating and no `Deficient-2` rating) and **RFI/C(D)** (`< $100B`):
* **G-SIB / Category I–II (`≥ $250B`):** Annual CCAR stress tests, G-SIB surcharges, TLAC/SPOE holding-company debt mandates, full AOCI recognition in CET1, and LCR rules.
* **Large Regional / Category III–IV (`$100B–$250B`):** Supervised under **LFI**; historically opted out of AOCI in CET1, making mark-to-market **Adjusted TCE** essential.
* **Mid-Size Regional (`$10B–$100B`) & Small BHC (`$3B–$10B`):** Supervised under **RFI/C(D)**; commercial/CRE focused, often utilizing parent-level debt for M&A or bank capital injections.

---

#### Holding Company Metrics & FRB BHCPR User's Guide Mapping
*References: **Federal Reserve BHCPR User's Guide** and **FR Y-9C / FR Y-9LP Instructions**.*

| Metric | Source & Exact MDRM Formula | Analytical Signal |
| :--- | :--- | :--- |
| **Double Leverage Ratio (%)** | **FR Y-9LP Schedule PC-A (Equity-Only):** `(BHCP3239 + BHCP3238 + BHCP4485 + BHCP1273 + BHCP0087 + BHCP0536 + BHCP0201 + BHCP0202 + BHCP0203) / BHCP3210`. | Excludes downstream intercompany loans/receivables (`BHCP0365` minus equity) so broker-dealer/TLAC funding does not distort true equity double leverage. Ratios **> 120%** flag parent debt funding subsidiary equity. |
| **Parent Cash Runway (Yrs)** | **FR Y-9LP Schedule PC & PI:** `(BHCP0010 + BHCP5993) / (BHCP4130 × AnnFactor)` (guarded for positive expense; capped at `25 yrs`). | Tests Federal Reserve **Source of Strength** capacity (**< 1.0 yr** signals tight parent cash liquidity without upstream bank dividends). |
| **Non-Bank Asset Share (%)** | **FR Y-9C minus Call Reports:** `(BHCK2170 − Σ Child Bank Assets) / BHCK2170`. | Surfaces broker-dealers, private credit, mortgage, or fintech arms sitting outside FDIC-insured charters; enables separating **Traditional Commercial BHCs (≤ 25%)** from **Broker-Dealer / IHC Parents (> 25%)**. |
"""

BHC_SCREENER_GROUP1_MD: str = """
*Aligned to the **Federal Reserve BHCPR User's Guide** (FR Y-9C Consolidated Schedules HC, HC-C, HC-K, HC-N, HC-R, and HI).*

* **CET1 (%) & Tier 1 Lev (%):** Consolidated Basel III Common Equity Tier 1 (`BHCAP793`) and Tier 1 Leverage (`BHCA7204`). *Thresholds:* CET1 **< 7.0%** Watch / **< 4.5%** Severe; Leverage **< 5.0%** Watch / **< 4.0%** Severe.
* **Adj. TCE (%):** Consolidated `(Tangible Equity [BHCK3210 − BHCK2143] + 0.79 × HTM Unrealized G/L) / (BHCK2170 − BHCK2143)` (no AFS double-count; `BHCK3210` already reflects after-tax AFS AOCI `BHCKB530`). *Thresholds:* **< 7.0%** Watch; **< 5.0%** Severe; **≤ 0.0%** Critical.
* **Texas Ratio (%) & NPA / Assets (%):** Uses active FR Y-9C Schedule HC-N Item 10 (`BHCK1407` 90+ DPD + `BHCK1403` Nonaccrual) + OREO (`BHCK2150`), divided by `(Tangible Equity + ACL BHCK3123)` for Texas Ratio (**> 50%** Watch / **> 100%** Severe).
* **Unrl G/L / CET1 (%):** `((BHCK1773 − BHCK1772) + (BHCK1771 − BHCK1754)) / BHCAP859` (**< -25%** Watch / **< -50%** Severe).
* **ROA (%) & Efficiency Ratio (%):** `ROA = (BHCK4340 × AnnFactor) / YTD Avg Consolidated Assets (Schedule HC-K BHCK3368)` (**< 0.50%** Watch / **< 0.00%** Severe). `Efficiency = (BHCK4093 − BHCKC216 − BHCKC232) / (BHCK4074 + BHCK4079)`.
"""

BHC_SCREENER_GROUP2_MD: str = """
Captures parent-company leverage and structural risk under **FR Y-9LP** and the Federal Reserve **BHCPR User's Guide** *(note: broker-dealer G-SIBs and foreign IHCs carry structurally higher Parent D/E due to TLAC/SPOE debt rules; use the Business Model filter to isolate Traditional Commercial BHCs)*:

* **Double Lev (%) — *FR Y-9LP Schedule PC-A Equity-Only*:** `(Bank Sub Equity [3239+3238+4485] + Nonbank Sub Equity [1273+0087+0536] + Sub BHC Equity [0201+0202+0203]) / Parent Equity (BHCP3210)`. Excludes downstream intercompany loans. *Thresholds:* **> 120%** Watch; **> 135%** Severe.
* **Parent D/E (%) — *FR Y-9LP Schedule PC*:** `(BHCP2309 + BHCP2332 + BHCP0368 + BHCP4062) / BHCP3210`. *Thresholds:* **> 25%** Watch; **> 40%** Severe.
* **Cash Runway (Yrs) — *FR Y-9LP Schedule PC & PI*:** `(BHCP0010 + BHCP5993) / (BHCP4130 × AnnFactor)` (capped at 25 yrs). *Thresholds:* **< 1.0 yr** Watch; **< 0.5 yr** Severe.
* **Div Reliance (%) — *FR Y-9LP Schedule PI*:** `Bank Sub Dividends (BHCP0508) / Parent Total Income (BHCP4000)`. *Thresholds:* **> 80%** Watch; **> 100%** Severe.
* **Non-Bank Share (%):** `(BHCK2170 − Σ Linked FDIC Bank Sub Assets) / BHCK2170`. *Thresholds:* **> 15%** Watch; **> 30%** High non-bank complexity.
"""

BHC_SCREENER_GROUP3_MD: str = """
* **Bank Subs:** Active FDIC-insured depository charters linked to `parent_rssd_id` via FDIC BankFind (`RSSDHCR`) crosswalk.
* **Max Child SCOR (`0–100`):** Highest **SCOR Proxy** across linked child bank charters—approximating the **(D) Depository Institution** component of **RFI/C(D)** (**≥ 50.0** Watch / **≥ 75.0** Severe).
* **Open FRB Orders & Open Sub Orders (LFI Pillar 3 — Governance & Controls):** Active, non-terminated Federal Reserve holding-company orders (`entity_level = 'BHC'`) alongside rolled-up open OCC/FDIC/FRB/State bank-subsidiary orders (`entity_level = 'Bank'`).
"""

STABLECOINS_DIRECTORY_MD: str = """
#### 1. Regulated Payment Stablecoins (Public Blockchain Tokens)
* **`USDC` (USD Coin):** Issued by **Circle** (National Trust Bank Charter applicant / state money transmitter & reserve custody at **BNY Mellon** and **BlackRock**).
* **`RLUSD` (Ripple USD):** Issued by **Standard Custody & Trust Company, LLC** (New York State Limited Purpose Trust Charter regulated by **NYDFS**).
* **`USDG` (Global Dollar):** Issued by **Paxos Trust Company** (National / NYDFS-regulated Trust Company).
* **`PYUSD` (PayPal USD):** Issued by **Paxos Trust Company** on behalf of PayPal (**OCC / NYDFS** supervised trust charter).
* **`USDP` (Pax Dollar):** Issued by **Paxos Trust Company** (**OCC / NYDFS** supervised trust charter).
* **`SOFID` (SoFiUSD):** Issued by **SoFi Bank, N.A.** (Federally chartered National Bank regulated by the **OCC** and **Federal Reserve**).
* **`USDTB` (Ethena USDtb):** Issued by **Anchorage Digital Bank, N.A.** (Federally chartered National Trust Bank regulated by the **OCC**).
* **`USAT` (Tether USAT):** Issued by **Anchorage Digital Bank, N.A.** (Federally chartered National Trust Bank regulated by the **OCC**).
* **`GUSD` (Gemini Dollar):** Issued by **Gemini Trust Company, LLC** (New York State Limited Purpose Trust Charter regulated by **NYDFS**).

---

#### 2. Bank-Issued Deposit Tokens & Digital-Rail Charters
* **`EREBOR` (Erebor Bank, N.A. — Cert #59378):** Federally chartered National Bank (**OCC / FDIC**) focused on digital-asset and tokenized deposit settlement rails (sourced automatically from FFIEC Call Reports).
* **`ANCHORAGE` (Anchorage Digital Bank, N.A. — Cert #59315):** Federally chartered National Trust Bank (**OCC**).
* **`CUSTODIA` (Custodia Bank — Cert #59337):** Wyoming Special Purpose Depository Institution (**SPDI**).
* **`CUBI-CBIT` (Customers Bank — Cert #34444):** State Member Bank (**Federal Reserve / PA**) operating the CBIT tokenized instant payment network.
* **`JPMD` (JPM Coin / Kinexys Digital Payments):** Issued by **JPMorgan Chase Bank, N.A.** (**OCC / Federal Reserve**) on permissioned institutional ledgers (ingested via `deposit_tokens_manual.csv` when disclosed).
"""

BROKERED_DEPOSITS_GLOSSARY_MD: str = """
*Aligned to **FFIEC UBPR User's Guide (Liquidity & Funding Page 10)**, **FDIC Section 29 (12 CFR § 337.6)**, and the **July 1, 2026 CBLR (8%) Final Rule**.*

| Data Element | Exact Formula & Active Call Report MDRM Source | Funding Demand Signal *(Needs Deposits)* | Excess Liquidity Signal *(Surplus / Active Placer)* |
| :--- | :--- | :--- | :--- |
| **Assets ($M) & Deposits ($M)** | Total Assets (`RCFD2170`/`RCON2170`) and Total Deposits (`RCFD2200` or `RCON2200 + RCFN2200`). | Establishes funding ticket size; negative YoY deposit growth flags replacement urgency. | Identifies large deposit pools capable of placing surplus liquidity into networks. |
| **Loans / Dep (%)** | `Gross Loans (2122) / Total Deposits (2200)`. | **High (≥ 85%–100%+):** Loaned-up balance sheet needing wholesale/brokered funding. | **Low (≤ 70%):** Structural deposit surplus beyond local loan demand. |
| **Liquid / Assets (%)** | `(Cash & Due [0081+0071] + FF Sold/Rev Repos [B987+B989] + UST [0211+1287] + Agency/GSE [HT50+HT53]) / Total Assets (2170)`. | **Low (≤ 12%):** Thin on-balance-sheet liquidity cushion. | **High (≥ 20%+):** Confirms ample cash and marketable securities. |
| **Brokered ($M) & Brokered / Dep (%)** | Total Brokered Deposits (`RCON2365`, Schedule RC-E Memo 1.b) and share of Total Deposits. | **1%–10%:** Proven brokered onboarding with headroom; **> 15%:** Heavy wholesale reliance. | **> $0 alongside low L/D:** Confirms active brokered/network rails. |
| **Brok. Mat ≤1Y ($M)** | `RCONHK06 + RCONK220` (Schedule RC-E Memo 1.d.(1) ≤$250K + 1.d.(2) >$250K maturing ≤ 1 year). *Source: FFIEC UBPR Page 10.* | **High:** Near-term **rollover wall** requiring continuous refinancing or replacement. | *Secondary:* Tracks short-term sweep turnover. |
| **Total Reciprocal ($M) & Reciprocal / Dep (%)** | Total Reciprocal Deposits (`RCONJH83`, Schedule RC-E Memo 1.g — IntraFi ICS/CDARS, etc.). | Defensive use to retain large uninsured balances when paired with high L/D. | **High alongside low L/D:** Strongest signal of an active reciprocal network placer. |
| **Recip. Cap ($M) & Cap Used (%) — *ROAD Act Sec. 902*** | **21st Century ROAD to Housing Act Sec. 902** (Pub. L. 119-101, eff. **Jul 11, 2026**; FDIC IFR `91 FR 56022`, eff. **Sep 1, 2026**): **50%** of liabilities ≤ `$1B` + **40%** of `$1B–$10B` + **30%** above `$10B`, **capped at `$30B`** (reached at `$96.33B` liabilities; prior flat cap `min($5B, 20%)` applied for ≤ Q2 2026). | Shows remaining non-brokered reciprocal capacity for retaining uninsured customer deposits. | **≥ 80%–100%:** Approaching statutory ceiling; **< 50%:** Ample network headroom. |
| **Brokered Recip ($M)** | Reciprocal deposits exceeding statutory safe harbor (`RCONG803`, Schedule RC-O Item 9). | **> $0:** Breached reciprocal cap or lost Well-Capitalized / **CAMELS 1–3** agent-institution safe harbor (expanded from CAMELS 1–2 under Sec. 902). | **= $0:** Operating cleanly inside statutory safe-harbor limits. |
| **FHLB / Assets (%)** | Sum of Schedule RC-M Item 5.a FHLB Advances (`F055 + F056 + F057 + F058`, row-wise `RCFD`/`RCON`) / Total Assets (`2170`). | **High (≥ 10%–15%):** Relying on collateralized borrowing; candidate for brokered deposit diversification. | **Low (≤ 5%):** Organically deposit-funded. |
| **Cost of Dep (%)** | `((RIAD4508 + RIAD0093 + RIADHK03 + RIADHK04 + RIAD4172) × AnnFactor) / YTD Avg Total Deposits`. *Source: FFIEC UBPR Page 2.* | **Elevated vs. peers:** Paying up defensively to retain funding. | **Low to moderate:** Sticky, low-cost core franchise. |
| **Capital Framework, Tier 1 Lev (%) & Open Orders** | Schedule RC-R `7204` (`CBLR 8%` vs. `Basel III`) + live `enforcement_actions` count. | **FDIC Sec. 29 Gate:** Requires Well-Capitalized status (**Basel III ≥ 5.0%** or **CBLR > 8.0%** eff. Jul 1, 2026) and no capital-directive / formal order disqualifying Well-Capitalized status under `12 CFR § 324.403(b)(1)`. | **Well-Capitalized + 0 Open Orders:** Unobstructed network & reciprocal safe-harbor eligibility. |
"""

INTERNATIONAL_GLOSSARY_MD: str = """
FFIEC Call Reports do not report raw SWIFT or Fedwire cross-border payment volumes. This view triangulates four active Call Report pillars (verified against the **Federal Reserve MDRM Data Dictionary** and **FFIEC UBPR Liquidity Page 10**):

| Pillar | Active Call Report Schedule & MDRM Codes | What It Measures |
| :--- | :--- | :--- |
| **1. Trade Finance & Guarantees** | Schedule RC-L Items 2, 3, 4 (`3411` Commercial LCs, `3819` Financial Standby LCs, `3821` Performance Standby LCs — row-wise `RCFD`/`RCON`) | Documentary letters of credit backing physical import/export shipments plus cross-border commercial and financial guarantees. |
| **2. Cross-Border Corporate & Sovereign Lending** | Schedule RC-C Part I Items 4.b & 7 (`RCFD1764`/`RCON1764` Non-U.S. C&I Loans, `RCFD2081`/`RCON2081` Foreign Government & Official Institution Loans) | Direct working-capital, trade-finance, and sovereign lending to non-U.S. companies, governments, and multilateral organizations. |
| **3. Correspondent Banking & Foreign Offices** | Schedule RC (`RCFN2200` Foreign Office Deposits), Schedule RC-A Item 3 (`RCFD0070`/`RCON0070` Due From Foreign Banks & Central Banks / **Nostro**), Schedule RC-E Items 4 & 5 (`RCON2213 + RCON2236 + RCON2216 + RCON2377` Foreign Bank & Govt Deposits / **Vostro**) | Captures USD correspondent clearing rails (Vostro accounts held by foreign banks at U.S. banks to clear USD wires) and offshore branch footprints. |
| **4. Retail Cross-Border Remittances** | Schedule RC-M Item 16 (`RCONN523` Estimated Transfer Count, `RCONN524` Estimated Dollar Value — reported annually in Q4 and carried forward up to 3 quarters) | Outbound consumer remittance transfers sent to individuals abroad; dollar value is required for institutions processing >500 transfers/year. |
"""
