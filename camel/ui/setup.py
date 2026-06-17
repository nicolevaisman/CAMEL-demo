"""Setup screen: idea input and sidebar settings."""

from __future__ import annotations

import os

import streamlit as st

from camel.types import RunConfig


def sidebar_settings() -> RunConfig:
    st.sidebar.header("Settings")
    api_key = st.sidebar.text_input(
        "OpenAI API Key",
        type="password",
        value=os.getenv("OPENAI_API_KEY", ""),
    )
    model = st.sidebar.selectbox(
        "Model",
        ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"],
    )
    max_teacher_turns = st.sidebar.slider("Max Teacher turns", 2, 8, 3)
    return RunConfig(
        api_key=api_key or None,
        model=model,
        max_teacher_turns=max_teacher_turns,
    )


def render_setup_page() -> None:
    st.title("🐫 CAMEL — Role-Playing Demo")
    st.caption(
        "Li et al., NeurIPS 2023 · [arxiv:2303.17760](https://arxiv.org/abs/2303.17760)"
    )
    st.markdown(
        """
**CAMEL** shows how two LLM agents can collaborate with almost no human input: one plays the
**user** (here, a **Teacher**) and the other the **assistant** (a **Game Designer**), guided by
focused role prompts so they stay on task. In this demo you provide a single initial idea; the app
then refines it into a focused task and runs a short Teacher ↔ Game Designer dialogue—designing
an educational game, live on screen.
        """
    )

    cfg = sidebar_settings()
    idea = st.text_input(
        "What would you like to build?",
        value="Create an educational game that helps children learn fractions",
    )

    if st.button("Start collaboration", type="primary", use_container_width=True):
        if not idea.strip():
            st.error("Please enter an initial idea.")
        elif not (cfg["api_key"] or os.getenv("OPENAI_API_KEY")):
            st.error("Please enter an OpenAI API key in the sidebar or .env file.")
        else:
            st.session_state.page = "chat"
            st.session_state.idea_for_run = idea.strip()
            st.session_state.run_cfg = cfg
            st.session_state.pop("session", None)
            st.session_state.chat_run_pending = True
            st.session_state.pop("chat_just_finished", None)
            st.rerun()
