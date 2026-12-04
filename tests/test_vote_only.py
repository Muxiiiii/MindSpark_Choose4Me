"""Vote-only friends: counted, shown as one line, never used as must-have evidence.

    LLM_MODE=mock pytest -q tests/test_vote_only.py
"""
import os

os.environ["LLM_MODE"] = "mock"

from core import feedback, vote_only  # noqa: E402
from core.schemas import Brief, Comment, MustHave  # noqa: E402

BRIEF = Brief(intended_use="x", must_haves=[MustHave(id="m1", text="warm below freezing")])
COMMENTS = [
    Comment(id="c1", vote="support", text=""),
    Comment(id="c2", vote="against", text="   "),
    Comment(id="c3", vote="against", text="Polyester padding won't be warm enough."),
]


def test_note_counts_vote_only_friends():
    assert vote_only.note(COMMENTS).startswith("2 friends only voted")
    assert vote_only.note(COMMENTS[:1]).startswith("1 friend only voted")
    assert vote_only.note(COMMENTS[2:]) == ""
    assert vote_only.note([]) == ""


def test_vote_only_comment_is_never_linked_to_a_must_have(monkeypatch):
    # even if the model links every comment to m1, the empty ones must end up as taste
    fake = {"links": [
        {"comment_id": "c1", "must_have_id": "m1", "stance": "supports", "excerpt": "warm"},
        {"comment_id": "c2", "must_have_id": "m1", "stance": "concern", "excerpt": "not warm"},
        {"comment_id": "c3", "must_have_id": "m1", "stance": "concern", "excerpt": "won't be warm enough"},
    ]}
    monkeypatch.setattr(feedback.llm, "call_json", lambda *a, **k: fake)
    links = {l.comment_id: l.must_have_id for l in feedback.link_comments(BRIEF, COMMENTS)}
    assert links == {"c1": None, "c2": None, "c3": "m1"}


def test_vote_only_still_counted_in_votes():
    assert feedback.vote_counts(COMMENTS) == {"support": 1, "against": 2, "not_sure": 0}
