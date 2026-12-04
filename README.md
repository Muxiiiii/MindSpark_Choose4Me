# Choose4Me (Team MindSpark)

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
cp .env.example .env               # then add your OpenAI API key (see below)
```

### OpenAI API key

The app calls the OpenAI API. Every model call goes through one file, `core/llm.py`.

1. Get a key at https://platform.openai.com/api-keys (the account needs billing or credits).
2. Open `.env` (it is hidden in Finder; open it with `open -e .env` on a Mac) and fill in:

   ```
   LLM_MODE=openai
   OPENAI_API_KEY=sk-...your key...
   OPENAI_MODEL=gpt-4o-mini
   ```

   `OPENAI_MODEL` can be any OpenAI chat model your key can use. Screenshot input needs a model that
   accepts images (gpt-4o-mini does).
3. Check it works: `python scripts/run_scenario.py` should print `[LLM mode: openai]` on the first line.

`.env` is in `.gitignore`, so the key is never committed. Each call's token usage is logged to
`data/logs/llm_calls.jsonl`.

**No key?** Set `LLM_MODE=mock`. The app and tests run without any API call, but nothing can be
verified: every must-have comes back as "not stated", and screenshot input is not available.

**Run the app** (always with the virtual environment active; `python -m` makes sure the right Python is used,
even if Anaconda is installed)

```bash
python -m streamlit run app/streamlit_app.py
```

Open http://localhost:8501, fill in the brief, add the product, and click **Create poll**. You get two
full links: one for friends (they swipe a product card right for "buy it", left for "not now", then say why)
and one for your results.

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
- Swipe-card voting for friends (right = buy it, left = not now, ? = not sure), then a reason
- Must-have check with the OpenAI API; quotes that are not on the page are downgraded to "not stated"
- Comment linking: each comment goes to a must-have or "taste"; excerpts are checked against the comment
- Rule-based outcome, focused questions for unknown must-haves, short model-written explanation
- API calls logged with token usage in `data/logs/llm_calls.jsonl`
- - Focused questions (`core/clarify.py`): if an unknown must-have depends on the shopper (e.g. "fits my
  laptop"), the results page asks one question with an answer box and checks that must-have again
- Friends who vote without a reason are counted in the vote bar, never used as must-have evidence, and
  shown as one line: "X friends only voted, without writing a reason" (`core/vote_only.py`)

## Planned next (after the Dec 5 checkpoint)

- **"Which should I choose?" mode.** Today a poll has one product. Next, the shopper can add 2-4
  products; friends swipe through one card per product and leave one overall comment. Each product
  gets its own must-have check, products that fail a must-have are ruled out, and the rest are
  compared side by side.
- **"Send to Choose4Me" browser button.** A bookmarklet or browser extension: one click on the product
  page the shopper is viewing sends it to the app, so there is no need to take screenshots on desktop.

See [`STATUS.md`](STATUS.md) for the full list of what is next.

## Repository layout

```
app/focused_questions.py results page: question + answer box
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
core/llm.py              the only file that calls the model API
core/prompts.py          all prompts (versioned)
core/evidence.py         deterministic quote checks
core/storage.py          file-based poll storage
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
