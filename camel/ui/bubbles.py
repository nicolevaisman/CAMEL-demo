"""ChatGPT-style HTML bubbles and Markdown rendering."""

from __future__ import annotations

import html
import re

import markdown
import streamlit as st

from camel.types import ChatMessage, Role

CHAT_LAYOUT_CSS = """
<style>
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="stSidebarNav"] { display: none !important; }
    [data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    footer { display: none !important; }
    .block-container {
        padding-top: 0.25rem !important;
        padding-bottom: 0 !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 100% !important;
    }
    [data-testid="stMainBlockContainer"] {
        max-width: 100% !important;
        width: 100% !important;
        margin: 0 auto !important;
        padding: 0 1.5rem !important;
    }
    @media (min-width: 900px) {
        .block-container:has(.camel-feed) {
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }
        [data-testid="stMainBlockContainer"]:has(.camel-feed) {
            padding-left: 1.25rem !important;
            padding-right: 1.25rem !important;
        }
    }
    [data-testid="stAppViewContainer"] > section {
        max-width: 100% !important;
    }

    [data-testid="stMainBlockContainer"]:has(.camel-feed) {
        min-height: calc(100vh - 4.5rem) !important;
    }

    [data-testid="stAppViewContainer"]:has(.camel-feed) [data-testid="stTextInput"],
    [data-testid="stAppViewContainer"]:has(.camel-feed) [data-testid="stTextInput"] + div,
    [data-testid="stAppViewContainer"]:has(.camel-feed) button[kind="primary"] {
        display: none !important;
    }
</style>
"""

CHAT_BUBBLE_CSS = """
<style>
    .camel-feed {
        display: flex;
        flex-direction: column;
        gap: 1.25rem;
        padding: 0.75rem 0.75rem 2rem 0.75rem;
        width: 100%;
        max-width: min(72rem, 96vw);
        margin: 0 auto;
        min-height: calc(100vh - 6rem);
        box-sizing: border-box;
    }

    .camel-msg-right {
        display: flex;
        justify-content: flex-end;
        width: 100%;
        padding-left: 2%;
    }
    .camel-msg-left {
        display: flex;
        justify-content: flex-start;
        width: 100%;
        padding-right: 2%;
    }
    .camel-msg-center {
        display: flex;
        justify-content: center;
        width: 100%;
    }

    .camel-bubble-user {
        max-width: min(56rem, 78%);
        background: #303030;
        color: #ececec;
        padding: 0.85rem 1.1rem;
        border-radius: 1.25rem 1.25rem 0.35rem 1.25rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.08);
    }
    .camel-bubble-assistant {
        max-width: min(56rem, 78%);
        background: #f4f4f4;
        color: #1a1a1a;
        padding: 0.85rem 1.1rem;
        border-radius: 1.25rem 1.25rem 1.25rem 0.35rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    .camel-bubble-system {
        max-width: 42rem;
        background: #f0f4ff;
        border: 1px solid #c7d2fe;
        color: #374151;
        padding: 0.65rem 1rem;
        border-radius: 0.75rem;
        font-size: 0.9rem;
        text-align: center;
    }

    .camel-label {
        font-size: 0.72rem;
        font-weight: 600;
        opacity: 0.75;
        margin-bottom: 0.4rem;
        letter-spacing: 0.02em;
    }
    .camel-bubble-user .camel-label { color: #b0b0b0; }
    .camel-bubble-assistant .camel-label { color: #6b7280; }

    .camel-bubble-user .camel-text,
    .camel-bubble-assistant .camel-text {
        white-space: normal;
        word-break: break-word;
        margin: 0;
    }
    .camel-md {
        font-size: 0.95rem;
        line-height: 1.45;
        color: #1a1a1a;
    }
    .camel-md > :first-child { margin-top: 0 !important; }
    .camel-md > :last-child { margin-bottom: 0 !important; }
    .camel-md h1, .camel-md h2, .camel-md h3, .camel-md h4 {
        font-weight: 700;
        line-height: 1.3;
        margin: 0.65rem 0 0.3rem 0;
    }
    .camel-md h1 { font-size: 1.15rem; }
    .camel-md h2 { font-size: 1.08rem; }
    .camel-md h3 { font-size: 1.02rem; }
    .camel-md h4 { font-size: 0.98rem; }
    .camel-md p { margin: 0 0 0.4rem 0; }
    .camel-md ul, .camel-md ol {
        margin: 0.2rem 0 0.45rem 0;
        padding-left: 1.4rem;
    }
    .camel-md li { margin: 0.1rem 0; line-height: 1.4; }
    .camel-md li > p { margin: 0; }
    .camel-md strong { font-weight: 700; }
    .camel-md code {
        background: #e2eee2;
        padding: 0.1em 0.35em;
        border-radius: 0.25rem;
        font-size: 0.9em;
        font-family: ui-monospace, Consolas, monospace;
    }
    .camel-md pre {
        margin: 0.4rem 0;
        padding: 0.65rem 0.75rem;
        background: #e8e8e8;
        border-radius: 0.5rem;
        overflow-x: auto;
        line-height: 1.35;
    }
    .camel-md pre code {
        background: none;
        padding: 0;
        font-size: 0.85rem;
    }
    .camel-md-streaming .camel-cursor {
        margin-left: 2px;
    }
    .camel-bubble-user .camel-md {
        color: #ececec;
    }
    .camel-bubble-user .camel-md h1,
    .camel-bubble-user .camel-md h2,
    .camel-bubble-user .camel-md h3,
    .camel-bubble-user .camel-md h4 {
        color: #f5f5f5;
    }
    .camel-bubble-user .camel-md code {
        background: #4a4a4a;
        color: #ececec;
    }
    .camel-bubble-user .camel-md pre {
        background: #3d3d3d;
    }
    .camel-bubble-user .camel-md pre code {
        color: #ececec;
    }
    .camel-bubble-system .camel-text {
        white-space: normal;
        line-height: 1.4;
        margin: 0;
    }
    .camel-cursor {
        display: inline-block;
        animation: camel-blink 1s step-end infinite;
    }
    @keyframes camel-blink { 50% { opacity: 0; } }
</style>
"""

SCROLL_TO_BOTTOM_JS = """
<script>
(function () {
    const doc = window.parent.document;
    const feeds = doc.querySelectorAll(".camel-feed");
    const feed = feeds[feeds.length - 1];
    if (!feed) return;
    let el = feed.parentElement;
    for (let i = 0; i < 15 && el; i++) {
        const canScroll = el.scrollHeight > el.clientHeight + 2;
        if (canScroll) {
            el.scrollTop = el.scrollHeight;
            return;
        }
        el = el.parentElement;
    }
})();
</script>
"""

ROLE_META: dict[Role, tuple[str, str, str]] = {
    "pm": ("📋", "Product Manager · AI User", "right"),
    "programmer": ("👨‍💻", "Software Engineer · AI Assistant", "left"),
    "system": ("⚙️", "Focused task", "center"),
}


def inject_chat_layout() -> None:
    st.markdown(CHAT_LAYOUT_CSS, unsafe_allow_html=True)


def _normalize_markdown_source(text: str) -> str:
    text = text.strip()
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text


def _patch_streaming_markdown(text: str) -> str:
    if text.count("```") % 2 == 1:
        text = text + "\n```"
    return text


def _render_markdown_html(text: str, *, streaming: bool = False) -> str:
    text = text.strip()
    if not text:
        return ""
    if not streaming:
        text = _normalize_markdown_source(text)
    else:
        text = re.sub(r"\n{4,}", "\n\n\n", text)
        text = _patch_streaming_markdown(text)

    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "sane_lists"],
    )
    html_out = md.convert(text)
    cls = "camel-md camel-md-streaming" if streaming else "camel-md"
    return f'<div class="{cls}">{html_out}</div>'


def _message_body(text: str, *, streaming: bool = False) -> str:
    body = _render_markdown_html(text, streaming=streaming)
    if streaming:
        body += '<span class="camel-cursor"> ▌</span>'
    return body


def message_html(role: Role, content: str, *, streaming: bool = False) -> str:
    avatar, label, side = ROLE_META.get(role, ("💬", role, "left"))
    body = _message_body(content, streaming=streaming)

    label_html = ""
    if label or avatar:
        parts = [html.escape(avatar), html.escape(label)]
        label_text = " ".join(p for p in parts if p).strip()
        if label_text:
            label_html = f'<div class="camel-label">{label_text}</div>'

    if side == "center":
        return (
            f'<div class="camel-msg-center">'
            f'<div class="camel-bubble-system">'
            f"{label_html}"
            f'<div class="camel-text">{body}</div></div></div>'
        )

    if side == "right":
        return (
            f'<div class="camel-msg-right">'
            f'<div class="camel-bubble-user">'
            f"{label_html}"
            f'<div class="camel-text">{body}</div></div></div>'
        )

    return (
        f'<div class="camel-msg-left">'
        f'<div class="camel-bubble-assistant">'
        f"{label_html}"
        f'<div class="camel-text">{body}</div></div></div>'
    )


def build_feed_html(messages: list[ChatMessage]) -> str:
    parts = ['<div class="camel-feed">']
    for msg in messages:
        parts.append(
            message_html(
                msg["role"],
                msg["content"],
                streaming=msg.get("streaming", False),
            )
        )
    parts.append("</div>")
    return "\n".join(parts)


def render_feed(placeholder, messages: list[ChatMessage]) -> None:
    html_block = (
        CHAT_BUBBLE_CSS + build_feed_html(messages) + SCROLL_TO_BOTTOM_JS
    )
    placeholder.markdown(html_block, unsafe_allow_html=True)
