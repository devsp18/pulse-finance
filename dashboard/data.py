"""Cached data access for the dashboard: live model runs and stored SQLite results."""

from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from export.excel import build_workbook
from model.drivers import Levers, ModelInputs
from model.engine import ModelResult, run_model
from sensitivity.tornado import run_tornado
from storage import db
from storage.build import build


@st.cache_data(show_spinner=False)
def model(levers: Levers) -> ModelResult:
    return run_model(ModelInputs(levers=levers))


@st.cache_data(show_spinner=False)
def tornado(levers: Levers) -> pd.DataFrame:
    return run_tornado(ModelInputs(levers=levers))


@st.cache_resource(show_spinner="Building scenario database...")
def ensure_database() -> str:
    """Build data/pulse.db on first launch so the app works from a fresh clone."""
    if not db.DEFAULT_DB_PATH.exists():
        build(db.DEFAULT_DB_PATH)
    return str(db.DEFAULT_DB_PATH)


@st.cache_data(show_spinner=False)
def stored_annual() -> pd.DataFrame:
    conn = db.connect(ensure_database())
    try:
        return db.annual_by_scenario(conn)
    finally:
        conn.close()


@st.cache_data(show_spinner=False)
def stored_monthly() -> pd.DataFrame:
    conn = db.connect(ensure_database())
    try:
        return db.monthly_revenue(conn)
    finally:
        conn.close()


@st.cache_data(show_spinner=False)
def excel_bytes() -> bytes:
    buf = io.BytesIO()
    build_workbook().save(buf)
    return buf.getvalue()
