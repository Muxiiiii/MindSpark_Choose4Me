"""Look and feel: colorful cards on a light, clean background.

All user / page / model text that goes into HTML here passes through `esc()`.
"""
from __future__ import annotations

import html

import streamlit as st

INK = "#16161D"
BG = "#F5F4FA"
PURPLE = "#CDB4F6"
LIME = "#E3F36B"
BLUE = "#3E4FE0"
ORANGE = "#F26A3D"
PINK = "#F6C1DA"
CARD_COLORS = [PURPLE, LIME, BLUE, ORANGE, PINK]

# background, text color, label
STATUS_STYLE = {
    "met": (LIME, INK, "Met"),
    "not_met": (ORANGE, "#FFFFFF", "Not met"),
    "not_stated": (PURPLE, INK, "Not stated on page"),
}
OUTCOME_STYLE = {
    "buy": (LIME, INK, "Buy it", "Every must-have is backed by the page."),
    "do_not_buy_now": (ORANGE, "#FFFFFF", "Don't buy now", "Something you need is missing or over budget."),
    "check_first": (PURPLE, INK, "Check first", "Nothing rules it out, but something important is unknown."),
}

CSS = f"""
<style>
.stApp {{ background: {BG}; }}
.block-container {{ max-width: 720px; padding-top: 2.6rem; }}
[data-testid="stHeader"] {{ display: none; }}
h1, h2, h3 {{ letter-spacing: -0.02em; color: {INK}; }}
#MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}

.st-key-card_thin {{ background: {LIME} !important; }}
[class*="st-key-card_"], [data-testid="stForm"] {{
  background: #FFFFFF; border: none !important; border-radius: 28px !important;
  box-shadow: 0 6px 24px rgba(22,22,29,.06); padding: 22px 22px 18px !important;
}}
.stButton button, .stFormSubmitButton button, .stLinkButton a {{
  border-radius: 999px !important; font-weight: 600; padding: .55rem 1.4rem;
}}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {{
  background: {INK}; border-color: {INK}; color: #fff;
}}
.stTextInput input, .stTextArea textarea, .stNumberInput input {{ border-radius: 14px !important; }}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {{ color: #A3A2AE !important; font-style: italic; }}

.c4m-hero {{ font-size: 2.6rem; font-weight: 800; letter-spacing: -0.04em; color: {INK}; line-height: 1.15; }}
.c4m-sub {{ color: #6B6B78; margin: .4rem 0 1.4rem; }}
.c4m-step {{ display:flex; align-items:center; gap:.6rem; font-weight:700; font-size:1.15rem; margin:.2rem 0 .6rem; color:{INK}; }}
.c4m-step span {{ display:inline-flex; width:30px; height:30px; border-radius:50%; align-items:center;
  justify-content:center; font-size:.9rem; }}
.c4m-card {{ border-radius: 28px; padding: 22px 24px; margin: -14px 0 0; position: relative;
  box-shadow: 0 -4px 14px rgba(22,22,29,.06); }}
.c4m-card:first-child {{ margin-top: 0; }}
.c4m-card h4 {{ margin: 0 0 .35rem; font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; }}
.c4m-pill {{ display:inline-block; border:1.5px solid currentColor; border-radius:999px; padding:2px 12px;
  font-size:.8rem; margin:2px 6px 2px 0; opacity:.9; }}
.c4m-quote {{ font-size:.92rem; opacity:.85; margin-top:.5rem; }}
.c4m-comment {{ font-size:.92rem; margin-top:.4rem; }}
.c4m-outcome {{ border-radius: 32px; padding: 28px; margin-bottom: 18px; }}
.c4m-outcome .big {{ font-size: 2.4rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.05; }}
.c4m-product {{ display:flex; gap:16px; align-items:center; background:#fff; border-radius:24px; padding:14px;
  box-shadow: 0 6px 24px rgba(22,22,29,.06); margin-bottom: 18px; }}
.c4m-product img {{ width:84px; height:84px; object-fit:cover; border-radius:18px; }}
.c4m-product .ph {{ width:84px; height:84px; border-radius:18px; display:flex; align-items:center;
  justify-content:center; font-size:2rem; font-weight:800; }}
.c4m-votes {{ display:flex; height:12px; border-radius:999px; overflow:hidden; margin:.4rem 0 .2rem; background:#E6E5EE; }}
.c4m-link {{ background:{INK}; color:#fff; border-radius:20px; padding:14px 18px; word-break:break-all;
  font-family: ui-monospace, Menlo, monospace; font-size:.9rem; }}
</style>
"""


def esc(text) -> str:
    return html.escape(str(text or ""), quote=True)


def apply() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def step(n: int, title: str, color: str) -> None:
    fg = "#fff" if color in (BLUE, ORANGE) else INK
    st.markdown(f'<div class="c4m-step"><span style="background:{color};color:{fg}">{n}</span>{esc(title)}</div>',
                unsafe_allow_html=True)


def price_text(price, currency) -> str:
    if price is None:
        return "Price unknown"
    sym = "$" if (currency or "USD").upper() == "USD" else f"{currency} "
    return f"{sym}{price:,.2f}"


def product_strip(product) -> None:
    if product.image:
        thumb = f'<img src="{esc(product.image)}" alt="">'
    else:
        thumb = f'<div class="ph" style="background:{PURPLE}">{esc((product.title or "?")[:1])}</div>'
    brand = f'<div style="color:#6B6B78;font-size:.85rem">{esc(product.brand)}</div>' if product.brand else ""
    st.markdown(
        f'<div class="c4m-product">{thumb}<div>{brand}'
        f'<div style="font-weight:700;font-size:1.1rem;color:{INK}">{esc(product.title)}</div>'
        f'<div style="color:#6B6B78">{esc(price_text(product.price, product.currency))}</div></div></div>',
        unsafe_allow_html=True)
