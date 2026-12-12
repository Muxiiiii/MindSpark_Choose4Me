# Deploy to Streamlit Community Cloud (free)

Once deployed, the friend link works on any phone, not only on your laptop.

## Before you start

- The code with these changes must be pushed to GitHub (the app is deployed from a GitHub repo).
- You need a Gemini key (free tier: https://aistudio.google.com/apikey) or an OpenAI key.
- If you use OpenAI, set a monthly spending limit at https://platform.openai.com/settings/organization/limits,
  because anyone with the link can use the app.

## Steps (about 15 minutes)

1. Go to https://share.streamlit.io and sign in with GitHub. The first time, allow it to read your repos.
   The repo owner (or someone with admin access) may need to approve this for `Muxiiiii/MindSpark_Choose4Me`.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Fill in:
   - Repository: `Muxiiiii/MindSpark_Choose4Me` (or your fork)
   - Branch: `main` (or the branch with these changes)
   - Main file path: `app/streamlit_app.py`
   - App URL: pick a short name, e.g. `choose4me`
4. Open **Advanced settings**:
   - Python version: 3.12
   - Secrets: paste the block below with your own key. Never commit it to the repo.

   ```toml
   LLM_MODE = "gemini"
   GEMINI_API_KEY = "your-key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   SUPABASE_URL = "https://xxxx.supabase.co"
   SUPABASE_KEY = "sb_secret_..."
   ```

   (For OpenAI instead: `LLM_MODE = "openai"`, `OPENAI_API_KEY = "sk-..."`, `OPENAI_MODEL = "gpt-4o-mini"`.)
   Top-level secrets become environment variables, so the app reads them like `.env`.
5. Click **Deploy**. The first build takes a few minutes.
6. Test: upload or paste product screenshots, create a poll with optional requirements, open the friend link on a phone, test image taps and swipe/buttons, select rejection reasons, then open the results link. Check votes and comments before clicking **Analyze**. Test both single- and multi-product polls.

## Things to know

- **Polls are saved in Supabase**, so they survive redeploys, reboots and sleep. Without the two
  Supabase secrets the app falls back to local files, which are lost when the app restarts.
- After pushing changes to `core/`, use Manage app → **Reboot app**, otherwise the app may show an ImportError.
- Changing secrets: app menu (⋮) → **Settings** → **Secrets**. Pushing new code to the branch redeploys
  the app automatically.
- The Dec 5 fork preview is https://choose4me.streamlit.app/ (branch `optimization/api-cost`); merging into upstream main does not switch that deployment's branch.
- All users share the server's configured API key and model. Token usage is logged and repeated analysis stages are cached. Monitor Gemini quotas and billing; the app does not yet enforce a per-user rate limit.
