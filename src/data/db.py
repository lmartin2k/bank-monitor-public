"""Database access layer for the Short Line Advisors Bank Surveillance Monitor.

Provides cached, read-only SQLite query helpers and schema-safe SQL builders
so UI pages never crash when optional or newly added Call Report columns are
absent from an older local database build.
"""

from __future__ import annotations

import sqlite3
from typing import Any

import pandas as pd
import streamlit as st

DB_PATH: str = "public_monitor.db"


@st.cache_data(ttl=3600, max_entries=25)
def run_query(query: str, params: tuple[Any, ...] = ()) -> pd.DataFrame:
    """Execute a parameterized SQL query against SQLite in read-only URI mode.

    Using ``mode=ro`` prevents accidental write locks during concurrent
    Streamlit sessions, while ``max_entries=25`` bounds RAM usage on
    Streamlit Community Cloud.

    Args:
        query: Parameterized SQLite ``SELECT`` statement.
        params: Positional parameters bound to ``?`` placeholders.

    Returns:
        Query results as a pandas DataFrame.
    """
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        return pd.read_sql_query(query, conn, params=params)


@st.cache_data(ttl=3600, max_entries=4)
def get_available_quarters() -> list[str]:
    """Return distinct reporting quarters in descending chronological order."""
    df = run_query(
        "SELECT DISTINCT report_date FROM quarterly_metrics ORDER BY report_date DESC"
    )
    return df["report_date"].tolist()


@st.cache_data(ttl=3600, max_entries=4)
def get_available_states() -> list[str]:
    """Return sorted list of non-empty U.S. state/territory codes in ``banks``."""
    df = run_query(
        "SELECT DISTINCT state FROM banks "
        "WHERE state IS NOT NULL AND TRIM(state) != '' "
        "ORDER BY state ASC"
    )
    return df["state"].tolist()


@st.cache_data(ttl=3600, max_entries=4)
def get_metrics_columns() -> set[str]:
    """Inspect ``quarterly_metrics`` schema and return available column names."""
    df = run_query("PRAGMA table_info(quarterly_metrics)")
    return set(df["name"].tolist())


def safe_col_sql(
    available_cols: set[str],
    col_name: str,
    expr_if_present: str,
    fallback_sql: str = "NULL",
) -> str:
    """Return a SQL expression if ``col_name`` exists in the table, else a fallback.

    Enables backward compatibility when new FFIEC Call Report metrics (e.g.,
    Q4 2024 disaggregated NDFI schedules or international pillars) are queried
    against an older ``public_monitor.db`` snapshot.
    """
    return expr_if_present if col_name in available_cols else fallback_sql
