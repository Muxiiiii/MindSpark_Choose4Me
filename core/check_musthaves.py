"""Must-have check: the core of decision support.

For each must-have in the brief -> met / not_met / not_stated, with an exact
quote from the page. The model proposes; code verifies the quote appears on
the page. A failed quote is downgraded to not_stated.

TODO (owner: must-have check):
- handle numeric must-haves (e.g. "under 2 lbs") against extracted specs
- add a second pass for long pages (chunking)
"""
from __future__ import annotations

import re

from . import llm, prompts
from .evidence import quote_in_text
from .schemas import Brief, MustHaveCheck, Product

MAX_PAGE_CHARS = 30000  # pasted store pages are long; gpt-4o-mini handles this cheaply


def _format_must_haves(brief: Brief) -> str:
    return "\n".join(f"- {m.id}: {m.text}" for m in brief.must_haves)


def _observable_feature(text: str) -> bool:
    text = re.sub(r"[\s-]+", " ", text.strip().lower()).rstrip(".?!")
    return bool(re.fullmatch(
        r"(?:(?:has|have|with|must have|must include) (?:a |an |the )?)?"
        r"(?:hood|hooded|long sleeves?|short sleeves?|sleeveless|visible pockets?|pockets?|"
        r"front pockets?|zipper|zip closure|zip front|button closure|buttons?|"
        r"crew neck|v neck|round neck|collar|collared)", text))


# A controlled vocabulary for appearance and styling context, not product performance.
# Every word must be covered; a style word cannot authorize a hidden specification.
_STYLE = set("""simple minimalist minimal classic timeless casual formal elegant chic
stylish sporty dressy cute modern vintage professional sophisticated refined polished
smart relaxed understated fashionable trendy retro preppy sleek feminine masculine
neutral monochrome colorful colourful black white red blue green pink purple brown
beige grey gray yellow orange navy cream burgundy pastel tailored dressy aesthetic
business office corporate work workplace everyday evening weekend party wedding
dinner date street streetwear formalwear workwear outfits outfit look looks style
styles styling appearance design silhouette attire wear clothing clothes fashion
occasion occasions color colour colors colours tone tones palette""".split())
_STYLE_CONTEXT = set("""business office corporate work workplace everyday evening weekend
party wedding dinner date street formalwear workwear occasion occasions outfits outfit
attire wear clothing clothes""".split())
_STYLE_FILLER = set("""a an the very fairly quite more less slightly rather somewhat
has have having with without must should be is that which and or but not too
for suitable appropriate ideal fits fit matching matches match goes go well
to in on of my your this can could worn wearing paired pair versatile enough
like looking look looks able I would want need""".lower().split())
_STYLE_SIGNAL = _STYLE - _STYLE_CONTEXT - set("style styles styling appearance design silhouette look looks fashion color colour colors colours tone tones palette aesthetic".split())


def _visual_allowed(text: str) -> bool:
    if _observable_feature(text):
        return True
    words = re.sub(r"[-–—]", " ", text.lower()).strip().rstrip(".?!")
    if not re.fullmatch(r"[a-z\s,]+", words):
        return False
    tokens = set(re.findall(r"[a-z]+", words))
    if not tokens or not tokens <= (_STYLE | _STYLE_FILLER):
        return False
    return bool(tokens & _STYLE_SIGNAL or tokens & _STYLE_CONTEXT)


def check_must_haves(brief: Brief, product: Product) -> list[MustHaveCheck]:
    raw = llm.call_json(
        prompts.MUST_HAVE_SYSTEM + """\nWhen visual observations are supplied, subjective style, color, visual suitability for dress codes or occasions (including complete natural-language descriptions such as an elegant style suitable for business casual outfits), and directly observable physical features (e.g. a clearly visible hood, sleeves, pockets, buttons or zipper) may be assessed using basis="visual", evidence=null and a specific note grounded in the observations. For style or visual occasion fit, actively evaluate the visual observations even when the page never mentions the requested style. A tailored silhouette and restrained design may support a business casual assessment; describe the actual observed features, not just the requested words. A visible hood supports Has a hood, even if the text does not mention it. For mixed requirements containing any non-observable condition, do not mark the whole requirement met on visual evidence alone. Do not infer absence from an obscured or incomplete view. Adjustable or detachable features, hidden material, washability, comfort, waterproofing, performance, price and other non-observable specifications require basis="text" and exact evidence. Prefer explicit relevant text over visual impressions. If unsure use not_stated.""",
        prompts.MUST_HAVE_USER.format(
            must_haves=_format_must_haves(brief),
            page_text=product.page_text[:MAX_PAGE_CHARS],
        )
        + "\n\nVISUAL OBSERVATIONS:\n" + product.visual_description + "\nINTENDED USE:\n" + brief.intended_use,
        task="check_must_haves",
    )
    proposed = {}
    if raw and isinstance(raw.get("checks"), list):
        for item in raw["checks"]:
            try:
                c = MustHaveCheck(**item)
                proposed[c.must_have_id] = c
            except Exception:
                continue

    results = []
    for m in brief.must_haves:
        c = proposed.get(m.id)
        if c is None:
            results.append(MustHaveCheck(must_have_id=m.id, status="not_stated",
                                         note="The available information does not confirm this requirement."))
            continue
        if c.basis == "visual" and _visual_allowed(m.text) and product.visual_description and c.note.strip():
            if _observable_feature(m.text) and c.status == "not_met":
                # A missing feature may simply be out of view; require text for rejection.
                c = c.model_copy(update={"status": "not_stated", "note": "The available views do not confirm this feature."})
            results.append(c.model_copy(update={"evidence": None}))
            continue
        if c.basis == "visual":
            c = c.model_copy(update={"basis": "text", "status": "not_stated", "evidence": None, "note": "The available information does not confirm this requirement."})
        if c.status in ("met", "not_met") and not quote_in_text(c.evidence, product.page_text):
            results.append(MustHaveCheck(
                must_have_id=m.id, status="not_stated", evidence=None,
                note="The available information does not confirm this requirement.",
            ))
            continue
        if c.status == "not_stated":
            c = c.model_copy(update={"evidence": None})
        results.append(c)
    return results
