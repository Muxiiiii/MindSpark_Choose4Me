"""Deterministic evidence checks.

The model is allowed to quote; code decides whether the quote is real.
A quote passes only if, after light normalisation, it appears verbatim in
the source text.
"""
from __future__ import annotations

import re
import unicodedata

_QUOTE_MAP = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", " ": " ",
})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_QUOTE_MAP).lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .,;:!\"'")


def quote_in_text(quote: str | None, source: str, min_len: int = 3) -> bool:
    """True if `quote` appears in `source` (normalised). Empty or tiny quotes fail."""
    if not quote:
        return False
    q = normalize(quote)
    if len(q) < min_len:
        return False
    return q in normalize(source)
