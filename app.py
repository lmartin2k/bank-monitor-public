"""Short Line Advisors, LLC — U.S. Banking & Modern Payment Rail Monitor (Public Edition v2).

Public Repository Edition (`bank-monitor-public`):
  - Powered strictly by `public_monitor.db` (100% public FFIEC Call Reports, FRB FR Y-9C/Y-9LP,
    FDIC BankFind hierarchy data, regulated stablecoin disclosures, and public enforcement registries).
  - Clean Job-Based Left Sidebar Navigation:
      1. MARKETS & RAILS   -> Macro & Peer Pulse (Merged Banks + BHCs), Brokered & Reciprocal Mkt,
                              Stablecoins & Deposit Rails, International & Trade Fin.
      2. ENTITY RESEARCH   -> Institution Tear Sheet (12Q Bank & BHC Peer-Percentile Dossier)
  - Retires the redundant `pages/7_bhc_pulse.py` link (merged into `pages/1_industry_pulse.py`)
    and adds native Streamlit 1.66+ hover tooltips (`help=`) on every page.
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from src.data.db import get_available_quarters
from src.ui.theme import (
    get_logo_and_favicon,
    inject_custom_css,
    render_footer,
    render_header,
)

logo_path, page_icon, is_horizontal = get_logo_and_favicon()

st.set_page_config(
    page_title="Short Line Advisors | Public Bank & Digital Rail Monitor",
    page_icon=page_icon,
    layout="wide",
)

inject_custom_css()
render_header(logo_path, is_horizontal=is_horizontal)

if not get_available_quarters():
    st.error(
        "No data found in `public_monitor.db`. "
        "Please verify the database file is present in the repository root."
    )
    st.stop()


def inject_sidebar_svg_icons(icon_map: dict[str, str], default_url: str) -> None:
    """Inject base64-encoded SVG icons into Streamlit sidebar navigation links."""
    icon_dir = Path("assets/icons")
    css_rules = [
        """
        [data-testid="stSidebarNavLink"]::before {
            content: "";
            display: inline-block;
            width: 18px;
            height: 18px;
            margin-right: 8px;
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
            flex-shrink: 0;
        }
        """
    ]

    for url_path, filename in icon_map.items():
        svg_file = icon_dir / filename
        if svg_file.exists():
            b64 = base64.b64encode(svg_file.read_bytes()).decode("ascii")
            selectors = [f'[data-testid="stSidebarNavLink"][href$="/{url_path}"]::before']
            if url_path == default_url:
                selectors.append('[data-testid="stSidebarNavLink"][href$="/"]::before')
            css_rules.append(
                f"{', '.join(selectors)} {{ "
                f'background-image: url("data:image/svg+xml;base64,{b64}"); }}'
            )

    st.markdown(f"<style>{''.join(css_rules)}</style>", unsafe_allow_html=True)


with st.sidebar:
    st.markdown(
        "<div style='background:#1D262F;border:1px solid #2B3F54;border-radius:5px;"
        "padding:8px 10px;margin-bottom:8px;'>"
        "<div style='font-size:0.68rem;font-weight:700;letter-spacing:0.08em;"
        "text-transform:uppercase;color:#93C5FD;'>Public Research Edition</div>"
        "<div style='font-size:0.74rem;color:#CBD5E1;margin-top:3px;line-height:1.35;'>"
        "100% public FFIEC Call Report, FR Y-9C/Y-9LP, FDIC BankFind &amp; enforcement data."
        "</div></div>",
        unsafe_allow_html=True,
    )

inject_sidebar_svg_icons(
    {
        "macro_pulse": "institutions_bank.svg",
        "brokered_deposits": "capital_liquidity.svg",
        "stablecoins": "payment_rails.svg",
        "international": "international_globe.svg",
        "entity_dossier": "settings_rails.svg",
    },
    default_url="macro_pulse",
)

p_macro = st.Page(
    "pages/1_industry_pulse.py",
    title="Macro & Peer Pulse",
    url_path="macro_pulse",
    default=True,
    help="Peer-tier medians and aggregate risk pools across FDIC-insured banks and Federal Reserve BHC tiers.",
)
p_brokered = st.Page(
    "pages/5_brokered_deposits.py",
    title="Brokered & Reciprocal Mkt",
    url_path="brokered_deposits",
    help="Dual-perspective wholesale funding demand vs. excess liquidity screener with ROAD Act Sec. 902 caps.",
)
p_stablecoins = st.Page(
    "pages/4_stablecoins.py",
    title="Stablecoins & Deposit Rails",
    url_path="stablecoins",
    help="GENIUS Act regulated USD payment stablecoin reserves, supply flows, and tokenized bank deposits.",
)
p_intl = st.Page(
    "pages/6_international.py",
    title="International & Trade Fin.",
    url_path="international",
    help="Trade finance LCs, cross-border loans, Nostro/Vostro correspondent clearing, and remittances.",
)
p_dossier = st.Page(
    "pages/3_entity_dossier.py",
    title="Institution Tear Sheet",
    url_path="entity_dossier",
    help="Capital IQ-style 12Q bank & BHC dossier with live peer-percentile scorecard, CAMELS charts & enforcement history.",
)

pg = st.navigation(
    {
        "MARKETS & RAILS": [p_macro, p_brokered, p_stablecoins, p_intl],
        "ENTITY RESEARCH": [p_dossier],
    },
    position="sidebar",
)
pg.run()
render_footer()
