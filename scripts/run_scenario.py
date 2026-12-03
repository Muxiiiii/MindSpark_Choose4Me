"""Run the decision pipeline on a saved scenario file, without the UI.

    python scripts/run_scenario.py data/scenarios/s01_winter_jacket.json

Eval scripts should call core.pipeline.run_decision the same way.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import llm  # noqa: E402
from core.pipeline import run_decision  # noqa: E402
from core.schemas import Brief, Comment, Product  # noqa: E402


def main(path: str) -> None:
    s = json.loads(Path(path).read_text(encoding="utf-8"))
    brief = Brief(**s["brief"])
    product = Product(**s["product"])
    comments = [Comment(**c) for c in s.get("comments", [])]

    result = run_decision(brief, product, comments)
    print(f"[LLM mode: {llm.mode()}]")
    print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/scenarios/s01_winter_jacket.json")
