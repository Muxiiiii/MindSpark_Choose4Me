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


def create_poll(brief: Brief, product: Product) -> str:
    POLLS_DIR.mkdir(parents=True, exist_ok=True)
    poll_id = uuid.uuid4().hex[:8]
    _path(poll_id).write_text(json.dumps({
        "brief": brief.model_dump(), "product": product.model_dump(), "comments": [],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return poll_id


def load_poll(poll_id: str) -> tuple[Brief, Product, list[Comment]] | None:
    p = _path(poll_id)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    return (Brief(**data["brief"]), Product(**data["product"]),
            [Comment(**c) for c in data["comments"]])


def add_comment(poll_id: str, author: str, vote: str, text: str) -> None:
    p = _path(poll_id)
    data = json.loads(p.read_text(encoding="utf-8"))
    cid = f"c{len(data['comments']) + 1}"
    data["comments"].append(Comment(id=cid, author=author or "friend", vote=vote, text=text).model_dump())
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
