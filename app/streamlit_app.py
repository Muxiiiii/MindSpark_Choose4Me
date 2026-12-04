"""Choose4Me Streamlit app.

    streamlit run app/streamlit_app.py

Three views, switched by URL query params:
  (default)     shopper: write the brief, add the product, create a poll
  ?poll=<id>    friend: swipe the product card to vote, then say why
  ?result=<id>  shopper: must-have check, comments grouped by must-have, outcome
"""
from __future__ import annotations

import base64
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

# Dev convenience: re-import our own modules on every rerun, so code changes show up after a
# browser refresh (no server restart). swipe.py is left alone: it registers a component once.
for _name in [m for m in sys.modules if m in ("core", "theme") or m.startswith("core.")]:
    del sys.modules[_name]

import focused_questions  # noqa: E402
import theme  # noqa: E402
import vote_only_note  # noqa: E402
from swipe import swipe_card  # noqa: E402
from theme import BLUE, CARD_COLORS, INK, LIME, ORANGE, PINK, PURPLE, esc  # noqa: E402

from core import extract, llm, storage, vision  # noqa: E402
from core.pipeline import run_decision  # noqa: E402
from core.schemas import Brief, MustHave  # noqa: E402
from core.summarize import summarize, too_thin  # noqa: E402

st.set_page_config(page_title="Choose4Me", page_icon="🛍️", layout="centered")
theme.apply()

with st.expander("AI settings · API key & model", expanded=False):
    st.caption("Expand to configure your AI. Click the title again to minimize; your settings stay active.")
    ai_provider = st.selectbox("Provider", ["gemini", "mock", "openai"])
    if ai_provider == "gemini":
        def load_gemini_models():
            import requests
            key = st.session_state.get("key_gemini", "").strip()
            if not key:
                st.session_state["models_status"] = "Enter your API key first."
                return
            try:
                models = []
                page = None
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
        st.button("Load available models", on_click=load_gemini_models)
        if st.session_state.get("models_status"):
            st.caption(st.session_state["models_status"])
        available = st.session_state.get("available_gemini_models", [])
        if available:
            def select_gemini_model():
                st.session_state["model_gemini"] = st.session_state["available_model_choice"]
            st.selectbox("Available models", available, index=None, placeholder="Choose a model",
                         key="available_model_choice", on_change=select_gemini_model)
    ai_model = st.text_input("Model", value="gemini-3.5-flash-lite" if ai_provider == "gemini" else "gpt-4o-mini",
                             key=f"model_{ai_provider}")
    ai_key = st.text_input("API key", type="password", key=f"key_{ai_provider}")
    st.caption("Key stays in this browser session on the local server. Requests go to your selected provider.")
    if ai_provider != "mock" and not ai_key.strip():
        st.info("Enter your API key before uploading screenshots or analyzing a product.")
    def clear_api_key():
        st.session_state[f"key_{ai_provider}"] = ""
    st.button("Clear API key", on_click=clear_api_key)
llm.configure(ai_provider, ai_key, ai_model)

VOTE_STYLE = {"support": (LIME, INK, "♥ Buy it"), "against": (ORANGE, "#fff", "✕ Not now"),
              "not_sure": (PURPLE, INK, "? Not sure")}
STANCE_ICON = {"supports": "👍", "concern": "⚠️", "neutral": "💬"}


def base_url() -> str:
    try:
        return st.context.url.split("?")[0].rstrip("/") + "/"
    except Exception:
        return "http://localhost:8501/"


def image_to_data_url(upload) -> str | None:
    if upload is None:
        return None
    from PIL import Image

    img = Image.open(upload).convert("RGB")
    img.thumbnail((700, 700))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- shopper: create
def shopper_view() -> None:
    if "created_poll" in st.session_state:
        poll_created_view(st.session_state["created_poll"])
        return

    st.markdown('<div class="c4m-hero">Choose4Me</div>'
                '<div class="c4m-sub">Should you buy it? Ask friends, check what really matters.</div>',
                unsafe_allow_html=True)

    with st.container(key="card_brief"):
        theme.step(1, "What do you need?", PURPLE)
        st.caption("Write this before you look closely at the product page.")
        use = st.text_input("What is it for?",
                            placeholder="When and where you'll use it — e.g. daily commute in a New York winter")
        c1, c2 = st.columns([2, 1])
        budget = c1.number_input("Budget (0 = no budget)", min_value=0.0, value=0.0, step=10.0)
        currency = c2.text_input("Currency", value="USD")
        mh_text = st.text_area(
            "Must-haves, one per line",
            placeholder="Things it must have, or you won't buy it. One per line, e.g.\n"
                        "keeps me warm below freezing\nhas a hood")
        owned = st.text_input("Similar things you already own (optional)",
                              placeholder="So friends can compare — e.g. a light wool coat that isn't warm enough")
        uncertainty = st.text_input("What are you most unsure about? (optional)",
                                    placeholder="Your main doubt — e.g. is it worth the price?")

    with st.container(key="card_product"):
        theme.step(2, "The product", LIME)
        shots = st.file_uploader(
            "Screenshots of the product page",
            type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True,
            help="Fastest way, works for any store including Amazon. On a Mac: Cmd+Shift+4 and drag over "
                 "the product. Include the title, price and the 'About this item' / details part.")
        st.caption("Take 1–3 screenshots showing the title, price and product details. "
                   "Stores that allow it can also be read from the link alone.")
        url = st.text_input("Product link (optional)",
                            placeholder="So friends can open the page — e.g. https://www.amazon.com/dp/…")
        with st.expander("Other options: paste page text, product photo, fix name or price"):
            pasted = st.text_area(
                "Product page text",
                placeholder="Everything on the product page, copied with Cmd+A, Cmd+C — e.g. title, price, "
                            "'About this item', product details")
            photo = st.file_uploader("Product photo for the card", type=["png", "jpg", "jpeg", "webp"])
            title = st.text_input("Product name", placeholder="Only if the name we found is wrong")
            price = st.number_input("Price (0 = read from the page)", min_value=0.0, value=0.0)

    clicked = st.button("Create poll", type="primary", use_container_width=True)
    pending = st.session_state.get("pending_poll")
    if pending and not clicked:
        brief, product = pending
        found = "the name and price" if product.price is not None else "the name"
        with st.container(key="card_thin"):
            st.markdown(f"**We only found {found}.** Add a screenshot of the **'About this item'** or "
                        "**product details** part above and click **Create poll** again, so we can check "
                        "your must-haves. Or continue — must-haves we can't find will show as *not stated*.")
            if st.button("Continue anyway", use_container_width=True):
                st.session_state.pop("pending_poll")
                st.session_state["created_poll"] = storage.create_poll(brief, product)
                st.rerun()
        return
    if not clicked:
        return
    st.session_state.pop("pending_poll", None)

    must_haves = [MustHave(id=f"m{i + 1}", text=t.strip()) for i, t in enumerate(mh_text.splitlines()) if t.strip()]
    if not use or not must_haves:
        st.error("Please say what it's for and add at least one must-have.")
        return
    brief = Brief(intended_use=use, budget=budget or None, currency=currency, must_haves=must_haves,
                  owned_items=owned, main_uncertainty=uncertainty)
    shot_urls = [vision.to_data_url(f.getvalue()) for f in (shots or [])]
    fix = dict(title=title or None, price=price or None, currency=currency, url=url or None)
    try:
        if shot_urls:
            with st.spinner("Reading your screenshots…"):
                text = vision.transcribe(shot_urls)
            if not text:
                st.error("Couldn't read the screenshots. Choose Gemini or OpenAI in AI settings and enter "
                         "a key for a model that supports images. You can paste the page text instead.")
                return
            if pasted.strip():
                text += "\n\n" + pasted.strip()
            product = extract.from_text(text, source="screenshot", **fix)
        elif pasted.strip():
            product = extract.from_text(pasted, **fix)
        elif url and extract.known_blocker(url):
            st.info(f"**{extract.known_blocker(url)}** doesn't let apps read its pages. Add 1–3 **screenshots** "
                    "of the product page above (Cmd+Shift+4 on a Mac). Keep the link so friends can open it.")
            return
        elif url:
            product = extract.from_url(url)
        else:
            st.error("Add screenshots of the product page or a product link.")
            return
    except extract.BlockedPage:
        st.info("This store doesn't let apps read its pages. Add 1–3 **screenshots** of the product page above.")
        return
    except Exception as e:
        where = "your screenshots" if shot_urls else "the pasted text" if pasted.strip() else "that link"
        st.error(f"Something went wrong reading {where}: {type(e).__name__}: {e}")
        if not shot_urls and not pasted.strip():
            st.caption("Try adding screenshots of the product page instead.")
        return

    with st.spinner("Pulling out the key facts…"):
        product = summarize(product)
    image = image_to_data_url(photo) or (image_to_data_url(shots[0]) if shots else None)
    if image:
        product = product.model_copy(update={"image": image})
    if too_thin(product):
        st.session_state["pending_poll"] = (brief, product)
        st.rerun()
    st.session_state["created_poll"] = storage.create_poll(brief, product)
    st.rerun()


def poll_created_view(poll_id: str) -> None:
    loaded = storage.load_poll(poll_id)
    if not loaded:
        st.session_state.pop("created_poll", None)
        st.rerun()
    brief, product, _ = loaded
    st.markdown('<div class="c4m-hero">Your poll is ready</div>'
                '<div class="c4m-sub">Send the link to friends. They swipe to vote and say why.</div>',
                unsafe_allow_html=True)
    theme.product_strip(product)
    if product.highlights:
        st.markdown(" ".join(f'<span class="c4m-pill" style="color:{INK}">{esc(h)}</span>'
                             for h in product.highlights), unsafe_allow_html=True)

    poll_url = f"{base_url()}?poll={poll_id}"
    result_url = f"{base_url()}?result={poll_id}"
    st.markdown("#### Link for friends")
    st.code(poll_url, language=None)
    st.markdown("#### Your results")
    st.code(result_url, language=None)
    c1, c2, c3 = st.columns(3)
    c1.link_button("Open friend poll", poll_url, use_container_width=True)
    c2.link_button("See results", result_url, use_container_width=True)
    if c3.button("New poll", use_container_width=True):
        st.session_state.pop("created_poll")
        st.rerun()


# ---------------------------------------------------------------- friend: swipe
def friend_view(poll_id: str) -> None:
    loaded = storage.load_poll(poll_id)
    if not loaded:
        st.error("Poll not found.")
        return
    brief, product, comments = loaded
    vkey, skey = f"vote_{poll_id}", f"sent_{poll_id}"
    rnd = st.session_state.setdefault(f"round_{poll_id}", 0)

    if st.session_state.get(skey):
        bg, fg, label = VOTE_STYLE[st.session_state[skey]]
        st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}">'
                    f'<div class="big">Thanks!</div><div>You voted {esc(label)}. Your friend will see it.</div></div>',
                    unsafe_allow_html=True)
        if st.button("Vote as another friend"):
            for k in (vkey, skey):
                st.session_state.pop(k, None)
            st.session_state[f"round_{poll_id}"] = rnd + 1
            st.rerun()
        return

    vote = st.session_state.get(vkey)
    if vote is None:
        st.markdown('<div class="c4m-hero" style="font-size:2rem">Should they buy this?</div>'
                    f'<div class="c4m-sub">{len(comments)} friend(s) voted so far</div>', unsafe_allow_html=True)
        data = {
            "title": product.title, "brand": product.brand, "image": product.image,
            "price": theme.price_text(product.price, product.currency),
            "highlights": product.highlights[:4], "use": brief.intended_use,
            "must_haves": [m.text for m in brief.must_haves][:4], "colors": CARD_COLORS,
        }
        new_vote = swipe_card(data, key=f"swipe_{poll_id}_{rnd}")
        # Fallback in case the swipe card can't load in this browser.
        st.caption("Card not showing? Vote here:")
        f1, f2, f3 = st.columns(3)
        if f1.button("✕ Not now", key=f"fb_no_{rnd}", use_container_width=True):
            new_vote = "against"
        if f2.button("? Not sure", key=f"fb_maybe_{rnd}", use_container_width=True):
            new_vote = "not_sure"
        if f3.button("♥ Buy it", key=f"fb_yes_{rnd}", use_container_width=True):
            new_vote = "support"
        if new_vote:
            st.session_state[vkey] = new_vote
            st.rerun()
        if product.url:
            st.caption(f"[Open the product page]({product.url})")
        return

    bg, fg, label = VOTE_STYLE[vote]
    st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}">'
                f'<div style="font-size:.9rem;opacity:.8">Your vote</div><div class="big">{esc(label)}</div></div>',
                unsafe_allow_html=True)
    with st.form("why"):
        name = st.text_input("Your name")
        st.markdown("**Why?** Most helpful if it's about what they need:")
        st.markdown(" ".join(f'<span class="c4m-pill" style="color:{INK}">{esc(m.text)}</span>'
                             for m in brief.must_haves), unsafe_allow_html=True)
        text = st.text_area("Your reason", label_visibility="collapsed",
                            placeholder="e.g. Looks great, but I'm not sure it's warm enough for January")
        if st.form_submit_button("Send", type="primary", use_container_width=True):
            storage.add_comment(poll_id, name, vote, text)
            st.session_state[skey] = vote
            st.rerun()
    if st.button("Change my vote"):
        st.session_state.pop(vkey)
        st.session_state[f"round_{poll_id}"] = rnd + 1
        st.rerun()


# ---------------------------------------------------------------- shopper: result
def votes_bar(counts: dict) -> None:
    total = sum(counts.values()) or 1
    segs = "".join(f'<div style="width:{100 * counts.get(k, 0) / total}%;background:{VOTE_STYLE[k][0]}"></div>'
                   for k in ("support", "not_sure", "against"))
    st.markdown(f'<div class="c4m-votes">{segs}</div>'
                f'<div style="font-size:.85rem;color:#6B6B78">♥ {counts.get("support", 0)} buy it · '
                f'? {counts.get("not_sure", 0)} not sure · ✕ {counts.get("against", 0)} not now</div>',
                unsafe_allow_html=True)


def result_view(poll_id: str) -> None:
    loaded = storage.load_poll(poll_id)
    if not loaded:
        st.error("Poll not found.")
        return
    brief, product, comments = loaded
    st.markdown('<div class="c4m-hero" style="font-size:2rem">Your decision</div>', unsafe_allow_html=True)
    theme.product_strip(product)
    st.caption(f"{len(comments)} friend response(s) · LLM mode: {llm.mode()}")

    rkey = f"result_{poll_id}_{len(comments)}"
    if rkey not in st.session_state:
        if not st.button("Analyze", type="primary", use_container_width=True):
            st.code(f"{base_url()}?poll={poll_id}", language=None)
            st.caption("Friend link above. Analyze once a few friends have voted.")
            return
        with st.spinner("Checking the page against your must-haves…"):
            st.session_state[rkey] = run_decision(brief, product, comments)
    result = st.session_state[rkey]

    bg, fg, label, tagline = theme.OUTCOME_STYLE[result.outcome]
    st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}"><div class="big">{label}</div>'
                f'<div style="margin-top:.3rem;opacity:.85">{tagline}</div>'
                f'<div style="margin-top:.9rem">{esc(result.explanation)}</div></div>', unsafe_allow_html=True)
    if result.budget_note:
        st.caption(result.budget_note)
    votes_bar(result.vote_counts)
    vote_only_note.show(comments)

    st.markdown("### Your must-haves")
    by_id = {c.id: c for c in comments}
    cards = []
    for m in brief.must_haves:
        check = next(c for c in result.checks if c.must_have_id == m.id)
        cbg, cfg, clabel = theme.STATUS_STYLE[check.status]
        inner = f'<h4>{esc(m.text)}</h4><span class="c4m-pill">{clabel}</span>'
        if check.evidence:
            where = "In your screenshot" if product.source == "screenshot" else "On the page"
            inner += f'<div class="c4m-quote">{where}: “{esc(check.evidence)}”</div>'
        elif check.note:
            inner += f'<div class="c4m-quote">{esc(check.note)}</div>'
        for link in result.comment_links:
            if link.must_have_id == m.id:
                c = by_id[link.comment_id]
                inner += (f'<div class="c4m-comment">{STANCE_ICON[link.stance]} <b>{esc(c.author)}</b>: '
                          f'{esc(c.text)}</div>')
        cards.append(f'<div class="c4m-card" style="background:{cbg};color:{cfg}">{inner}</div>')
    st.markdown("".join(cards), unsafe_allow_html=True)

    result = focused_questions.render(brief, product, result, rkey)
    if result.questions:
        items = "".join(f"<li>{esc(q)}</li>" for q in result.questions)
        st.markdown(f'<div class="c4m-outcome" style="background:{BLUE};color:#fff;margin-top:18px">'
                    f'<h4 style="margin:0 0 .4rem;color:#fff">Check before buying</h4><ul>{items}</ul></div>',
                    unsafe_allow_html=True)

    taste = [by_id[l.comment_id] for l in result.comment_links if not l.must_have_id and by_id[l.comment_id].text.strip()]
    if taste:
        items = "".join(f'<div class="c4m-comment">💬 <b>{esc(c.author)}</b>: {esc(c.text) or "(no comment)"}</div>'
                        for c in taste)
        st.markdown(f'<div class="c4m-outcome" style="background:{PINK};color:{INK}">'
                    f'<h4 style="margin:0">Taste & other comments</h4>{items}</div>', unsafe_allow_html=True)


def login_view() -> None:
    logo_path = Path(__file__).resolve().parent / "choose4me-logo.png"
    logo_data = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    st.markdown('''<style>
    .st-key-card_login {max-width:480px;margin:0 auto;}
    .login-brand {display:flex;align-items:center;justify-content:flex-start;gap:14px;margin:0 0 20px;}
    .login-brand img {width:72px;height:auto;border-radius:15px;}
    .login-title {font-size:2.7rem;font-weight:800;line-height:1.05;letter-spacing:-.055em;margin:12px 0;}
    .login-note {color:#6B6B78;font-size:.95rem;line-height:1.6;margin-bottom:24px;}
    .login-footer {text-align:center;color:#6B6B78;font-size:.8rem;margin:24px 0;}
    </style>''', unsafe_allow_html=True)
    with st.container(key="card_login"):
        st.markdown(f'<div class="login-brand"><img src="data:image/png;base64,{logo_data}" alt="Choose4Me"><span class="c4m-pill" style="background:#CDB4F6;border:0;margin:0">A little clarity, together.</span></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="login-title">Good choices<br>start here.</div>'
                    '<div class="login-note">Bring your wishlist. Get a fresh perspective.<br>'
                    'Decide with a little help from your friends.</div>', unsafe_allow_html=True)
        st.subheader("Welcome back")
        st.caption("Preview only · No real account or password required.")
        with st.form("login_preview", border=False):
            email = st.text_input("Email address", placeholder="you@example.com")
            st.text_input("Password", type="password", placeholder="Use any demo password")
            submitted = st.form_submit_button("Log in →", type="primary", use_container_width=True)
        if submitted:
            address = email.strip()
            if "@" not in address or "." not in address.rsplit("@", 1)[-1]:
                st.error("Enter an email address to try the preview, or continue as a guest.")
            else:
                st.session_state["demo_user"] = address.split("@", 1)[0]
                st.rerun()
        st.caption("Just looking around?")
        if st.button("Continue as a guest", use_container_width=True):
            st.session_state["demo_user"] = "Guest"
            st.rerun()
    st.markdown('<div class="login-footer">Your needs. Your friends. Your choice.</div>', unsafe_allow_html=True)


params = st.query_params
if "poll" in params:
    friend_view(params["poll"])
elif "result" in params:
    result_view(params["result"])
else:
    if "demo_user" not in st.session_state:
        login_view()
    else:
        greeting, logout = st.columns([3, 1])
        greeting.caption(f"Hi, {st.session_state['demo_user']} · Demo session")
        if logout.button("Log out", use_container_width=True):
            st.session_state.pop("demo_user", None)
            st.session_state.pop("created_poll", None)
            st.session_state.pop("pending_poll", None)
            st.rerun()
        shopper_view()
