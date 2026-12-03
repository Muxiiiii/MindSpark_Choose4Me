"""The only file that talks to a model provider.

Two modes, set by LLM_MODE in .env:
  - "openai": calls the OpenAI API (needs OPENAI_API_KEY)
  - "mock":   no API calls; callers fall back to safe defaults. Lets anyone run
              the app and the tests without a key.

Every call is logged to data/logs/llm_calls.jsonl with token usage, so we can
report cost per decision later.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "logs" / "llm_calls.jsonl"


def mode() -> str:
    m = os.getenv("LLM_MODE", "").strip().lower()
    if m in {"openai", "mock"}:
        return m
    return "openai" if os.getenv("OPENAI_API_KEY") else "mock"


def model_name() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-4o-mini")


def _log(record: dict) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def call_json(system: str, user: str, task: str, retries: int = 1,
              images: list[str] | None = None) -> dict | None:
    """Ask the model for a JSON object. Returns None in mock mode or on failure.

    `images` are data: URLs (or https URLs) sent with the user message; needs a vision model.
    Callers MUST handle None (fall back to 'not_stated' / 'taste' etc.).
    """
    if mode() == "mock":
        return None

    from openai import OpenAI

    client = OpenAI()
    user_content = user
    if images:
        user_content = [{"type": "text", "text": user}] + [
            {"type": "image_url", "image_url": {"url": url, "detail": "high"}} for url in images]
    for attempt in range(retries + 1):
        t0 = time.time()
        try:
            resp = client.chat.completions.create(
                model=model_name(),
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
            )
            content = resp.choices[0].message.content or "{}"
            usage = resp.usage
            _log({
                "task": task, "model": model_name(), "attempt": attempt,
                "latency_s": round(time.time() - t0, 2),
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
            })
            return json.loads(content)
        except Exception as e:  # network error, bad JSON, rate limit...
            _log({"task": task, "model": model_name(), "attempt": attempt, "error": repr(e)})
    return None
