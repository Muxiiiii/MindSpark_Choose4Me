"""AI provider settings: choose Gemini / OpenAI / mock, a model and an API key in the page.

Only the shopper sees the settings box (create page and results page); friends never do.
`apply()` runs on every page so the choice made in this browser session is used everywhere.
If the key box is left empty, `core/llm.py` falls back to the key in `.env` or in the
Streamlit Cloud Secrets (GEMINI_API_KEY / OPENAI_API_KEY), so a deployed app works without
anyone typing a key.
"""
from __future__ import annotations

import streamlit as st

PROVIDERS = ["gemini", "openai", "mock"]
STATE = "ai_choice"  # (provider, key, model); a plain key, so it survives pages without the widgets


def _llm():
    # Imported here: the app re-imports core modules on every rerun.
    from core import llm
    return llm


def apply() -> None:
    """Use the provider chosen in this session, or the .env / Secrets defaults if none was chosen."""
    choice = st.session_state.get(STATE)
    if choice:
        _llm().configure(*choice)


def _load_gemini_models() -> None:
    import requests
    key = st.session_state.get("key_gemini", "").strip() or _llm().env_key("gemini")
    if not key:
        st.session_state["models_status"] = "Enter your API key first."
        return
    try:
        models, page = [], None
        while True:
            params = {"pageSize": 100}
            if page:
                params["pageToken"] = page
            response = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                                    headers={"x-goog-api-key": key}, params=params, timeout=20)
            if response.status_code != 200:
                st.session_state["models_status"] = f"Could not load models (HTTP {response.status_code})."
                return
            data = response.json()
            models.extend(m["name"].removeprefix("models/") for m in data.get("models", [])
                          if "generateContent" in m.get("supportedGenerationMethods", [])
                          and "gemini" in m.get("name", ""))
            page = data.get("nextPageToken")
            if not page:
                break
        st.session_state["available_gemini_models"] = sorted(set(models))
        st.session_state["models_status"] = f"Found {len(models)} models. Select one below."
    except requests.RequestException:
        st.session_state["models_status"] = "Could not reach Gemini. Try again."


def render() -> None:
    """The collapsible settings box. Call only on shopper pages."""
    llm = _llm()
    saved = st.session_state.get(STATE)
    current = saved[0] if saved else llm.env_mode()
    with st.expander("AI settings · API key & model", expanded=False):
        provider = st.selectbox("Provider", PROVIDERS,
                                index=PROVIDERS.index(current) if current in PROVIDERS else 0)
        if provider == "gemini":
            st.button("Load available models", on_click=_load_gemini_models)
            if st.session_state.get("models_status"):
                st.caption(st.session_state["models_status"])
            available = st.session_state.get("available_gemini_models", [])
            if available:
                def select_gemini_model():
                    st.session_state["model_gemini"] = st.session_state["available_model_choice"]
                st.selectbox("Available models", available, index=None, placeholder="Choose a model",
                             key="available_model_choice", on_change=select_gemini_model)
        if f"model_{provider}" not in st.session_state:
            st.session_state[f"model_{provider}"] = (saved[2] if saved and saved[0] == provider
                                                     else llm.default_model(provider))
        if f"key_{provider}" not in st.session_state:
            st.session_state[f"key_{provider}"] = saved[1] if saved and saved[0] == provider else ""
        model = st.text_input("Model", key=f"model_{provider}", disabled=provider == "mock")
        key = st.text_input("API key", type="password", key=f"key_{provider}", disabled=provider == "mock")
        has_default = bool(llm.env_key(provider))
        if provider == "mock":
            st.caption("Mock mode makes no API calls. Every must-have comes back as \"not stated\".")
        elif has_default:
            st.caption("Leave the key empty to use the key this app was set up with.")
        elif not key.strip():
            st.info("Enter your API key before uploading screenshots or analyzing a product.")

        def clear_api_key():
            st.session_state[f"key_{provider}"] = ""
        if provider != "mock":
            st.button("Clear API key", on_click=clear_api_key)
    st.session_state[STATE] = (provider, key, model)
    llm.configure(provider, key, model)
