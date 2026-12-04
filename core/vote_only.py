"""Friends who only voted, without writing a reason.

A bare vote ("buy it" / "not now" / "not sure") is counted in the vote bar, but it cannot be
summarized and it says nothing about a specific must-have (Ciro: thumbs-up style feedback is
not really summarizable). So:
  - the results page says how many friends only voted;
  - only comments with a written reason can be linked to a must-have.
    (feedback.link_comments already guarantees this: a link needs an excerpt found in the
    comment text, and an empty comment has none. tests/test_vote_only.py checks it.)
"""
from __future__ import annotations

from .schemas import Comment


def has_reason(c: Comment) -> bool:
    return bool((c.text or "").strip())


def vote_only(comments: list[Comment]) -> list[Comment]:
    return [c for c in comments if not has_reason(c)]


def note(comments: list[Comment]) -> str:
    """One line for the results page, or "" when everyone wrote a reason."""
    n = len(vote_only(comments))
    if n == 0:
        return ""
    who = "1 friend" if n == 1 else f"{n} friends"
    return (f"{who} only voted, without writing a reason. Their votes are counted above, "
            "but they are not used to check your must-haves.")
