"""Streamlit UI."""

from __future__ import annotations

import streamlit as st


def run_app() -> None:
    if st.session_state.page == "chat":
        from camel.ui.chat_page import render_chat_screen

        render_chat_screen()
        st.stop()

    from camel.ui.setup import render_setup_page

    render_setup_page()
