"""
CAMEL demo entry point.
Run: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

from camel.ui import run_app

load_dotenv()

st.set_page_config(
    page_title="CAMEL Demo",
    page_icon="🐫",
    layout="wide",
)

if "page" not in st.session_state:
    st.session_state.page = "setup"

run_app()
