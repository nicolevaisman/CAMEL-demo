"""Streamlit session_state helpers."""

from __future__ import annotations

import streamlit as st

CHAT_SESSION_KEYS = (
    "chat_run_pending",
    "idea_for_run",
    "run_cfg",
    "chat_just_finished",
    "session",
)


def clear_chat_session() -> None:
    for key in CHAT_SESSION_KEYS:
        st.session_state.pop(key, None)
