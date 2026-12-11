"""Focused questions for must-haves the page does not state (Ciro's feedback:
"A must-have that is not stated leads to a focused question to the user, or to
'check this before buying'.")

A not_stated must-have is one of two kinds:
  - "product": a fact the page should state (e.g. "warm below freezing")
               -> stays in "Check before buying".
  - "user":    depends on the shopper's own situation (e.g. "fits my laptop")
               -> the results page asks ONE specific question with an input box;
                  after the shopper answers, that must-have is checked again.

This module is self-contained: it does not change check_musthaves.py or decide.py.
With an API key the model sorts the kinds and writes the questions. Without one
(LLM_MODE=mock) a simple rule does it: a must-have that says "my ..." is about the shopper.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from . import llm
from .decide import decide
from .evidence import quote_in_text
from .schemas import Brief, DecisionResult, MustHave, MustHaveCheck, Product, BUDGET_ID

PROMPT_VERSION = "clarify-v0.1"

CLASSIFY_SYSTEM = """A product page does not state whether a product meets some of a shopper's must-haves.
For EACH must-have, decide its kind:
- "user": answering needs a fact about the shopper (size of their laptop, their measurements,
  a device or item they already own, where they will use it).
- "product": a fact the product page should state (material, rating, what is in the box...).
Then write ONE short, specific question:
- for "user": a question to the shopper (e.g. "How big is your laptop, in inches?")
- for "product": what to check or ask the store (e.g. "Ask the store for a temperature rating.")
Return JSON: {"items": [{"must_have_id": str, "kind": "user"|"product", "question": str}]}"""

RECHECK_SYSTEM = """A shopper's must-have depends on their own situation. They answered a question about it.
Using their answer and the product page, decide:
- "met" / "not_met": the page gives the fact needed and, with the answer, it clearly fits / does not fit.
  Copy the supporting sentence EXACTLY from the page as evidence.
- "not_stated": the page does not give the fact needed to compare. Evidence is null.
Do not use general knowledge about the product.
Return JSON: {"status": "met"|"not_met"|"not_stated", "evidence": str|null, "note": str}"""

RECHECK_USER = """MUST-HAVE: {must_have}
QUESTION WE ASKED: {question}
SHOPPER'S ANSWER: {answer}

PRODUCT PAGE TEXT:
\"\"\"
{page_text}
\"\"\""""

_MY = re.compile(r"\bmy\s+(?:own\s+|current\s+|existing\s+)?([a-z0-9][\w-]*)", re.I)


class FocusedQuestion(BaseModel):
    must_have_id: str
    kind: Literal["product", "user"] = "product"
    question: str = ""


# ---------------------------------------------------------------- sort + ask

def guess_kind(text: str) -> str:
    return "user" if _MY.search(text) else "product"


def default_question(text: str, kind: str) -> str:
    if kind == "product":
        return "Check this before buying."
    m = _MY.search(text)
    thing = m.group(1) if m else "situation"
    return f"Tell us about your {thing} (size, model or measurements), so we can check \"{text}\"."


def make_questions(brief: Brief, result: DecisionResult) -> list[FocusedQuestion]:
    """One FocusedQuestion per not_stated must-have."""
    open_ids = [c.must_have_id for c in result.checks if c.status == "not_stated" and c.must_have_id != BUDGET_ID]
    if not open_ids:
        return []
    text = {m.id: m.text for m in brief.must_haves}
    raw = llm.call_json(CLASSIFY_SYSTEM,
                        "MUST-HAVES NOT STATED ON THE PAGE:\n" + "\n".join(f"- {i}: {text[i]}" for i in open_ids),
                        task="classify_not_stated")
    proposed = {}
    if raw and isinstance(raw.get("items"), list):
        for item in raw["items"]:
            try:
                q = FocusedQuestion(**item)
                if q.question.strip():
                    proposed[q.must_have_id] = q
            except Exception:
                continue
    out = []
    for i in open_ids:
        if i in proposed:
            out.append(proposed[i])
        else:  # mock mode or model failure: simple rule
            kind = guess_kind(text[i])
            out.append(FocusedQuestion(must_have_id=i, kind=kind, question=default_question(text[i], kind)))
    return out


# ---------------------------------------------------------------- answer + re-check

def recheck(must_have: MustHave, question: str, answer: str, product: Product) -> MustHaveCheck:
    """Re-check one must-have with the shopper's answer. Evidence must still come from the page."""
    answer = answer.strip()
    raw = llm.call_json(RECHECK_SYSTEM,
                        RECHECK_USER.format(must_have=must_have.text, question=question, answer=answer,
                                            page_text=product.page_text[:30000]),
                        task="recheck_must_have")
    if raw and raw.get("status") in ("met", "not_met") and quote_in_text(raw.get("evidence"), product.page_text):
        return MustHaveCheck(must_have_id=must_have.id, status=raw["status"], evidence=raw["evidence"],
                             note=f"You said: {answer}. {raw.get('note', '')}".strip())
    # Mock mode, unclear answer, or a quote that is not on the page: still unknown.
    return MustHaveCheck(must_have_id=must_have.id, status="not_stated",
                         note=f"You said: {answer}. The page does not give enough detail to compare.")


def apply_answers(brief: Brief, product: Product, result: DecisionResult,
                  questions: list[FocusedQuestion], answers: dict[str, str]) -> DecisionResult:
    """Re-check the answered must-haves, then let the same rules decide again."""
    # The app reloads core/ on every rerun, so a result kept in session_state may be built from
    # an older copy of the classes; rebuilding it from plain data avoids a pydantic type error.
    result = DecisionResult(**result.model_dump())
    mh = {m.id: m for m in brief.must_haves}
    qtext = {q.must_have_id: q.question for q in questions}
    checks = [recheck(mh[c.must_have_id], qtext.get(c.must_have_id, ""), answers[c.must_have_id], product)
              if c.must_have_id in mh and answers.get(c.must_have_id, "").strip() else c
              for c in result.checks]
    return decide(brief, product, checks, result.comment_links, result.vote_counts, result.friend_feedback)


# ---------------------------------------------------------------- tidy the "Check before buying" list

def _generic_line(text: str) -> str:
    # exactly the sentence decide.py writes for a not_stated must-have
    return f"The page does not say whether it meets: \"{text}\". Check this before buying."


def tidy_questions(brief: Brief, result: DecisionResult, questions: list[FocusedQuestion],
                   answers: dict[str, str]) -> DecisionResult:
    """Rewrite result.questions:
    - a "user" must-have not answered yet: removed (it is asked in the box instead)
    - answered but still unknown: "you said X, check this before buying"
    - a "product" must-have with a specific question: that question replaces the generic one
    """
    text = {m.id: m.text for m in brief.must_haves}
    status = {c.must_have_id: c.status for c in result.checks}
    replace = {}
    for q in questions:
        line = _generic_line(text[q.must_have_id])
        if status.get(q.must_have_id) != "not_stated":
            continue
        if q.must_have_id in answers:
            replace[line] = (f"\"{text[q.must_have_id]}\": you said \"{answers[q.must_have_id]}\", but the page "
                             "does not give enough detail to compare. Check this before buying.")
        elif q.kind == "user":
            replace[line] = None
        elif q.question and q.question != "Check this before buying.":
            replace[line] = f"The page does not say whether it meets: \"{text[q.must_have_id]}\". {q.question}"
    new = [replace.get(x, x) for x in result.questions]
    return result.model_copy(update={"questions": [x for x in new if x]})
