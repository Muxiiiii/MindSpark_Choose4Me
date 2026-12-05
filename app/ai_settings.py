"""Server-managed AI settings. No credentials or model controls in the browser."""
from __future__ import annotations

import streamlit as st


def apply() -> None:
    from core import llm
    provider = llm.env_mode()
    llm.configure(provider, llm.env_key(provider), llm.default_model(provider))


def render() -> None:
    from core import llm
    if llm.mode() == "mock":
        st.info("AI is not configured on this deployment. Results use mock defaults.")
    elif not llm.env_key(llm.mode()):
        st.error("AI is unavailable. Please contact the app administrator.")
