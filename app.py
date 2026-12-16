"""Short Line Advisors — Bank Surveillance & Modern Payment Rail Intelligence (Public Edition)."""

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
    page_title="Short Line Advisors | Bank & Digital Rail Monitor",
    page_icon=page_icon,
    layout="wide",
)

inject_custom_css()
render_header(logo_path, is_horizontal=is_horizontal)

if not get_available_quarters():
    st.error(
        "No data found in `public_monitor.db`. "
        "Run `2_build_database.py` or place `public_monitor.db` in the configured database path."
    )
    st.stop()


def inject_sidebar_svg_icons(icon_map: dict[str, str]) -> None:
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
            if url_path == "industry_pulse":
                selectors.append('[data-testid="stSidebarNavLink"][href$="/"]::before')
            css_rules.append(
                f"{', '.join(selectors)} {{ "
                f'background-image: url("data:image/svg+xml;base64,{b64}"); }}'
            )

    st.markdown(f"<style>{''.join(css_rules)}</style>", unsafe_allow_html=True)


inject_sidebar_svg_icons(
    {
        "industry_pulse": "institutions_bank.svg",
        "stablecoins": "payment_rails.svg",
        "brokered_deposits": "capital_liquidity.svg",
        "international": "international_globe.svg",
        "bhc_pulse": "institutions_bank.svg",
        "entity_dossier": "settings_rails.svg",
    }
)

pg = st.navigation(
    {
        "Bank Subsidiary Monitors": [
            st.Page(
                "pages/1_industry_pulse.py",
                title="Industry & Peer-Tier Pulse",
                url_path="industry_pulse",
                default=True,
            ),
            st.Page(
                "pages/4_stablecoins.py",
                title="Stablecoins & Deposit Tokens",
                url_path="stablecoins",
            ),
            st.Page(
                "pages/5_brokered_deposits.py",
                title="Brokered Deposit Market",
                url_path="brokered_deposits",
            ),
            st.Page(
                "pages/6_international.py",
                title="International & Trade Finance",
                url_path="international",
            ),
        ],
        "Holding Company Monitors": [
            st.Page(
                "pages/7_bhc_pulse.py",
                title="BHC Industry & Peer Pulse",
                url_path="bhc_pulse",
            ),
        ],
        "Institution Dossier": [
            st.Page(
                "pages/3_entity_dossier.py",
                title="Bank & BHC 12Q Dossier",
                url_path="entity_dossier",
            ),
        ],
    }
)

pg.run()
render_footer()
