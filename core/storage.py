"""Tiny file-based store for polls: data/polls/<poll_id>.json.

Good enough for a local demo. Swap for SQLite/Supabase later if we deploy.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from .schemas import Brief, Comment, Product

POLLS_DIR = Path(__file__).resolve().parent.parent / "data" / "polls"


def _path(poll_id: str) -> Path:
    return POLLS_DIR / f"{poll_id}.json"


def create_poll(brief: Brief, product: Product | list[Product]) -> str:
    """Save a poll. Pass one product, or a list of 2-3 for a "which should I choose?" poll."""
    products = product if isinstance(product, list) else [product]
    POLLS_DIR.mkdir(parents=True, exist_ok=True)
    poll_id = uuid.uuid4().hex[:8]
    _path(poll_id).write_text(json.dumps({
        "brief": brief.model_dump(), "product": products[0].model_dump(),
        "products": [p.model_dump() for p in products], "comments": [],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return poll_id


def load_poll(poll_id: str) -> tuple[Brief, Product, list[Comment]] | None:
    """Brief, the first product and all comments (single-product view)."""
    loaded = load_products(poll_id)
    if not loaded:
        return None
    brief, products, comments = loaded
    return brief, products[0], comments


def load_products(poll_id: str) -> tuple[Brief, list[Product], list[Comment]] | None:
    """Brief, every product (1-3) and all comments. Polls saved before multi-product have one."""
    p = _path(poll_id)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    products = [Product(**x) for x in data.get("products") or [data["product"]]]
    return Brief(**data["brief"]), products, [Comment(**c) for c in data["comments"]]


def add_comment(poll_id: str, author: str, vote: str, text: str, product_index: int = 0) -> None:
    add_comments(poll_id, author, [(product_index, vote, text)])


def add_comments(poll_id: str, author: str, votes: list[tuple[int, str, str]]) -> None:
    """Save one friend's votes in one write: a list of (product_index, vote, reason)."""
    p = _path(poll_id)
    data = json.loads(p.read_text(encoding="utf-8"))
    for product_index, vote, text in votes:
        cid = f"c{len(data['comments']) + 1}"
        data["comments"].append(Comment(id=cid, author=author or "friend", vote=vote, text=text,
                                        product_index=product_index).model_dump())
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
