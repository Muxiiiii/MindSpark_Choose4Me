# Choose4Me (Team MindSpark)

Link to our Streamlit App: https://mindsparkchoose4me.streamlit.app/

Choose4Me helps a shopper decide whether to buy a discretionary item. The shopper writes a short
purchase brief with their **must-haves**, shares a poll with friends, and gets decision support that
checks the product page against each must-have.

For each must-have, the system says **met**, **not met** or **not stated on the page**, and quotes the
page text that supports it. Code checks that every quote really appears on the page. Friend comments
are attached to the must-have they bear on, or marked as **taste**. Rules (not the model) then give the
outcome: **buy**, **do not buy now**, or **check first**.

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
or **OpenAI**. There are two ways to give the app a key:

**A. In the page (quickest).** Run the app, open **AI settings · API key & model** at the top of the
create page, pick a provider, paste your key and pick a model. The key stays in your browser session
only. Friends never see this box.

**B. In `.env` (so you never have to type it).** Open `.env` (it is hidden in Finder; open it with
`open -e .env` on a Mac) and fill in one of these:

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

If the key box in the page is left empty, the app uses the key from `.env`. Screenshot input needs a
model that accepts images (Gemini Flash models and gpt-4o-mini do). Check it works:
`python scripts/run_scenario.py` should print the mode on the first line.

`.env` is in `.gitignore`, so the key is never committed. Each call's token usage is logged to
`data/logs/llm_calls.jsonl`. Use the same provider and model for a whole eval run, so results compare.

**No key?** Set `LLM_MODE=mock` (or pick **mock** in AI settings). The app and tests run without any
API call, but nothing can be verified: every must-have comes back as "not stated", and screenshot input
is not available.

**Run the app** (always with the virtual environment active; `python -m` makes sure the right Python is used,
even if Anaconda is installed)

```bash
python -m streamlit run app/streamlit_app.py
```

Open http://localhost:8501, log in (or continue as a guest), fill in the brief, add 1 to 5 products,
and click **Create poll**. You get two full links: one for friends and one for your results. With one
product, friends swipe its card (right = buy it, left = not now, down = not sure) and say why. With
2-5 products, friends either tap the one they would buy (**Pick one**) or swipe through every card
(**Swipe**), then leave their name and one reason.

The app does not reload `core/` on every rerun (that broke when several people used it at once). If
you edit code in `core/` or `app/`, restart the app, or set `C4M_DEV_RELOAD=1` in `.env` while developing.

**Share with friends on their phones:** deploy the app for free on Streamlit Community Cloud. Steps in
[`docs/deploy.md`](docs/deploy.md).

The fastest way to add a product is **1–3 screenshots of the product page** (title, price, details).
This works for any store, including Amazon, which does not let apps read its pages. The model first
transcribes the screenshots word for word; every later step works on that text. Stores that allow it can
also be read from the link alone, and you can paste the page text instead (Cmd+A, Cmd+C).

**Run one saved scenario without the UI**

```bash
python scripts/run_scenario.py data/scenarios/s01_winter_jacket.json
```

**Run the tests** (no API key needed)

```bash
LLM_MODE=mock pytest -q
```


## What works today

- Purchase brief form (use, budget, must-haves, owned items, main uncertainty)
- Product input from a link (Open Graph + schema.org metadata + visible text) or from pasted page text;
  bot-check pages are detected; every product is saved to `data/pages/`
- Screenshot input: a vision model transcribes the page text (`core/vision.py`). Evidence quotes are
  then checked against the transcription, which is weaker than checking the real page; results are
  labelled "in your screenshot"
- Product card for friends: the model pulls out name, price and 3-5 highlights; code keeps a highlight
  only if its quote is on the page, and a price only if that number is on the page
- Log in / Sign up screen, or guest mode. A preview: any password works and no account is stored; the
  name (or the part of the email before @) is what friends see
- 1-5 products per poll, set with the − / + control next to "Number of products"
- Friend voting: swipe card (right = buy it, left = not now, down = not sure), then a reason. With
  several products: **Pick one** (tap a card) or **Swipe** (one card per product, one reason at the end)
- Results page: a one-line headline that contrasts friends' votes with the must-have check; with
  several products, a side-by-side comparison, the best fit and a tab per product (`core/compare.py`)
- AI settings box (provider, model, key) on the shopper's pages only; empty key falls back to `.env`
- Must-have check with the model (Gemini or OpenAI); quotes that are not on the page are downgraded to "not stated"
- Comment linking: each comment goes to a must-have or "taste"; excerpts are checked against the comment
- Rule-based outcome, focused questions for unknown must-haves, short model-written explanation
- API calls logged with token usage in `data/logs/llm_calls.jsonl`
- Focused questions (`core/clarify.py`): if an unknown must-have depends on the shopper (e.g. "fits my
  laptop"), the results page asks one question with an answer box and checks that must-have again
- Friends who vote without a reason are counted in the vote bar, never used as must-have evidence, and
  shown as one line: "X friends only voted, without writing a reason" (`core/vote_only.py`)

## Planned next (after the Dec 5 checkpoint)

- **Polish the UI** across the create, friend and results pages (spacing, type, mobile).
- **Improve the See results page**: clearer layout of the outcome, must-have checks, friends' votes
  and reasons, and the multi-product comparison.
- **"Send to Choose4Me" browser button.** A bookmarklet or browser extension: one click on the product
  page the shopper is viewing sends it to the app, so there is no need to take screenshots on desktop.

See [`STATUS.md`](STATUS.md) for the full list of what is next.

## Repository layout

```
app/focused_questions.py results page: question + answer box
app/result_headline.py   results page: one-line headline (votes vs. must-haves)
app/streamlit_app.py     UI: brief + product, friend poll, results
app/swipe.py             swipe-card component (HTML/CSS/JS via st.components.v2)
app/theme.py             colors and styles
app/vote_only_note.py    results page: "X friends only voted" line
core/clarify.py          focused questions for unknown must-haves; re-check after an answer
core/summarize.py        product page -> name, price, verified highlights
core/vision.py           screenshots -> page text (vision model transcription)
core/schemas.py          data shapes shared by all modules
core/extract.py          link or pasted text -> Product (+ snapshot)
core/check_musthaves.py  must-have check + quote verification
core/feedback.py         comment -> must-have or taste
core/decide.py           outcome rules + explanation
core/pipeline.py         runs the whole decision path
core/llm.py              the only file that calls the model API (Gemini, OpenAI or mock)
app/ai_settings.py       AI settings box: provider, model and key in the page
core/prompts.py          all prompts (versioned)
core/evidence.py         deterministic quote checks
core/storage.py          file-based poll storage (one or several products per poll)
core/compare.py          multi-product polls: ranking, ruled-out products, best fit
core/vote_only.py        friends who voted without a reason
data/scenarios/          scenario files (brief + page + comments)
data/pages/              saved product page snapshots
eval/                    eval set, labels, baseline and results
scripts/                 command-line tools
tests/                   unit tests (run without a key)
deliverables/            brief, deck and appendix PDFs (Demo Day)
```

## Team workflow

- Work on a branch, open a pull request, merge into `main`. Commit with your own GitHub account.
- Never commit `.env` or API keys.
- Keep the shapes in `core/schemas.py` stable; add new fields with defaults.
