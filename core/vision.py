"""Screenshots -> page text, for stores that don't let apps read their pages (e.g. Amazon).

The vision model only transcribes; every later step (summary, must-have check) works on
the transcription exactly as it would on a fetched page. Limitation: evidence quotes are
checked against the transcription, not the original page, so a transcription error can
pass the check. Product.source = "screenshot" records this.
"""
from __future__ import annotations

import base64
import io

from . import llm, prompts


def to_data_url(image_bytes: bytes, max_side: int = 1600, quality: int = 85) -> str:
    """Resize (keeping text readable) and encode as a JPEG data URL."""
    from PIL import Image

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img.thumbnail((max_side, max_side * 3))  # tall full-page screenshots keep their width
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def transcribe(image_urls: list[str]) -> str | None:
    """Return the visible text of the screenshots, or None (mock mode / failure)."""
    if not image_urls:
        return None
    raw = llm.call_json(prompts.TRANSCRIBE_SYSTEM,
                        f"Transcribe these {len(image_urls)} screenshot(s) of one product page.",
                        task="transcribe", images=image_urls)
    text = (raw or {}).get("text")
    return text.strip() if isinstance(text, str) and text.strip() else None
