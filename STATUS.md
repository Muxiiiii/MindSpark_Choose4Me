# Status (checkpoint, Dec 5)

_Dec 5 checkpoint — implementation and manual functional checks._

## Done

- Rebuilt the core around Ciro's 11/30 feedback: for each must-have the system returns met, not met or
  not stated on the page, with a quote; code checks the quote appears on the page.
- Friend comments are linked to a must-have or marked as taste; this replaces the separate themes step.
- Outcome (buy / do not buy now / check first) comes from rules; the model only writes the explanation.
- One path runs end to end in the Streamlit app: brief → product → friend poll → result.
- Image-first shopper UI: unified upload/drop/paste, image compression, previews, and optional requirements.
- Tinder-inspired cards: full-card left/right voting, tap photo navigation, zoom, three buttons, visible requirements and budget highlighting.
- Negative-vote reasons are selectable from must-haves and Over budget (when a budget exists); optional comments are preserved.
- Votes and comments appear before AI analysis; visual judgments are distinguished from text-backed facts.
- "Which should I choose?" mode: 1-5 products per poll; friends Pick one (tap a card) or Swipe through
  every card; the results page compares products side by side and names the best fit.
- Log in / Sign up preview, server-managed AI settings, token usage logging, and stage caching.
- Manual functional checks of the deployed preview were reported successful on Dec 5 by the developer. Automated tests and formal evaluation were not run as part of this submission.
- Unit tests for quote checks, comment linking and the decision rules; they run without an API key.

## Next

**Evaluation work (completion not verified)**

- Eval set: 10 scenarios with briefs written before looking at the page (see `eval/README.md`).
- Labels: two team members label each must-have, each comment and the expected outcome, independently
  and before any model run; then settle disagreements.
- Baseline: give the same 10 scenarios to a general-purpose assistant (link only, and saved page text).
- Run our system on the 10 scenarios and compare with the labels and the baseline.

**Before Demo Day (Dec 12)**

- Use the eval results to change at least one design decision, then measure again.
- Refine visual assessment wording to avoid redundant disclaimers while retaining factual-evidence safeguards.
- Polish the UI across the create, friend and results pages (spacing, type, mobile).
- Improve the See results page: clearer outcome, must-have checks, friends' votes and reasons, and
  the multi-product comparison.
- "Send to Choose4Me" browser button (bookmarklet/extension): one click on the product page sends
  the page the user is viewing to the app. Faster than screenshots on desktop.
- Measure screenshot transcription errors (evidence is checked against the transcription).
- Revisit retailer integration and price/variant handling only if needed for future input methods.
- Two-arm user test (raw comments vs. our advice) with one planted issue per case.
- Measure cost per decision from `data/logs/llm_calls.jsonl`.

## Blocking / risks

- Many retailer sites (e.g. Amazon) block scripted requests, so screenshots are the main way to add a
  product. Factual evidence from screenshots is checked against the model's transcription, not the real page; subjective visual assessments are labeled separately.
