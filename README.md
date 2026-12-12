# Choose4Me (Team MindSpark)

Team deployment (please use this link): https://mindsparkchoose4me.streamlit.app/

Dec 5 development preview: https://choose4me.streamlit.app/ (fork deployment; team deployment may lag until merged).

Choose4Me helps shoppers decide whether to buy discretionary items. Upload product screenshots, optionally describe purchase requirements and budget, share a poll with friends, and review their feedback before requesting AI-assisted decision support.

For each must-have, the system returns **met**, **not met**, or **not stated**. Factual claims are checked against screenshot-transcribed text; subjective style and visible occasion fit may use explicitly labeled visual assessments. Friend comments are linked to requirements or taste. Rules determine the outcome: **buy**, **do not buy now**, or **check first**.

Course: AI Engineering Apps, IEOR E4577 section 005, Columbia University, Fall 2026.
Proposal: [`docs/proposal.md`](docs/proposal.md) (earlier versions in [`docs/archive/`](docs/archive/))

## How to run

Requires Python 3.11+.

```bash
git clone https://github.com/Muxiiiii/MindSpark_Choose4Me.git
cd MindSpark_Choose4Me
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then add your Gemini or OpenAI key (see below)
```

### API key (Gemini or OpenAI)

Every model call goes through one file, `core/llm.py`. You can use **Gemini** (Google; has a free tier)
or **OpenAI**. Configure the server once using Streamlit Cloud Secrets or a local `.env` file. Users do not enter keys or select models. For local development, fill in one of these:

```
# Gemini (free tier): get a key at https://aistudio.google.com/apikey
LLM_MODE=gemini
GEMINI_API_KEY=...your key...
GEMINI_MODEL=gemini-3.5-flash-lite

# or OpenAI: get a key at https://platform.openai.com/api-keys (needs billing or credits)
LLM_MODE=openai
OPENAI_API_KEY=sk-...your key...
OPENAI_MODEL=gpt-4o-mini
```

Screenshot input needs a
model that accepts images (Gemini Flash models and gpt-4o-mini do). Check it works:
`python scripts/run_scenario.py` should print the mode on the first line.

`.env` is in `.gitignore`, so the key is never committed. Each call's token usage is logged to
`data/logs/llm_calls.jsonl`. Use the same provider and model for a whole eval run, so results compare.

**No key?** Set `LLM_MODE=mock` . The app and tests run without any
API call, but nothing can be verified: every must-have comes back as "not stated", and screenshot input
is not available.

**Run the app** (always with the virtual environment active; `python -m` makes sure the right Python is used,
even if Anaconda is installed)

```bash
python -m streamlit run app/streamlit_app.py
```

Open http://localhost:8501, log in (or continue as a guest), add 1–5 products using screenshots, optionally fill in the purchase brief, and click **Create poll**. Share the friend link and keep the results link.

Friends can swipe the entire card right (Buy it) or left (Not now), or tap any of the three voting buttons (including Not sure). Tap the left/right half of a multi-image photo area to navigate; use View full images to enlarge screenshots. Vertical scrolling is separate from voting. For 2–5 products, friends can Pick one or Swipe through each product. Negative votes offer optional multi-select reasons from the shopper's must-haves plus Over budget when a budget is provided. Free-text feedback remains optional.

Open the results link to view votes and comments before clicking **Analyze** for AI decision support.

The app does not reload `core/` on every rerun (that broke when several people used it at once). If
you edit code in `core/` or `app/`, restart the app, or set `C4M_DEV_RELOAD=1` in `.env` while developing.

**Share with friends on their phones:** deploy the app for free on Streamlit Community Cloud. Steps in
[`docs/deploy.md`](docs/deploy.md).

The shopper UI accepts **1–3 screenshots per product**, through file selection, drag-and-drop, or clipboard paste. Images are compressed in the browser and previewed before submission. The vision model extracts text and describes visible features. Link extraction and pasted-text utilities remain in the repository for legacy scenarios but are not current shopper input options.

**Run one saved scenario without the UI**

```bash
python scripts/run_scenario.py data/scenarios/s01_winter_jacket.json
```

**Run the tests** (no API key needed)

```bash
LLM_MODE=mock pytest -q
```


## What works today

- Image-first product input: unified upload, drag-and-drop, and clipboard paste; up to three images per product, removable previews, browser-side compression and localized reruns.
- Optional purchase brief (use, budget, must-haves, owned items, main uncertainty).
- Screenshot transcription and visual observations (`core/vision.py`); factual quotes are checked against the transcription, not independently against the retailer site.
- Product cards with image progress indicators, tap navigation, zoom, visible requirements, colored tags, and red price when over budget.
- Log in / Sign up screen, or guest mode. A preview: any password works and no account is stored; the
  name (or the part of the email before @) is what friends see
- Persistent polls: when `SUPABASE_URL` and `SUPABASE_KEY` are set in Secrets, polls, votes and private results links are stored in Supabase and survive app reboots and redeploys (`core/storage_remote.py`). Without them (e.g. local runs), polls stay in a local SQLite file.
- 1-5 products per poll, set with the − / + control next to "Number of products"
- Friend voting: whole-card left/right swipes, three round vote buttons, optional negative-reason selections and comments; Pick one or Swipe for multiple products.
- Votes and comments are visible before Analyze; repeated analysis stages are cached to reduce API calls.
- Results page: a one-line headline that contrasts friends' votes with the must-have check; with
  several products, a side-by-side comparison, the best fit and a tab per product (`core/compare.py`)
- Server-managed AI credentials and model configuration
- Must-have checks distinguish text-backed factual evidence from labeled visual judgments; unsupported factual quotes are downgraded to not stated.
- Comment linking: each comment goes to a must-have or "taste"; excerpts are checked against the comment
- Rule-based outcome, focused questions for unknown must-haves, short model-written explanation
- API calls logged with token usage (including thinking tokens when reported) in `data/logs/llm_calls.jsonl`.
- Focused questions (`core/clarify.py`): if an unknown must-have depends on the shopper (e.g. "fits my
  laptop"), the results page asks one question with an answer box and checks that must-have again
- Friends who vote without a reason are counted in the vote bar, never used as must-have evidence, and
  shown as one line: "X friends only voted, without writing a reason" (`core/vote_only.py`)
- Friend-link QR code on the "Your poll is ready" page, generated locally, with a download button (`app/share_qr.py`).
- One vote per browser: a random voter id kept in the friend's browser storage, so refreshing or reopening the link does not allow a second vote; no login or personal data needed (`app/voter.py`).
- Read-only friend preview for the shopper ("Preview what friends see"): no votes are submitted.
- Currency: a bare "$" price is read as USD; budgets in another currency are compared using Frankfurter reference exchange rates (`core/currency.py`).
- "Similar things you already own" is shown on the friend card and used in the explanation (whether the product adds something or overlaps); it never changes the outcome.
- Must-have checks classify each requirement (subjective, observable, factual, mixed) and keep visual evidence separate from text evidence.
- Pick one mode: tap a product card to choose it.

## Planned next (after demo day)

- Real accounts (hashed passwords) and a "My polls" history page; login is still a preview.
- Save the AI analysis with the poll, so reopening the results link does not run it again.
- "Send to Choose4Me" browser button: one click on the product page sends it to the app.

Manual functional checks of the Dec 11 preview were reported successful by the developer (image input, optional brief, mobile gestures, photo navigation, rejection reasons, vote display, visual assessment, and multi-product modes). Automated test-suite and formal evaluation results are not claimed here.

See [`STATUS.md`](STATUS.md) for the full list of what is next.

## Repository layout

```
app/focused_questions.py results page: question + answer box
app/result_headline.py   results page: one-line headline (votes vs. must-haves)
app/streamlit_app.py     UI: brief + product, friend poll, results
app/clipboard_images.py  unified screenshot input and browser compression
app/swipe.py             swipe-card component (HTML/CSS/JS via st.components.v2)
app/theme.py             colors and styles
app/vote_only_note.py    results page: "X friends only voted" line
app/share_qr.py          QR code for the friend link
app/voter.py             one vote per browser (voter id in browser storage)
core/clarify.py          focused questions for unknown must-haves; re-check after an answer
core/summarize.py        product page -> name, price, verified highlights
core/vision.py           screenshots -> transcription and visual observations
core/schemas.py          data shapes shared by all modules
core/extract.py          legacy link or pasted-text utilities
core/check_musthaves.py  must-have check + quote verification
core/feedback.py         comment -> must-have or taste
core/decide.py           outcome rules + explanation
core/pipeline.py         decision pipeline and stage cache
core/llm.py              the only file that calls the model API (Gemini, OpenAI or mock)
app/ai_settings.py       Server-managed AI configuration
core/prompts.py          all prompts (versioned)
core/evidence.py         deterministic quote checks
core/storage.py          poll storage (local SQLite; switches to Supabase when configured)
core/storage_remote.py   Supabase poll storage, used on Streamlit Cloud
core/compare.py          multi-product polls: ranking, ruled-out products, best fit
core/vote_only.py        friends who voted without a reason
core/currency.py         budget currency conversion (Frankfurter reference rates)
data/scenarios/          scenario files (brief + page + comments)
data/pages/              saved product page snapshots
docs/supabase_setup.sql  one-time table setup for Supabase
eval/                    eval set, labels, baseline and results
scripts/                 command-line tools
tests/                   unit tests (run without a key)
deliverables/            brief, deck and appendix PDFs (Demo Day)
```

## Team workflow

- Work on a branch, open a pull request, merge into `main`. Commit with your own GitHub account.
- Never commit `.env` or API keys.
- Keep the shapes in `core/schemas.py` stable; add new fields with defaults.
