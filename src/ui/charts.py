"""Reusable Plotly chart styling and trajectory plotting helpers.

Ensures consistent typography, brand colors, reference thresholds, and
toggleable "What This Unlocks" captions across both Bank Subsidiary and
Parent Holding Company pages.
"""

from __future__ import annotations

from typing import Sequence

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ui.theme import (
    CHARCOAL,
    MED_DARK_BLUE,
    MIDNIGHT_NAVY,
    PASTEL_PRIMARY_PALETTE,
    WHITE,
)

ThresholdSpec = tuple[float, str, str, str]  # (value, label, dash, color)


def style_sla_chart(fig: go.Figure) -> go.Figure:
    """Apply the Short Line Advisors institutional theme to any Plotly figure."""
    fig.update_layout(
        plot_bgcolor=WHITE,
        paper_bgcolor=WHITE,
        font=dict(family="Inter, sans-serif", color=MED_DARK_BLUE, size=12),
        title_font=dict(
            family="Playfair Display, serif", color=CHARCOAL, size=17
        ),
        legend=dict(
            bgcolor="#F8FAFC",
            bordercolor=MED_DARK_BLUE,
            borderwidth=1,
            font=dict(family="Inter, sans-serif", color=MIDNIGHT_NAVY, size=12),
            title=dict(
                font=dict(
                    family="Inter, sans-serif", color=MIDNIGHT_NAVY, size=13
                )
            ),
        ),
        xaxis=dict(
            showgrid=False,
            linecolor=CHARCOAL,
            linewidth=1,
            title_font=dict(color=MED_DARK_BLUE),
            tickfont=dict(color=MED_DARK_BLUE),
        ),
        yaxis=dict(
            gridcolor="#E2E8F0",
            linecolor=CHARCOAL,
            linewidth=1,
            title_font=dict(color=MED_DARK_BLUE),
            tickfont=dict(color=MED_DARK_BLUE),
        ),
        margin=dict(t=55, b=40, l=45, r=25),
    )
    return fig


def plot_box(
    df: pd.DataFrame,
    col_name: str,
    title: str,
    y_label: str,
    color_hex: str,
    thresholds: Sequence[ThresholdSpec] = (),
    info_msg: str | None = None,
    note: str | None = None,
    show_notes: bool = True,
) -> None:
    """Plot a single-series 12-quarter trajectory with optional reference lines.

    Args:
        df: Historical metrics DataFrame containing ``report_date`` and ``col_name``.
        col_name: Column name in ``df`` to plot on the Y-axis.
        title: Chart title.
        y_label: Y-axis label.
        color_hex: Line color hex string.
        thresholds: Sequence of ``(value, label, dash, color)`` horizontal lines.
        info_msg: Custom message displayed when the series is not reported.
        note: Optional one-line "What This Unlocks" insight caption.
        show_notes: Whether to render ``note`` below the chart.
    """
    if col_name not in df.columns or df[col_name].dropna().empty:
        st.info(
            info_msg
            or f"**{title}:** Not reported or requires rebuilding `call_reports.db`."
        )
        return

    fig = px.line(
        df,
        x="report_date",
        y=col_name,
        markers=True,
        color_discrete_sequence=[color_hex],
        title=title,
        labels={"report_date": "Quarter", col_name: y_label},
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=7), showlegend=False)

    for t_val, t_lbl, t_dash, t_col in thresholds:
        fig.add_hline(
            y=t_val,
            line_dash=t_dash,
            line_color=t_col,
            annotation_text=t_lbl,
            annotation_font_color=MIDNIGHT_NAVY,
        )

    st.plotly_chart(style_sla_chart(fig), use_container_width=True)
    if show_notes and note:
        st.caption(f"💡 {note}")


def plot_multi_box(
    df: pd.DataFrame,
    col_map: dict[str, str],
    title: str,
    y_label: str,
    refs: Sequence[ThresholdSpec] | None = None,
    note: str | None = None,
    show_notes: bool = True,
) -> None:
    """Plot multiple related metrics on a shared axis to surface divergence.

    Automatically filters out all-NULL columns so Plotly Express never raises
    a mixed-dtype wide-form ``ValueError``.

    Args:
        df: Historical metrics DataFrame containing ``report_date``.
        col_map: Mapping of ``{df_column_name: display_legend_label}``.
        title: Chart title.
        y_label: Shared Y-axis label.
        refs: Optional sequence of ``(value, label, dash, color)`` reference lines.
        note: Optional one-line "What This Unlocks" insight caption.
        show_notes: Whether to render ``note`` below the chart.
    """
    valid = {
        k: v
        for k, v in col_map.items()
        if k in df.columns and not df[k].dropna().empty
    }
    if not valid:
        st.info(f"**{title}:** Not reported.")
        return

    df_m = df[["report_date"] + list(valid.keys())].rename(columns=valid)
    fig = px.line(
        df_m,
        x="report_date",
        y=list(valid.values()),
        markers=True,
        color_discrete_sequence=PASTEL_PRIMARY_PALETTE,
        title=title,
        labels={"value": y_label, "report_date": "Quarter", "variable": "Metric"},
    )
    fig.update_traces(line=dict(width=3), marker=dict(size=7))

    if refs:
        for val, txt, dash, col in refs:
            fig.add_hline(
                y=val,
                line_dash=dash,
                line_color=col,
                annotation_text=txt,
                annotation_font_color=MIDNIGHT_NAVY,
            )

    st.plotly_chart(style_sla_chart(fig), use_container_width=True)
    if show_notes and note:
        st.caption(f"💡 {note}")
