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


def _visual_allowed(text: str) -> bool:
    # Conservative: only standalone, subjective style or clearly visible color terms.
    return bool(re.fullmatch(r"(?:(?:very|simple|minimalist|classic|casual|formal|elegant|chic|stylish|sporty|dressy|cute|modern|vintage|professional|black|white|red|blue|green|pink|purple|brown|beige|grey|gray|yellow|orange|navy)(?:[ -]+|$))+", text.strip().lower()))


def check_must_haves(brief: Brief, product: Product) -> list[MustHaveCheck]:
    raw = llm.call_json(
        prompts.MUST_HAVE_SYSTEM + """\nWhen visual observations are supplied, subjective style, color, silhouette and visible occasion fit may be assessed using basis="visual", with evidence=null and a specific note explaining the visible features. Never infer hidden material, comfort, performance, price or factual specifications from appearance. For factual requirements use basis="text" and exact evidence. If unsure use not_stated.""",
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
