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

# Dev convenience, opt-in: with C4M_DEV_RELOAD=1 in .env, re-import our own modules on every rerun,
# so code changes show up after a browser refresh (no server restart). Off by default: when several
# people use the app at once (e.g. a deployed poll), one rerun can delete a module another is still
# importing, which crashes that page. swipe.py is left alone: it registers a component once.
import os  # noqa: E402

from dotenv import load_dotenv  # noqa: E402

load_dotenv()
if os.getenv("C4M_DEV_RELOAD") == "1":
    for _name in [m for m in sys.modules if m in ("core", "theme") or m.startswith("core.")]:
        del sys.modules[_name]

import ai_settings  # noqa: E402
import focused_questions  # noqa: E402
import result_headline  # noqa: E402
import theme  # noqa: E402
import vote_only_note  # noqa: E402
from swipe import swipe_card  # noqa: E402
from theme import BLUE, CARD_COLORS, INK, LIME, ORANGE, PINK, PURPLE, esc  # noqa: E402

from core import compare, extract, storage, vision  # noqa: E402
from core.pipeline import run_decision, decision_cache_key  # noqa: E402
from core.schemas import Brief, MustHave  # noqa: E402
from core.summarize import summarize, too_thin  # noqa: E402

st.set_page_config(page_title="Choose4Me", page_icon="🛍️", layout="centered")
theme.apply()

ai_settings.apply()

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
    ai_settings.render()
    if "created_poll" in st.session_state:
        poll_created_view(st.session_state["created_poll"])
        return

    st.markdown('<div class="c4m-hero" style="margin-bottom:1rem">Choose4Me</div>', unsafe_allow_html=True)

    with st.container(key="card_brief"):
        theme.step(1, "What do you need?", PURPLE)
        use = st.text_input("What's it for?", placeholder="e.g. daily commute in a New York winter")
        c1, c2 = st.columns([2, 1])
        budget = c1.number_input("Budget", min_value=0.0, value=0.0, step=10.0, help="Leave at 0 for no budget.")
        currency = c2.selectbox("Currency", ["USD", "EUR", "GBP", "CAD", "CNY", "JPY"])
        mh_text = st.text_area("Must-haves, one per line",
                               placeholder="e.g.\nkeeps me warm below freezing\nhas a hood")
        with st.expander("More context (optional)"):
            owned = st.text_input("Similar things you already own",
                                  placeholder="e.g. a light wool coat that isn't warm enough")
            uncertainty = st.text_input("What are you most unsure about?",
                                        placeholder="e.g. is it worth the price?")

    with st.container(key="card_product"):
        theme.step(2, "The product", LIME)
        n = product_count()
        inputs = [product_inputs(i, n) for i in range(n)]

    clicked = st.button("Create poll", type="primary", use_container_width=True)
    pending = st.session_state.get("pending_poll")
    if pending and not clicked:
        brief, products, thin = pending
        with st.container(key="card_thin"):
            which = "" if len(products) == 1 else " for " + ", ".join(f"product {i + 1}" for i in thin)
            st.markdown(f"Add a screenshot of the **product details**{which} so we can check your must-haves.")
            if st.button("Continue anyway", use_container_width=True):
                st.session_state.pop("pending_poll")
                st.session_state["created_poll"] = storage.create_poll(brief, products)
                st.rerun()
        return
    if not clicked:
        return
    st.session_state.pop("pending_poll", None)

    must_haves = [MustHave(id=f"m{i + 1}", text=t.strip()) for i, t in enumerate(mh_text.splitlines()) if t.strip()]
    if not use or not must_haves:
        st.error("Please say what it's for and add at least one must-have.")
        return
    who = st.session_state.get("demo_user", "")
    brief = Brief(intended_use=use, budget=budget or None, currency=currency, must_haves=must_haves,
                  owned_items=owned, main_uncertainty=uncertainty,
                  shopper_name="" if who == "Guest" else who)
    products = []
    for i, inp in enumerate(inputs):
        product = read_product(inp, currency, f"product {i + 1}: " if n > 1 else "")
        if product is None:
            return
        products.append(product)
    thin = [i for i, product in enumerate(products) if too_thin(product)]
    if thin:
        st.session_state["pending_poll"] = (brief, products, thin)
        st.rerun()
    st.session_state["created_poll"] = storage.create_poll(brief, products)
    st.rerun()


MAX_PRODUCTS = 5


def product_count() -> int:
    """'Number of products  (−) 2 (+)' on one line, 1 to MAX_PRODUCTS."""
    n = st.session_state.setdefault("n_products", 1)

    def step(d: int) -> None:
        st.session_state["n_products"] = min(MAX_PRODUCTS, max(1, st.session_state["n_products"] + d))

    with st.container(key="stepper", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown('<div class="c4m-steplabel">Number of products</div>', unsafe_allow_html=True, width="content")
        with st.container(key="stepctl", horizontal=True, vertical_alignment="center", gap=None, width="content"):
            st.button("−", key="n_minus", on_click=step, args=(-1,), disabled=n <= 1)
            st.markdown(f'<div class="c4m-num">{n}</div>', unsafe_allow_html=True, width="content")
            st.button("+", key="n_plus", on_click=step, args=(1,), disabled=n >= MAX_PRODUCTS)
    return n


def product_inputs(i: int, n: int) -> dict:
    """The input boxes for product i (of n). Product 1 looks exactly like the single-product form."""
    if n > 1:
        st.markdown(f"**Product {i + 1}**")
    shots = st.file_uploader(
        "Screenshots of this product",
        type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key=f"shots_{i}",
        help="Fastest way, works for any store including Amazon. On a Mac: Cmd+Shift+4 and drag over "
             "the product. Include the title, price and the 'About this item' / details part.")
    st.caption("1–3 screenshots of one product: title, price and details.")
    url = st.text_input("Product link (optional)", key=f"url_{i}",
                        placeholder="So friends can open the page — e.g. https://www.amazon.com/dp/…")
    with st.expander("Other options: paste page text, product photo, fix name or price"):
        pasted = st.text_area(
            "Product page text", key=f"pasted_{i}",
            placeholder="Everything on the product page, copied with Cmd+A, Cmd+C — e.g. title, price, "
                        "'About this item', product details")
        photo = st.file_uploader("Product photo for the card", type=["png", "jpg", "jpeg", "webp"], key=f"photo_{i}")
        title = st.text_input("Product name", placeholder="Only if the name we found is wrong", key=f"title_{i}")
        price = st.number_input("Price (0 = read from the page)", min_value=0.0, value=0.0, key=f"price_{i}")
    if i < n - 1:
        st.divider()
    return dict(shots=shots, url=url, pasted=pasted, photo=photo, title=title, price=price)


def read_product(inp: dict, currency: str, label: str):
    """Turn one product's inputs into a Product, or show an error and return None.

    `label` ("product 2: " or "") goes in front of messages when there are several products.
    """
    shots, url, pasted = inp["shots"], inp["url"], inp["pasted"]
    shot_urls = [vision.to_data_url(f.getvalue()) for f in (shots or [])]
    fix = dict(title=inp["title"] or None, price=inp["price"] or None, currency=currency, url=url or None)
    tag = label[:1].upper() + label[1:] if label else ""
    try:
        if shot_urls:
            with st.spinner(f"Reading {label.rstrip(': ') + ' ' if label else 'your '}screenshots…"):
                text = vision.transcribe(shot_urls)
            if not text:
                st.error(f"{tag}Couldn't read the screenshots. Please try again or paste the page text instead.")
                return None
            if pasted.strip():
                text += "\n\n" + pasted.strip()
            product = extract.from_text(text, source="screenshot", **fix)
        elif pasted.strip():
            product = extract.from_text(pasted, **fix)
        elif url and extract.known_blocker(url):
            st.info(f"{tag}**{extract.known_blocker(url)}** doesn't let apps read its pages. Add 1–3 "
                    "**screenshots** of the product page above (Cmd+Shift+4 on a Mac). Keep the link so "
                    "friends can open it.")
            return None
        elif url:
            product = extract.from_url(url)
        else:
            st.error(f"{tag}Add screenshots of the product page or a product link.")
            return None
    except extract.BlockedPage:
        st.info(f"{tag}This store doesn't let apps read its pages. Add 1–3 **screenshots** of the product page above.")
        return None
    except Exception as e:
        where = "your screenshots" if shot_urls else "the pasted text" if pasted.strip() else "that link"
        st.error(f"{tag}Something went wrong reading {where}: {type(e).__name__}: {e}")
        if not shot_urls and not pasted.strip():
            st.caption("Try adding screenshots of the product page instead.")
        return None

    with st.spinner("Pulling out the key facts…"):
        product = summarize(product)
    image = image_to_data_url(inp["photo"]) or (image_to_data_url(shots[0]) if shots else None)
    if image:
        product = product.model_copy(update={"image": image})
    return product


def poll_created_view(poll_id: str) -> None:
    loaded = storage.load_products(poll_id)
    if not loaded:
        st.session_state.pop("created_poll", None)
        st.rerun()
    brief, products, _ = loaded
    how = "They swipe to vote." if len(products) == 1 else "They pick their favorite."
    st.markdown('<div class="c4m-hero">Your poll is ready</div>'
                f'<div class="c4m-sub">Send the link to friends. {how}</div>',
                unsafe_allow_html=True)
    for product in products:
        theme.product_strip(product)
    if len(products) == 1 and products[0].highlights:
        st.markdown(" ".join(f'<span class="c4m-pill" style="color:{INK}">{esc(h)}</span>'
                             for h in products[0].highlights), unsafe_allow_html=True)

    poll_url = f"{base_url()}?poll={poll_id}"
    result_url = f"{base_url()}?result={poll_id}"
    with st.container(key="card_share"):
        st.markdown("#### Send this link to friends")
        st.caption("Copy it (button on the right) and paste it in your group chat.")
        st.code(poll_url, language=None)
        st.link_button("Preview what friends see", poll_url, use_container_width=True)
    st.markdown("#### Your results link (just for you)")
    st.caption("Bookmark it to come back later.")
    st.code(result_url, language=None)
    c2, c3 = st.columns(2)
    c2.link_button("See results", result_url, type="primary", use_container_width=True)
    if c3.button("New poll", use_container_width=True):
        st.session_state.pop("created_poll")
        st.rerun()


# ---------------------------------------------------------------- friend: swipe
def card_data(brief: Brief, product) -> dict:
    """What the swipe card shows for one product."""
    return {
        "title": product.title, "brand": product.brand, "image": product.image,
        "price": theme.price_text(product.price, product.currency)
                 + (f" · budget {theme.price_text(brief.budget, brief.currency)}" if brief.budget else ""),
        "highlights": product.highlights[:4], "use": brief.intended_use,
        "must_haves": [m.text for m in brief.must_haves][:4], "colors": CARD_COLORS,
        "doubt": brief.main_uncertainty,
    }


def friend_view(poll_id: str) -> None:
    loaded = storage.load_products(poll_id)
    if not loaded:
        st.error("Poll not found.")
        return
    brief, products, comments = loaded
    if len(products) > 1:
        friend_multi_view(poll_id, brief, products)
        return
    product = products[0]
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
        name = esc(brief.shopper_name)
        st.markdown(f'<div class="c4m-hero" style="font-size:2rem">Should {name or "your friend"} buy this?</div>'
                    f'<div class="c4m-sub" style="margin-bottom:.6rem">{name or "Your friend"} needs your take! Swipe or tap to vote.</div>',
                    unsafe_allow_html=True)
        new_vote = swipe_card(card_data(brief, product), key=f"swipe_{poll_id}_{rnd}")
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
        st.markdown(f"**Why?** Most helpful if it's about what {esc(brief.shopper_name) or 'they'} "
                    f"{'needs' if brief.shopper_name else 'need'}:")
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


def friend_multi_view(poll_id: str, brief: Brief, products: list) -> None:
    """2-3 products: friends pick one side by side, or swipe one card per product."""
    n = len(products)
    rnd = st.session_state.setdefault(f"round_{poll_id}", 0)
    skey, nkey = f"sent_{poll_id}", f"fname_{poll_id}"
    pkey, ikey, vkey = f"pick_{poll_id}_{rnd}", f"swipe_i_{poll_id}_{rnd}", f"swipe_v_{poll_id}_{rnd}"

    if st.session_state.get(skey):
        st.markdown(f'<div class="c4m-outcome" style="background:{LIME};color:{INK}">'
                    '<div class="big">Thanks!</div><div>Your votes are in. Your friend will see them.</div></div>',
                    unsafe_allow_html=True)
        if st.button("Vote as another friend"):
            st.session_state.pop(skey, None)
            st.session_state.pop(nkey, None)
            st.session_state[f"round_{poll_id}"] = rnd + 1
            st.rerun()
        return

    name = esc(brief.shopper_name)
    st.markdown(f'<div class="c4m-hero" style="font-size:2rem">Which one should {name or "your friend"} buy?</div>'
                f'<div class="c4m-sub" style="margin-bottom:.6rem">{name or "Your friend"} needs your take! '
                'Pick one, or swipe through them.</div>', unsafe_allow_html=True)
    mode = st.segmented_control("Vote by", ["Pick one", "Swipe"], default="Pick one",
                                key=f"mode_{poll_id}_{rnd}", label_visibility="collapsed") or "Pick one"
    if st.session_state.get(f"lastmode_{poll_id}") != mode:  # switching modes starts the vote over
        for k in (pkey, ikey, vkey):
            st.session_state.pop(k, None)
        st.session_state[f"lastmode_{poll_id}"] = mode

    def send(votes: list[tuple[int, str, str]], author: str) -> None:
        st.session_state[nkey] = author
        storage.add_comments(poll_id, author, votes)
        for k in (pkey, ikey, vkey):
            st.session_state.pop(k, None)
        st.session_state[skey] = True
        st.rerun()

    if mode == "Pick one":
        choice = st.session_state.get(pkey)
        if choice is None:
            st.caption("Tap the one you'd buy.")
            # Same-size cards, rows centered: 2 → 2, 3 → 3, 4 → 2 + 2, 5 → 3 + 2.
            rows = {4: [2, 2], 5: [3, 2]}.get(n, [n])
            start = 0
            for r, size in enumerate(rows):
                with st.container(key=f"pickrow_{r}", horizontal=True, horizontal_alignment="center", gap="small"):
                    for i in range(start, start + size):
                        product = products[i]
                        with st.container(key=f"pickcard_{i}"):
                            st.markdown(theme.mini_card(product, brief, i), unsafe_allow_html=True)
                            if st.button(f"Pick {compare.short_name(product, i)}", key=f"pickbtn_{poll_id}_{rnd}_{i}"):
                                st.session_state[pkey] = i
                                st.rerun()
                            if product.url:
                                st.markdown(f'<div class="c4m-cardlink"><a href="{esc(product.url)}" target="_blank">'
                                            'Open the product page</a></div>', unsafe_allow_html=True)
                start += size
            if st.button("None of these", key=f"pickbtn_{poll_id}_{rnd}_none", use_container_width=True):
                st.session_state[pkey] = -1
                st.rerun()
            return
        picked = compare.short_name(products[choice], choice) if choice >= 0 else "None of these"
        bg, fg = (LIME, INK) if choice >= 0 else (ORANGE, "#fff")
        st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}">'
                    f'<div style="font-size:.9rem;opacity:.8">Your pick</div><div class="big">{esc(picked)}</div></div>',
                    unsafe_allow_html=True)
        with st.form(f"why_pick_{rnd}"):
            author = st.text_input("Your name", value=st.session_state.get(nkey, ""))
            text = st.text_area("Why? (optional)", placeholder="e.g. Warmer, and it has a hood")
            if st.form_submit_button("Send", type="primary", use_container_width=True):
                votes = [(i, "support" if i == choice else "against",
                          text if choice in (i, -1) else "") for i in range(n)]
                send(votes, author)
        if st.button("Change my pick"):
            st.session_state.pop(pkey)
            st.rerun()
        return

    # Swipe: one card per product, straight to the next; name and reason once at the end.
    votes = st.session_state.setdefault(vkey, [])
    i = len(votes)
    if i < n:
        st.caption(f"{i + 1} of {n}")
        new_vote = swipe_card(card_data(brief, products[i]), key=f"swipe_{poll_id}_{rnd}_{i}")
        if new_vote:
            votes.append((i, new_vote, ""))
            st.rerun()
        if products[i].url:
            st.caption(f"[Open the product page]({products[i].url})")
        return
    rows = "".join(f'<div class="c4m-voterow"><span>{esc(compare.short_name(products[j], j))}</span>'
                   f'<span class="v"><i style="background:{VOTE_STYLE[v][0]}"></i>{esc(VOTE_STYLE[v][2][2:])}</span></div>'
                   for j, v, _ in votes)
    st.markdown(f'<div class="c4m-votesum"><div class="c4m-said" style="margin-top:0">Your votes</div>{rows}</div>',
                unsafe_allow_html=True)
    with st.form(f"why_swipe_{rnd}"):
        author = st.text_input("Your name", value=st.session_state.get(nkey, ""))
        text = st.text_area("Why? (optional)", placeholder="e.g. The first one looks warmer, the others are over budget")
        if st.form_submit_button("Send", type="primary", use_container_width=True):
            send([(j, v, text) for j, v, _ in votes], author)
    if st.button("Start over"):
        votes.clear()
        st.rerun()


# ---------------------------------------------------------------- shopper: result
def votes_bar_html(counts: dict) -> str:
    total = sum(counts.values()) or 1
    segs = "".join(f'<div style="width:{100 * counts.get(k, 0) / total}%;background:{VOTE_STYLE[k][0]}"></div>'
                   for k in ("support", "not_sure", "against"))
    return (f'<div class="c4m-votebox"><div class="c4m-votes">{segs}</div>'
            f'<div style="font-size:.85rem;color:#6B6B78">♥ {counts.get("support", 0)} buy it · '
            f'? {counts.get("not_sure", 0)} not sure · ✕ {counts.get("against", 0)} not now</div></div>')


def result_view(poll_id: str) -> None:
    loaded = storage.load_products(poll_id)
    if not loaded:
        st.error("Poll not found.")
        return
    brief, products, comments = loaded
    ai_settings.render()
    st.markdown('<div class="c4m-hero" style="font-size:2rem">Your decision</div>', unsafe_allow_html=True)
    if len(products) > 1:
        result_multi_view(poll_id, brief, products, comments)
        return
    product = products[0]
    theme.product_strip(product)
    st.caption(f"{len(comments)} friend response{'s' if len(comments) != 1 else ''}")

    rkey = f"result_{poll_id}_{decision_cache_key(brief, products, comments)}"
    if rkey not in st.session_state:
        if not st.button("Analyze", type="primary", use_container_width=True):
            st.code(f"{base_url()}?poll={poll_id}", language=None)
            st.caption("Friend link above. Analyze once a few friends have voted.")
            return
        with st.spinner("Checking the page against your must-haves…"):
            st.session_state[rkey] = run_decision(brief, product, comments, cache=st.session_state.setdefault("decision_stages", {}))
        st.rerun()  # redraw without the Analyze button
    result_detail(brief, product, comments, rkey)


def result_multi_view(poll_id: str, brief: Brief, products: list, comments: list) -> None:
    """2-3 products: a comparison on top, then one tab per product with the usual result."""
    n = len(products)
    per = [[c for c in comments if c.product_index == i] for i in range(n)]
    friends = len(per[0])
    st.caption(f"{n} products · {friends} friend response{'s' if friends != 1 else ''}")
    rkey = f"result_{poll_id}_{decision_cache_key(brief, products, comments)}"
    keys = [f"{rkey}_{i}" for i in range(n)]
    if keys[0] not in st.session_state:
        for product in products:
            theme.product_strip(product)
        if not st.button("Analyze", type="primary", use_container_width=True):
            st.code(f"{base_url()}?poll={poll_id}", language=None)
            st.caption("Friend link above. Analyze once a few friends have voted.")
            return
        with st.spinner("Checking each product against your must-haves…"):
            for i, product in enumerate(products):
                st.session_state[keys[i]] = run_decision(brief, product, per[i], cache=st.session_state.setdefault("decision_stages", {}))
        st.rerun()
    results = [st.session_state[k] for k in keys]

    best = compare.ranking(results)[0]
    fits = not compare.ruled_out(results[best])
    bg, fg = (LIME, INK) if fits else (ORANGE, "#fff")
    st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}">'
                f'<div style="font-size:.9rem;opacity:.8">{"Best fit" if fits else "None fits yet"}</div>'
                f'<div class="big">{esc(compare.short_name(products[best], best) if fits else "Keep looking")}</div>'
                f'<div class="c4m-headline">{esc(compare.best_fit(products, results))}</div></div>',
                unsafe_allow_html=True)
    rows = []
    for i in compare.ranking(results):
        r = results[i]
        label = theme.OUTCOME_STYLE[r.outcome][2]
        out = ' <span class="c4m-tag">Ruled out</span>' if compare.ruled_out(r) else ""
        total = sum(r.vote_counts.values())
        rows.append(f'<tr><td><b>{esc(compare.short_name(products[i], i))}</b>{out}</td><td>{esc(label)}</td>'
                    f'<td>{compare.met(r)}/{len(r.checks)} met</td>'
                    f'<td>♥ {r.vote_counts.get("support", 0)} of {total}</td></tr>')
    st.markdown('<table class="c4m-compare"><tr><th>Product</th><th>Verdict</th><th>Must-haves</th>'
                f'<th>Friends</th></tr>{"".join(rows)}</table>', unsafe_allow_html=True)

    tabs = st.tabs([f"{i + 1}. {compare.short_name(p, i, 24)}" for i, p in enumerate(products)])
    for i, tab in enumerate(tabs):
        with tab:
            theme.product_strip(products[i])
            result_detail(brief, products[i], per[i], keys[i])


def result_detail(brief: Brief, product, comments: list, rkey: str) -> None:
    """The single-product result: outcome card, must-have cards, questions, taste comments."""
    result = st.session_state[rkey]
    bg, fg, label, tagline = theme.OUTCOME_STYLE[result.outcome]
    budget = (f'<div style="margin-top:.5rem;opacity:.85">{esc(result.budget_note)}</div>'
              if result.budget_note else "")
    st.markdown(f'<div class="c4m-outcome" style="background:{bg};color:{fg}"><div class="big">{label}</div>'
                f'<div class="c4m-headline">{esc(result_headline.headline(result))}</div>'
                f'{votes_bar_html(result.vote_counts)}'
                f'<div style="margin-top:1rem;opacity:.9">{esc(result.explanation)}</div>{budget}</div>',
                unsafe_allow_html=True)
    vote_only_note.show(comments)

    st.markdown("### Your must-haves")
    by_id = {c.id: c for c in comments}
    cards = []
    for m in brief.must_haves:
        check = next(c for c in result.checks if c.must_have_id == m.id)
        color, icon, clabel = theme.STATUS_STYLE[check.status]
        inner = (f'<div class="c4m-status" style="color:{color}"><span style="background:{color}">{icon}</span>'
                 f'{clabel}</div><h4>{esc(m.text)}</h4>')
        if check.evidence:
            where = "In your screenshot" if product.source == "screenshot" else "On the page"
            inner += f'<div class="c4m-quote">{where}: “{esc(check.evidence)}”</div>'
        elif check.note:
            inner += f'<div class="c4m-quote">{esc(check.note)}</div>'
        said = []
        for link in result.comment_links:
            if link.must_have_id == m.id:
                c = by_id[link.comment_id]
                said.append(f'<div class="c4m-comment">{STANCE_ICON[link.stance]} <b>{esc(c.author)}</b>: '
                            f'{esc(c.text)}</div>')
        if said:
            inner += '<div class="c4m-said">Friends said</div>' + "".join(said)
        cards.append(f'<div class="c4m-card" style="border-left-color:{color}">{inner}</div>')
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


def valid_email(text: str) -> bool:
    address = text.strip()
    return "@" in address and "." in address.rsplit("@", 1)[-1]


def login_view() -> None:
    logo_path = Path(__file__).resolve().parent / "choose4me-logo.png"
    logo_data = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    st.markdown('''<style>
    .st-key-card_login {max-width:480px;margin:0 auto;}
    .login-brand {display:flex;align-items:center;justify-content:flex-start;gap:14px;margin:0 0 20px;}
    .login-brand img {width:72px;height:auto;border-radius:15px;}
    .login-title {font-size:2.7rem;font-weight:800;line-height:1.05;letter-spacing:-.055em;margin:12px 0;}
    .login-note {color:#6B6B78;font-size:.95rem;line-height:1.6;margin-bottom:24px;}
    </style>''', unsafe_allow_html=True)
    with st.container(key="card_login"):
        st.markdown(f'<div class="login-brand"><img src="data:image/png;base64,{logo_data}" alt="Choose4Me"><span class="c4m-pill" style="background:#CDB4F6;border:0;margin:0">A little clarity, together.</span></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="login-title">Good choices<br>start here.</div>'
                    '<div class="login-note">Your friends\' take, checked against what you actually need.</div>',
                    unsafe_allow_html=True)
        log_in, sign_up = st.tabs(["Log in", "Sign up"])
        with log_in:
            st.subheader("Welcome back")
            with st.form("login_preview", border=False):
                email = st.text_input("Email address", placeholder="you@example.com")
                st.text_input("Password", type="password", placeholder="Any password works in the preview")
                submitted = st.form_submit_button("Log in →", type="primary", use_container_width=True)
            if submitted:
                if not valid_email(email):
                    st.error("Enter an email address to try the preview, or continue as a guest.")
                else:
                    st.session_state["demo_user"] = email.strip().split("@", 1)[0]
                    st.rerun()
        with sign_up:
            st.subheader("Create your account")
            with st.form("signup_preview", border=False):
                name = st.text_input("Your name", placeholder="Friends will see it")
                new_email = st.text_input("Email address", placeholder="you@example.com", key="signup_email")
                st.text_input("Password", type="password", placeholder="Any password works in the preview",
                              key="signup_password")
                created = st.form_submit_button("Sign up →", type="primary", use_container_width=True)
            if created:
                if not name.strip() or not valid_email(new_email):
                    st.error("Enter your name and an email address, or continue as a guest.")
                else:
                    st.session_state["demo_user"] = name.strip()
                    st.rerun()
        st.caption("Just looking around?")
        if st.button("Continue as a guest", use_container_width=True):
            st.session_state["demo_user"] = "Guest"
            st.rerun()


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
        user = st.session_state["demo_user"]
        greeting.caption("Hi, Guest · Demo session" if user == "Guest" else f"Hi, {user}")
        if logout.button("Log out", use_container_width=True):
            st.session_state.pop("demo_user", None)
            st.session_state.pop("created_poll", None)
            st.session_state.pop("pending_poll", None)
            st.rerun()
        shopper_view()
