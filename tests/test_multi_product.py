"""Multi-product polls: storage keeps old polls working, and the comparison picks the best fit.

    LLM_MODE=mock pytest -q tests/test_multi_product.py
"""
import json

from core import compare, storage
from core.schemas import Brief, DecisionResult, MustHave, MustHaveCheck, Product

BRIEF = Brief(intended_use="x", must_haves=[MustHave(id="m1", text="warm"), MustHave(id="m2", text="hood")])


def product(title):
    return Product(title=title, page_text=title)


def result(outcome, statuses, support=0, against=0):
    checks = [MustHaveCheck(must_have_id=f"m{i + 1}", status=s) for i, s in enumerate(statuses)]
    return DecisionResult(outcome=outcome, checks=checks, comment_links=[],
                          vote_counts={"support": support, "against": against, "not_sure": 0})


def test_poll_with_three_products_and_votes(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "POLLS_DIR", tmp_path)
    pid = storage.create_poll(BRIEF, [product("A"), product("B"), product("C")])
    storage.add_comments(pid, "Amy", [(0, "against", ""), (1, "support", "warmer"), (2, "against", "")])
    brief, products, comments = storage.load_products(pid)
    assert [p.title for p in products] == ["A", "B", "C"]
    assert [(c.product_index, c.vote, c.text) for c in comments] == [
        (0, "against", ""), (1, "support", "warmer"), (2, "against", "")]
    assert storage.load_poll(pid)[1].title == "A"


def test_old_single_product_poll_still_loads(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "POLLS_DIR", tmp_path)
    (tmp_path / "old.json").write_text(json.dumps({
        "brief": BRIEF.model_dump(), "product": product("Old").model_dump(),
        "comments": [{"id": "c1", "author": "Ben", "vote": "support", "text": ""}]}))
    brief, products, comments = storage.load_products("old")
    assert [p.title for p in products] == ["Old"]
    assert comments[0].product_index == 0


def test_ranking_outcome_then_must_haves_then_votes():
    results = [
        result("check_first", ["met", "not_stated"], support=5),
        result("buy", ["met", "met"], support=1),
        result("do_not_buy_now", ["not_met", "met"], support=9),
        result("check_first", ["met", "not_stated"], support=7),
    ]
    assert compare.ranking(results) == [1, 3, 0, 2]
    assert compare.ruled_out(results[2]) and not compare.ruled_out(results[0])


def test_best_fit_sentence():
    products = [product("Puffer A"), product("Parka B")]
    results = [result("check_first", ["met", "not_stated"], support=3, against=1),
               result("buy", ["met", "met"], support=2, against=2)]
    assert compare.best_fit(products, results) == (
        "It meets every must-have. 2 of 4 friends said buy it.")
    none = [result("do_not_buy_now", ["not_met", "met"]), result("do_not_buy_now", ["met", "not_met"])]
    assert compare.best_fit(products, none).startswith("None of them fits yet")
