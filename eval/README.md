# Eval plan (owner: eval)

Goal: show where Choose4Me beats a general-purpose assistant on the must-have check, and where it fails.
Timeline: scenarios, labels, baseline and a first run **before the Dec 5 checkpoint**. On Demo Day
(Dec 12) the eval set and results must be in this folder, including one design change the results led to.

## 1. Scenarios (`data/scenarios/`)

Copy `data/scenarios/s01_winter_jacket.json` and keep the same fields. Target: 10 scenarios.

- **Write the brief first, before looking at the product page.**
- Then pick a real product page and save its text into `product.page_text` (and the link in `product.url`).
- Mix clothing and consoles. Include cases where a must-have is not on the page, where friends only talk
  about taste, sarcasm, negation, no friend responses, and an over-budget item.
- Plant at least one consequential issue per case (e.g. a must-have the page does not state).

## 2. Labels (`eval/labels/<scenario_id>.json`)

Two people label each scenario **independently, before running any model**, from the saved page only:

```json
{
  "scenario_id": "s01_winter_jacket",
  "labeler": "name",
  "must_haves": {"m1": "not_stated", "m2": "met", "m3": "met"},
  "comments": {"c1": null, "c2": null, "c3": null, "c4": "m1", "c5": "m2"},
  "expected_outcome": "check_first"
}
```

Compare the two labelers, settle disagreements, and save the agreed version as `<scenario_id>.gold.json`.

## 3. Baseline (`eval/baseline/`)

For each scenario, ask a general-purpose assistant (e.g. ChatGPT) for the same output
(met / not met / not stated for each must-have, plus an outcome), twice:
1. link only (what a real user would do)
2. saved page text

Save the raw answers and the parsed labels.

## 4. Score (`eval/run_eval.py`, to write)

For our system and both baselines: must-have status accuracy, accuracy on "not stated" cases,
comment-link accuracy, outcome accuracy, cost per decision. Write the results table to `eval/results/`.
