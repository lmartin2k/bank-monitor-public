"""Brand palette, SVG iconography, custom CSS, and layout chrome.

Centralizes all Short Line Advisors visual styling so individual Streamlit
pages remain focused on analytics rather than HTML/CSS boilerplate.
"""

from __future__ import annotations

import base64
import os
from typing import Iterable

import streamlit as st

# ==========================================
# BRAND COLOR PALETTE
# ==========================================
CHARCOAL: str = "#1D262F"        # Exact extracted logo foreground color
SLATE_BLUE: str = "#2B3F54"      # Harmonized slate-navy derived from #1D262F
MED_DARK_BLUE: str = "#243A52"   # High-contrast primary label color
BLUE_GREY: str = "#4A6572"       # Secondary label color
STEEL_BLUE: str = "#3D5A73"      # Complementary steel blue
BORDER_GREY: str = "#B0BEC5"
WHITE: str = "#FFFFFF"
MIDNIGHT_NAVY: str = "#141D26"
ICE_BLUE_BG: str = "#EFF3F6"     # Exact extracted logo background tint
ICE_BLUE_HOVER: str = "#E2E9EE"

PASTEL_PRIMARY_PALETTE: list[str] = [
    "#2B3F54",
    "#E05A4F",
    "#E5A93B",
    "#4DA674",
    "#7C6F99",
]

# ==========================================
# INLINE MONOCHROME SVG ICONS
# ==========================================
ICON_BANK: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <polygon points="12 2 2 7 22 7 12 2"></polygon>
  <line x1="6" y1="7" x2="6" y2="18"></line>
  <line x1="10" y1="7" x2="10" y2="18"></line>
  <line x1="14" y1="7" x2="14" y2="18"></line>
  <line x1="18" y1="7" x2="18" y2="18"></line>
  <rect x="3" y="18" width="18" height="3"></rect>
</svg>
"""

ICON_GEAR: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{CHARCOAL}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <circle cx="12" cy="12" r="3"></circle>
  <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
</svg>
"""

ICON_CHAIN: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>
  <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>
</svg>
"""

ICON_DOLLAR: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <circle cx="12" cy="12" r="9"></circle>
  <path d="M15 9.5a3 3 0 0 0-6 0c0 3 6 2 6 5a3 3 0 0 1-6 0"></path>
  <line x1="12" y1="6" x2="12" y2="18"></line>
</svg>
"""

ICON_TARGET: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <circle cx="12" cy="12" r="9"></circle>
  <circle cx="12" cy="12" r="5"></circle>
  <circle cx="12" cy="12" r="1.5"></circle>
</svg>
"""

ICON_GLOBE: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <circle cx="12" cy="12" r="10"></circle>
  <line x1="2" y1="12" x2="22" y2="12"></line>
  <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>
</svg>
"""

ICON_PULSE: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
</svg>
"""

ICON_LAYERS: str = f"""
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{SLATE_BLUE}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 8px;">
  <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
  <polyline points="2 17 12 22 22 17"></polyline>
  <polyline points="2 12 12 17 22 12"></polyline>
</svg>
"""

# ==========================================
# ASSET DISCOVERY & BRANDED CHROME
# ==========================================
def find_asset(candidates: Iterable[str]) -> str | None:
    """Return the first existing file path from ``candidates``, or ``None``."""
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def get_logo_and_favicon() -> tuple[str | None, str, bool]:
    """Discover brand logo and browser favicon from root or ``assets/``."""
    logo_path = find_asset([
        "logo.svg",
        "assets/logo.svg",
        "logo.png",
        "assets/logo.png",
        "logo_horizontal.svg",
        "assets/logo_horizontal.svg",
        "logo.jpg",
        "assets/logo.jpg",
    ])
    favicon_path = find_asset([
        "favicon.png",
        "assets/favicon.png",
        "logo.png",
        "assets/logo.png",
    ])
    is_horizontal = bool(logo_path and "horizontal" in os.path.basename(logo_path).lower())
    page_icon = favicon_path if favicon_path else "⚙️"
    return logo_path, page_icon, is_horizontal


def render_logo_html(logo_path: str) -> str:
    """Encode a PNG, JPG, or SVG logo as an inline base64 HTML snippet."""
    ext = os.path.splitext(logo_path)[1].lower()
    with open(logo_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("utf-8")
    mime = (
        "image/svg+xml"
        if ext == ".svg"
        else ("image/jpeg" if ext in (".jpg", ".jpeg") else "image/png")
    )
    return (
        f'<div class="sla-logo-wrap">'
        f'<img src="data:{mime};base64,{b64}" alt="Company Logo" />'
        f"</div>"
    )


def inject_custom_css() -> None:
    """Inject the Short Line Advisors high-contrast theme into Streamlit."""
    st.markdown(
        f"""
        
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&family=Playfair+Display:wght@500;600&display=swap');

        html, body, [class*="css"], .stApp {{
            background-color: {WHITE} !important;
            color: {CHARCOAL} !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 400;
        }}

        h1 {{
            font-family: 'Inter', sans-serif !important;
            font-weight: 700 !important;
            color: {CHARCOAL} !important;
            letter-spacing: -0.02em;
            margin-bottom: 0.1rem !important;
        }}

        h2, h3, .sla-subheader {{
            font-family: 'Playfair Display', serif !important;
            font-weight: 600 !important;
            color: {SLATE_BLUE} !important;
            letter-spacing: 0.01em;
        }}

        .sla-header-box {{
            border-bottom: 2px solid {CHARCOAL};
            padding-bottom: 12px;
            margin-bottom: 18px;
        }}
        .sla-logo-wrap {{
            display: flex;
            align-items: center;
            justify-content: flex-start;
            padding-top: 4px;
        }}
        .sla-logo-wrap img {{
            max-height: 86px;
            max-width: 100%;
            object-fit: contain;
        }}
        .sla-footer {{
            margin-top: 32px;
            padding-top: 12px;
            border-top: 1px solid #CBD5E1;
            font-size: 0.80rem;
            color: #4A6572;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .sla-tagline {{
            font-family: 'Playfair Display', serif;
            font-weight: 600;
            font-size: 1.15rem;
            color: {SLATE_BLUE};
            margin-top: 2px;
        }}
        .sla-sources {{
            font-size: 0.85rem;
            font-weight: 500;
            color: {MED_DARK_BLUE};
            margin-top: 4px;
        }}

        .sla-section-title {{
            font-family: 'Playfair Display', serif;
            font-weight: 600;
            font-size: 1.35rem;
            color: {CHARCOAL};
            border-left: 4px solid {SLATE_BLUE};
            padding-left: 12px;
            margin: 8px 0 16px 0;
        }}

        .sla-focal-label {{
            font-family: 'Inter', sans-serif;
            font-weight: 700;
            font-size: 0.85rem;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: {SLATE_BLUE};
            margin: 12px 0 6px 0;
        }}

        label, .stSelectbox label, .stNumberInput label, .stSlider label,
        div[data-testid="stWidgetLabel"] p {{
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            color: {MED_DARK_BLUE} !important;
            font-size: 0.88rem !important;
        }}

        .stSelectbox div[data-baseweb="select"],
        .stSelectbox div[data-baseweb="select"] > div,
        .stSelectbox div[data-baseweb="select"] > div > div,
        .stNumberInput div[data-baseweb="input"],
        .stNumberInput div[data-baseweb="input"] > div,
        .stNumberInput div[data-baseweb="base-input"] {{
            background-color: #FFFFFF !important;
            color: #1A1A1A !important;
        }}
        .stSelectbox div[data-baseweb="select"] > div,
        .stNumberInput div[data-baseweb="input"] > div {{
            border: 1.5px solid #94A3B8 !important;
            border-radius: 5px !important;
        }}
        .stSelectbox div[data-baseweb="select"] > div:hover,
        .stNumberInput div[data-baseweb="input"] > div:hover {{
            border-color: #1E3A5F !important;
        }}
        .stSelectbox div[data-baseweb="select"] *,
        .stNumberInput input,
        .stNumberInput button {{
            color: #1A1A1A !important;
            fill: #1A1A1A !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 500 !important;
        }}
        .stNumberInput button {{
            background-color: #F8FAFC !important;
        }}

        div[data-testid="stNumberInput"] div[data-baseweb="input"],
        div[data-testid="stNumberInput"] div[data-baseweb="input"] > div,
        div[data-testid="stNumberInput"] div[data-baseweb="base-input"],
        div[data-testid="stNumberInput"] div[data-baseweb="base-input"] > div,
        div[data-testid="stNumberInput"] input {{
            background-color: #FFFFFF !important;
            color: #1A1A1A !important;
            -webkit-text-fill-color: #1A1A1A !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 500 !important;
        }}
        div[data-testid="stNumberInput"] div[data-baseweb="input"] {{
            border: 1.5px solid #94A3B8 !important;
            border-radius: 5px !important;
        }}
        div[data-testid="stNumberInput"] div[data-baseweb="input"]:hover,
        div[data-testid="stNumberInput"] div[data-baseweb="input"]:focus-within {{
            border-color: #1E3A5F !important;
        }}
        div[data-testid="stNumberInput"] button,
        div[data-testid="stNumberInputStepDown"],
        div[data-testid="stNumberInputStepUp"] {{
            background-color: #F8FAFC !important;
            color: #1A1A1A !important;
            border-color: #CBD5E1 !important;
        }}
        div[data-testid="stNumberInput"] button svg {{
            fill: #1A1A1A !important;
            color: #1A1A1A !important;
        }}

        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        div[data-baseweb="menu"],
        ul[data-baseweb="menu"],
        ul[role="listbox"] {{
            background-color: #FFFFFF !important;
            color: #1A1A1A !important;
            border-color: #94A3B8 !important;
        }}
        ul[role="listbox"] li,
        ul[role="listbox"] li *,
        div[role="option"],
        div[role="option"] * {{
            background-color: #FFFFFF !important;
            color: #1A1A1A !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 500 !important;
        }}
        ul[role="listbox"] li:hover,
        ul[role="listbox"] li:hover *,
        div[role="option"]:hover,
        div[role="option"]:hover *,
        ul[role="listbox"] li[aria-selected="true"],
        ul[role="listbox"] li[aria-selected="true"] *,
        div[role="option"][aria-selected="true"],
        div[role="option"][aria-selected="true"] * {{
            background-color: #EBF1F6 !important;
            color: #1E3A5F !important;
            font-weight: 600 !important;
        }}

        div[data-testid="stTickBarMin"],
        div[data-testid="stTickBarMax"],
        div[data-testid="stThumbValue"] {{
            color: {BLUE_GREY} !important;
            font-weight: 600 !important;
        }}

        div[data-testid="stMetric"] {{
            background-color: {ICE_BLUE_BG} !important;
            border: 1px solid {BORDER_GREY} !important;
            border-top: 3px solid {SLATE_BLUE} !important;
            border-radius: 4px !important;
            padding: 12px 16px !important;
        }}
        div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {{
            font-family: 'Inter', sans-serif !important;
            font-weight: 700 !important;
            color: {MED_DARK_BLUE} !important;
            text-transform: uppercase;
            font-size: 0.78rem !important;
            letter-spacing: 0.04em;
        }}
        div[data-testid="stMetricValue"] {{
            font-family: 'Inter', sans-serif !important;
            font-weight: 700 !important;
            color: {CHARCOAL} !important;
        }}

        button[data-baseweb="tab"] {{
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            color: {MED_DARK_BLUE} !important;
            background-color: transparent !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {SLATE_BLUE} !important;
            border-bottom: 3px solid {SLATE_BLUE} !important;
        }}

        div[data-testid="stExpander"] {{
            background-color: {WHITE} !important;
            border: 1px solid {BORDER_GREY} !important;
            border-radius: 6px !important;
            overflow: hidden;
        }}
        div[data-testid="stExpander"] details summary {{
            background-color: {ICE_BLUE_BG} !important;
            color: {MED_DARK_BLUE} !important;
            padding: 10px 14px !important;
        }}
        div[data-testid="stExpander"] details summary:hover {{
            background-color: {ICE_BLUE_HOVER} !important;
        }}
        div[data-testid="stExpander"] details summary p,
        div[data-testid="stExpander"] details summary span,
        div[data-testid="stExpander"] details summary svg {{
            color: {MED_DARK_BLUE} !important;
            fill: {MED_DARK_BLUE} !important;
            font-weight: 600 !important;
        }}

        .stDownloadButton button {{
            background-color: {SLATE_BLUE} !important;
            color: {WHITE} !important;
            border: none !important;
            font-weight: 600 !important;
        }}
        .stDownloadButton button:hover {{
            background-color: {MED_DARK_BLUE} !important;
        }}

        .stCaption, small, p {{
            color: {BLUE_GREY};
        }}
        
        /* Fix iPadOS Safari/Chrome viewport clipping */
        html, body, .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {{
            height: auto !important;
            min-height: 100dvh !important;
            overflow-y: auto !important;
            -webkit-overflow-scrolling: touch !important;
        }}

        /* Force dark sidebar background on iPad / mobile drawers */
        section[data-testid="stSidebar"],
        section[data-testid="stSidebar"] > div,
        [data-testid="stSidebarContent"] {{
            background-color: #0E1117 !important;
            color: #FAFAFA !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span,
        section[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {{
            color: #FAFAFA !important;
        }}

        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(logo_path: str | None, is_horizontal: bool = False) -> None:
    """Render the Short Line Advisors top banner with auto-discovered logo."""
    if logo_path and is_horizontal:
        st.markdown(
            f"""
            <div class="sla-header-box" style="display:flex;flex-direction:column;gap:6px;">
                <div class="sla-logo-wrap">{render_logo_html(logo_path)}</div>
                <div class="sla-sources">
                    Data Sources: FFIEC Central Data Repository (Call Reports) &amp; Regulated Digital Dollar Disclosures
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    col_logo, col_title = st.columns([1.0, 7.0], vertical_alignment="center")
    with col_logo:
        if logo_path:
            st.markdown(render_logo_html(logo_path), unsafe_allow_html=True)
        else:
            st.markdown(
                f"""
                <div style="width:76px;height:76px;border-radius:50%;border:3px solid {CHARCOAL};display:flex;align-items:center;justify-content:center;background:{ICE_BLUE_BG};margin-top:4px;">
                    <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="{CHARCOAL}" stroke-width="1.8">
                        <polygon points="12 2 2 7 22 7 12 2"></polygon>
                        <line x1="6" y1="7" x2="6" y2="18"></line>
                        <line x1="10" y1="7" x2="10" y2="18"></line>
                        <line x1="14" y1="7" x2="14" y2="18"></line>
                        <line x1="18" y1="7" x2="18" y2="18"></line>
                        <rect x="3" y="18" width="18" height="3"></rect>
                    </svg>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_title:
        st.markdown(
            """
            <div class="sla-header-box">
                <h1>SHORT LINE ADVISORS</h1>
                <div class="sla-tagline">Bank Surveillance &amp; Modern Payment Rail Intelligence</div>
                <div class="sla-sources">
                    Data Sources: FFIEC Central Data Repository (Call Reports) &amp; Regulated Digital Dollar Disclosures
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_footer() -> None:
    """Render the branded Short Line Advisors, LLC footer with attorney-ready publisher notice."""
    st.markdown(
        """
<div class="sla-footer">
  <div class="sla-footer-top">
    <span><strong>SHORT LINE ADVISORS, LLC</strong> &nbsp;|&nbsp; Bank Surveillance &amp; Modern Payment Rail Intelligence</span>
    <span>Sources: FFIEC CDR, FRB FR Y-9C/Y-9LP, FDIC BankFind &amp; Public Enforcement Registries</span>
  </div>
  <div class="sla-footer-legal">
    Short Line Advisors, LLC is an independent financial data publisher—not a registered investment adviser, broker-dealer, credit rating agency, bank examiner, or CPA firm.
    This platform reflects analytical screening of public regulatory filings, is not a GAAP audit or recommendation to purchase any security or deposit vehicle,
    and is subject to reporting lags and non-public supervisory limitations. Client retains sole responsibility for all counterparty and treasury decisions.
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )
