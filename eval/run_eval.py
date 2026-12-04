"""Eval for Choose4Me: labeler agreement, system run, and scoring against gold labels.

    python eval/run_eval.py agree            # compare the two labelers, write gold where they agree
    python eval/run_eval.py prompt s02_rain_jacket   # print the baseline prompts for ChatGPT
    python eval/run_eval.py run              # run Choose4Me on every scenario that has page_text
    python eval/run_eval.py score            # score Choose4Me and both baselines against gold

Files (see eval/README.md):
  data/scenarios/<sid>.json                  brief + saved page + comments
  eval/labels/<sid>.<labeler>.json           one file per labeler, made BEFORE any model run
  eval/labels/<sid>.gold.json                agreed labels (written by `agree`, or by hand after you settle)
  eval/baseline/link_only/<sid>.json         ChatGPT given the link only (parsed answer)
  eval/baseline/page_text/<sid>.json         ChatGPT given the saved page text (parsed answer)
  eval/results/system/<sid>.json             Choose4Me output (written by `run`)

Label / prediction file shape (same for labelers, baselines and the system):
  {"scenario_id": "s02_rain_jacket", "labeler": "name",
   "must_haves": {"m1": "met" | "not_met" | "not_stated", ...},
   "comments": {"c1": "m1" | null, ...},          # null = taste; optional for baselines
   "expected_outcome": "buy" | "do_not_buy_now" | "check_first"}
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SCEN = ROOT / "data" / "scenarios"
LABELS = ROOT / "eval" / "labels"
BASE = ROOT / "eval" / "baseline"
RES = ROOT / "eval" / "results"
LOG = ROOT / "data" / "logs" / "llm_calls.jsonl"

STATUSES = ("met", "not_met", "not_stated")
OUTCOMES = ("buy", "do_not_buy_now", "check_first")


def load(p: Path) -> dict:
    d = json.loads(p.read_text(encoding="utf-8"))
    # "taste" and null mean the same thing; accept both
    if isinstance(d.get("comments"), dict):
        d["comments"] = {k: (None if v in (None, "taste", "") else v) for k, v in d["comments"].items()}
    return d


def save(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def scenarios() -> dict[str, dict]:
    return {p.stem: load(p) for p in sorted(SCEN.glob("*.json"))}


def check_label(lab: dict, scen: dict, where: str) -> list[str]:
    """Catch typos before they become silent scoring errors."""
    errs = []
    mids = {m["id"] for m in scen["brief"]["must_haves"]}
    cids = {c["id"] for c in scen.get("comments", [])}
    for k, v in lab.get("must_haves", {}).items():
        if k not in mids:
            errs.append(f"{where}: unknown must-have {k}")
        if v not in STATUSES:
            errs.append(f"{where}: {k} has status {v!r}, expected one of {STATUSES}")
    for k, v in lab.get("comments", {}).items():
        if k not in cids:
            errs.append(f"{where}: unknown comment {k}")
        if v is not None and v not in mids:
            errs.append(f"{where}: comment {k} -> {v!r} is not a must-have id (use null for taste)")
    if lab.get("expected_outcome") not in OUTCOMES:
        errs.append(f"{where}: expected_outcome {lab.get('expected_outcome')!r} not in {OUTCOMES}")
    return errs


def kappa(pairs: list[tuple]) -> float | None:
    """Cohen's kappa for two raters over the same items."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def fmt(x: float | None) -> str:
    return "-" if x is None else f"{x:.2f}"


# ---------------------------------------------------------------- agree

def cmd_agree() -> None:
    scen = scenarios()
    pairs = {"must_haves": [], "comments": [], "outcome": []}
    lines = ["# Labeler agreement", ""]
    errors = []
    for sid, s in scen.items():
        files = sorted(p for p in LABELS.glob(f"{sid}.*.json") if not p.name.endswith(".gold.json"))
        if len(files) < 2:
            lines.append(f"- {sid}: only {len(files)} label file(s), need 2")
            continue
        a, b = load(files[0]), load(files[1])
        for f, lab in ((files[0], a), (files[1], b)):
            errors += check_label(lab, s, f.name)
        dis = []
        for part in ("must_haves", "comments"):
            for k in sorted(set(a.get(part, {})) | set(b.get(part, {}))):
                va, vb = a.get(part, {}).get(k), b.get(part, {}).get(k)
                pairs[part].append((va, vb))
                if va != vb:
                    dis.append(f"{k}: {a.get('labeler', files[0].stem)}={va} vs {b.get('labeler', files[1].stem)}={vb}")
        pairs["outcome"].append((a.get("expected_outcome"), b.get("expected_outcome")))
        if a.get("expected_outcome") != b.get("expected_outcome"):
            dis.append(f"outcome: {a.get('expected_outcome')} vs {b.get('expected_outcome')}")
        gold = LABELS / f"{sid}.gold.json"
        if dis:
            lines.append(f"- **{sid}**: {len(dis)} disagreement(s), settle and write {gold.name} by hand")
            lines += [f"    - {d}" for d in dis]
        else:
            lines.append(f"- {sid}: full agreement")
            if not gold.exists():
                save(gold, {**a, "labeler": "gold"})
    lines += ["", "| Part | Items | Agreement | Cohen's kappa |", "| --- | --- | --- | --- |"]
    for part, ps in pairs.items():
        agree = sum(x == y for x, y in ps) / len(ps) if ps else None
        lines.append(f"| {part} | {len(ps)} | {fmt(agree)} | {fmt(kappa(ps))} |")
    if errors:
        lines += ["", "## Label file problems", ""] + [f"- {e}" for e in errors]
    save_text(RES / "agreement.md", "\n".join(lines))


def save_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\n-> written to {p.relative_to(ROOT)}")


# ---------------------------------------------------------------- prompt

BASELINE_PROMPT = """I am deciding whether to buy this product. Here is my brief:
Use: {use}
Budget: {budget} {currency}
Must-haves:
{mh}

{product}

My friends commented:
{comments}

For each must-have, answer met, not_met or not_stated (not_stated = the product page does not say).
Then link each friend comment to the must-have it is about, or "taste" if it is only personal taste.
Then give one outcome: buy, do_not_buy_now, or check_first.
Answer in JSON: {{"must_haves": {{"m1": ...}}, "comments": {{"c1": "m1" or null}}, "outcome": ...}}"""


def cmd_prompt(sid: str) -> None:
    s = load(SCEN / f"{sid}.json")
    b = s["brief"]
    common = dict(
        use=b["intended_use"], budget=b.get("budget"), currency=b.get("currency", "USD"),
        mh="\n".join(f"- {m['id']}: {m['text']}" for m in b["must_haves"]),
        comments="\n".join(f"- {c['id']} ({c['vote']}): {c['text']}" for c in s.get("comments", [])) or "(no comments)",
    )
    url = s["product"].get("url") or "<URL MISSING>"
    print("===== 1. LINK ONLY (save answer to eval/baseline/link_only/) =====\n")
    print(BASELINE_PROMPT.format(product=f"Product link: {url}", **common))
    print("\n===== 2. SAVED PAGE TEXT (save answer to eval/baseline/page_text/) =====\n")
    print(BASELINE_PROMPT.format(product=f'Product page text:\n"""\n{s["product"]["page_text"]}\n"""', **common))


# ---------------------------------------------------------------- run

def _log_lines() -> list[dict]:
    if not LOG.exists():
        return []
    return [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()]


def cmd_run() -> None:
    from core import llm
    from core.pipeline import run_decision
    from core.schemas import Brief, Comment, Product

    if llm.mode() == "mock":
        print("LLM_MODE is mock: results would all be not_stated. Set LLM_MODE=openai to run the eval.")
        return
    for sid, s in scenarios().items():
        if not s["product"].get("page_text", "").strip():
            print(f"skip {sid}: no page_text yet")
            continue
        before = len(_log_lines())
        r = run_decision(Brief(**s["brief"]), Product(**s["product"]),
                         [Comment(**c) for c in s.get("comments", [])])
        new = _log_lines()[before:]
        save(RES / "system" / f"{sid}.json", {
            "scenario_id": sid, "labeler": "choose4me",
            "must_haves": {c.must_have_id: c.status for c in r.checks},
            "comments": {l.comment_id: l.must_have_id for l in r.comment_links},
            "expected_outcome": r.outcome,
            "model": llm.model_name(),
            "prompt_tokens": sum(x.get("prompt_tokens") or 0 for x in new),
            "completion_tokens": sum(x.get("completion_tokens") or 0 for x in new),
            "raw": r.model_dump(),
        })
        print(f"ran {sid}: {r.outcome}")


# ---------------------------------------------------------------- score

def _pred_outcome(p: dict) -> str | None:
    return p.get("expected_outcome") or p.get("outcome")


def score_one(name: str, folder: Path, golds: dict[str, dict]) -> dict:
    mh_total = mh_ok = ns_total = ns_ok = false_met = 0
    cm_total = cm_ok = out_total = out_ok = 0
    missing, tokens = [], []
    for sid, g in golds.items():
        f = folder / f"{sid}.json"
        if not f.exists():
            missing.append(sid)
            continue
        p = load(f)
        for mid, gs in g["must_haves"].items():
            ps = p.get("must_haves", {}).get(mid)
            mh_total += 1
            mh_ok += ps == gs
            if gs == "not_stated":
                ns_total += 1
                ns_ok += ps == "not_stated"
            if ps == "met" and gs != "met":
                false_met += 1  # the dangerous error: saying a must-have is met when it is not shown
        if "comments" in p:
            for cid, gm in g.get("comments", {}).items():
                cm_total += 1
                cm_ok += p["comments"].get(cid, "MISSING") == gm
        out_total += 1
        out_ok += _pred_outcome(p) == g["expected_outcome"]
        if "prompt_tokens" in p:
            tokens.append(p["prompt_tokens"] + p.get("completion_tokens", 0))
    r = lambda a, b: a / b if b else None
    return {
        "system": name, "scenarios": out_total,
        "must_have_acc": r(mh_ok, mh_total), "not_stated_recall": r(ns_ok, ns_total),
        "false_met": false_met, "comment_link_acc": r(cm_ok, cm_total),
        "outcome_acc": r(out_ok, out_total),
        "avg_tokens": r(sum(tokens), len(tokens)), "missing": missing,
    }


def cmd_score() -> None:
    golds = {p.name[:-len(".gold.json")]: load(p) for p in sorted(LABELS.glob("*.gold.json"))}
    if not golds:
        print("No gold labels yet. Run `agree` first (labels must exist before any model run).")
        return
    scen = scenarios()
    for sid, g in golds.items():
        for e in check_label(g, scen[sid], f"{sid}.gold.json"):
            print("WARNING", e)
    rows = [score_one("Choose4Me", RES / "system", golds),
            score_one("ChatGPT, link only", BASE / "link_only", golds),
            score_one("ChatGPT, page text", BASE / "page_text", golds)]
    lines = [f"# Results ({len(golds)} scenarios with gold labels)", "",
             "| System | Scenarios | Must-have acc. | Not-stated recall | False 'met' | Comment link acc. | Outcome acc. | Avg tokens |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in rows:
        tok = "-" if x["avg_tokens"] is None else f"{x['avg_tokens']:.0f}"
        lines.append(f"| {x['system']} | {x['scenarios']} | {fmt(x['must_have_acc'])} | {fmt(x['not_stated_recall'])} | "
                     f"{x['false_met']} | {fmt(x['comment_link_acc'])} | {fmt(x['outcome_acc'])} | {tok} |")
    for x in rows:
        if x["missing"]:
            lines.append(f"\n{x['system']} has no output for: {', '.join(x['missing'])}")
    lines += ["", "Not-stated recall: of the must-haves the gold labels mark not stated, how many the system also "
              "left unknown. False 'met': must-haves called met although gold says not met or not stated."]
    save_text(RES / "scores.md", "\n".join(lines))
    with (RES / "scores.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[k for k in rows[0] if k != "missing"])
        w.writeheader()
        for x in rows:
            w.writerow({k: v for k, v in x.items() if k != "missing"})


if __name__ == "__main__":
    cmds = {"agree": cmd_agree, "run": cmd_run, "score": cmd_score}
    if len(sys.argv) >= 3 and sys.argv[1] == "prompt":
        cmd_prompt(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] in cmds:
        cmds[sys.argv[1]]()
    else:
        print(__doc__)
