"""Daily reference exchange rates, not actual checkout quotes."""
from datetime import datetime, timezone, date
from decimal import Decimal, InvalidOperation
from threading import Lock
import logging
import re

import requests
from . import llm

_cache = {}
_lock = Lock()
_ENDPOINT = "https://api.frankfurter.dev/v1/latest"


def exchange_rate(base: str, target: str):
    # Keep mock mode offline for reproducible tests.
    if llm.mode() == "mock":
        return None
    if not all(re.fullmatch(r"[A-Z]{3}", x) for x in (base, target)):
        return None
    today = datetime.now(timezone.utc).date()
    key = (today, base, target)
    with _lock:
        if key in _cache:
            return _cache[key]
        try:
            response = requests.get(_ENDPOINT, params={"base": base, "symbols": target}, timeout=5)
            logging.warning("Frankfurter FX: %s/%s HTTP=%s", base, target, response.status_code)
            response.raise_for_status()
            raw = response.json()
            if raw.get("base") != base:
                return None
            rate = Decimal(str(raw["rates"][target]))
            observed = date.fromisoformat(raw["date"])
            if not rate.is_finite() or rate <= 0 or not 0 <= (today - observed).days <= 7:
                return None
            source = f"{_ENDPOINT}?base={base}&symbols={target}"
            result = (rate, observed.isoformat(), source)
        except (requests.RequestException, ValueError, TypeError, KeyError, InvalidOperation, AttributeError) as exc:
            logging.warning("Frankfurter FX failed: %s", type(exc).__name__)
            return None
        if len(_cache) >= 128:
            _cache.clear()
        _cache[key] = result
        return result
