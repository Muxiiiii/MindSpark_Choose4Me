"""Turn a product link (or pasted text) into a Product.

Order: Open Graph + schema.org Product metadata first (deterministic), then the
visible page text. No model call here yet.

Many retailers block scripted requests. The UI therefore always offers
"paste the page text" as a fallback, and every fetched page is saved to
data/pages/ so runs are reproducible.

TODO (owner: input & fetching):
- price must match the selected variant and currency; if ambiguous, keep None
- screenshot fallback (vision model) after the checkpoint
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from .schemas import Product

PAGES_DIR = Path(__file__).resolve().parent.parent / "data" / "pages"
HEADERS = {"User-Agent": "Mozilla/5.0 (Choose4Me student project)"}


def fetch_html(url: str, timeout: int = 15) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def visible_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        tag.decompose()
    lines = [ln.strip() for ln in soup.get_text("\n").splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _json_ld_products(soup: BeautifulSoup) -> list[dict]:
    found = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            if isinstance(item, dict) and "Product" in str(item.get("@type", "")):
                found.append(item)
    return found


def parse_html(html: str, url: str | None = None) -> Product:
    soup = BeautifulSoup(html, "html.parser")
    og = {m.get("property"): m.get("content") for m in soup.find_all("meta") if m.get("property")}
    title = og.get("og:title") or (soup.title.string.strip() if soup.title and soup.title.string else None)
    image = og.get("og:image")
    price, currency = None, None

    products = _json_ld_products(soup)
    if products:
        p = products[0]
        title = p.get("name") or title
        offers = p.get("offers")
        offers = offers[0] if isinstance(offers, list) and offers else offers
        # Only trust a single, unambiguous offer price.
        if isinstance(offers, dict) and offers.get("price") is not None:
            try:
                price = float(offers["price"])
                currency = offers.get("priceCurrency")
            except (TypeError, ValueError):
                price = None

    text = visible_text(soup)
    return Product(url=url, title=title, price=price, currency=currency, image=image, page_text=text)


def save_snapshot(product: Product, raw: str, key: str | None = None) -> Product:
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    key = key or hashlib.sha1((product.url or raw).encode()).hexdigest()[:10]
    path = PAGES_DIR / f"{key}.json"
    path.write_text(product.model_copy(update={"snapshot_path": str(path.name)}).model_dump_json(indent=2), encoding="utf-8")
    return product.model_copy(update={"snapshot_path": path.name})


class BlockedPage(Exception):
    """The store returned a bot check / interstitial instead of the product page."""


BLOCK_MARKERS = ("captcha", "robot check", "continue shopping", "are you a human",
                 "access denied", "enable javascript", "unusual traffic")


def looks_blocked(product: Product) -> bool:
    text = product.page_text.lower()
    return len(text) < 400 or (len(text) < 3000 and any(m in text for m in BLOCK_MARKERS))


# Stores known to block scripted requests. We don't try to get around this; the user pastes the page instead.
KNOWN_BLOCKERS = {"amazon.": "Amazon", "walmart.": "Walmart", "target.com": "Target", "bestbuy.": "Best Buy"}


def known_blocker(url: str) -> str | None:
    from urllib.parse import urlparse

    host = urlparse(url if "://" in url else "https://" + url).netloc.lower()
    return next((name for key, name in KNOWN_BLOCKERS.items() if key in host), None)


def from_url(url: str) -> Product:
    html = fetch_html(url)
    product = parse_html(html, url).model_copy(update={"source": "page"})
    if looks_blocked(product):
        raise BlockedPage("This store blocks automatic reading.")
    return save_snapshot(product, html)


def from_text(text: str, title: str | None = None, price: float | None = None,
              currency: str | None = None, url: str | None = None, source: str = "pasted") -> Product:
    product = Product(url=url, title=title, price=price, currency=currency, page_text=text.strip(), source=source)
    return save_snapshot(product, text)
