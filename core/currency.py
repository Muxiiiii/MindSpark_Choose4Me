"""Indicative FX estimates from grounded Gemini results, not checkout quotes."""
from datetime import datetime, timezone, date
from decimal import Decimal, InvalidOperation
from threading import Lock

from . import llm

_cache = {}
_lock = Lock()


def exchange_rate(base: str, target: str):
    if llm.mode() != "gemini":
        return None
    today = datetime.now(timezone.utc).date()
    key = (today, base, target, llm.model_name())
    with _lock:
        if key in _cache:
            return _cache[key]
        raw = llm.grounded_exchange_rate(base, target)
        if not raw or raw.get("base") != base or raw.get("target") != target:
            return None
        try:
            rate = Decimal(str(raw["rate"]))
            observed = date.fromisoformat(raw["date"])
            if not rate.is_finite() or rate <= 0 or not 0 <= (today - observed).days <= 7:
                return None
            sources = raw["sources"]
            # Require grounded citations attached to a segment containing the rate.
            import re
            supported = []
            for source in sources:
                segment = source.get("segment", "")
                for token in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", segment):
                    if Decimal(token) == rate and source.get("uri", "").startswith("https://"):
                        supported.append(source)
                        break
            if not supported:
                return None
            result = (rate, observed.isoformat(), supported[0]["uri"])
        except (ValueError, TypeError, KeyError, InvalidOperation, AttributeError):
            return None
        if len(_cache) >= 128:
            _cache.clear()
        _cache[key] = result
        return result
