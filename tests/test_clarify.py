"""Focused questions for not-stated must-haves. No API key needed:

    LLM_MODE=mock pytest -q tests/test_clarify.py
"""
import os

os.environ["LLM_MODE"] = "mock"

from core import clarify  # noqa: E402
from core.decide import decide  # noqa: E402
from core.schemas import Brief, MustHave, MustHaveCheck, Product  # noqa: E402

PAGE = "Laptop sleeve backpack. Padded sleeve fits laptops up to 15 inches. Water-repellent fabric."
BRIEF = Brief(intended_use="carry my laptop to class", must_haves=[
    MustHave(id="m1", text="Fits my laptop"),
    MustHave(id="m2", text="Fully waterproof"),
])
PRODUCT = Product(page_text=PAGE)


def _result():
    checks = [MustHaveCheck(must_have_id="m1", status="not_stated"),
              MustHaveCheck(must_have_id="m2", status="not_stated")]
    return decide(BRIEF, PRODUCT, checks, [], {"support": 0, "against": 0, "not_sure": 0})


def test_mock_rule_sorts_user_and_product():
    qs = {q.must_have_id: q for q in clarify.make_questions(BRIEF, _result())}
    assert qs["m1"].kind == "user" and "laptop" in qs["m1"].question
    assert qs["m2"].kind == "product"


def test_user_question_leaves_check_before_buying_list():
    r = _result()
    qs = clarify.make_questions(BRIEF, r)
    tidy = clarify.tidy_questions(BRIEF, r, qs, answers={})
    assert not any("Fits my laptop" in q for q in tidy.questions)   # asked in the box instead
    assert any("Fully waterproof" in q for q in tidy.questions)     # still "check before buying"


def test_answer_in_mock_mode_stays_unknown_but_is_recorded():
    r = _result()
    qs = clarify.make_questions(BRIEF, r)
    new = clarify.apply_answers(BRIEF, PRODUCT, r, qs, {"m1": "16 inch MacBook Pro"})
    m1 = next(c for c in new.checks if c.must_have_id == "m1")
    assert m1.status == "not_stated" and "16 inch" in m1.note
    assert new.outcome == "check_first"
    tidy = clarify.tidy_questions(BRIEF, new, qs, {"m1": "16 inch MacBook Pro"})
    assert any("you said" in q for q in tidy.questions)


def test_answer_with_model_uses_verified_quote(monkeypatch):
    fake = {"status": "not_met", "evidence": "fits laptops up to 15 inches", "note": "16 > 15"}
    monkeypatch.setattr(clarify.llm, "call_json", lambda *a, **k: fake)
    c = clarify.recheck(BRIEF.must_haves[0], "How big is your laptop?", "16 inch", PRODUCT)
    assert c.status == "not_met" and c.evidence


def test_answer_with_invented_quote_is_rejected(monkeypatch):
    fake = {"status": "met", "evidence": "fits all 16 inch laptops", "note": ""}
    monkeypatch.setattr(clarify.llm, "call_json", lambda *a, **k: fake)
    c = clarify.recheck(BRIEF.must_haves[0], "How big is your laptop?", "16 inch", PRODUCT)
    assert c.status == "not_stated"


def test_model_kind_and_question_are_used(monkeypatch):
    fake = {"items": [{"must_have_id": "m1", "kind": "user", "question": "How big is your laptop, in inches?"},
                      {"must_have_id": "m2", "kind": "product", "question": "Ask if the seams are taped."}]}
    monkeypatch.setattr(clarify.llm, "call_json", lambda *a, **k: fake)
    r = _result()
    qs = clarify.make_questions(BRIEF, r)
    assert qs[0].question.startswith("How big")
    tidy = clarify.tidy_questions(BRIEF, r, qs, {})
    assert any("seams are taped" in q for q in tidy.questions)
