"""One function that runs the whole decision path. Used by the app, the CLI and eval."""
from __future__ import annotations

from .check_musthaves import check_must_haves
from .decide import decide
from .feedback import link_comments, vote_counts
from .schemas import Brief, Comment, DecisionResult, Product


def run_decision(brief: Brief, product: Product, comments: list[Comment]) -> DecisionResult:
    checks = check_must_haves(brief, product)
    links = link_comments(brief, comments)
    return decide(brief, product, checks, links, vote_counts(comments))
