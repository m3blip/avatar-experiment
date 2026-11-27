# Avatar vs. No-Avatar AI Assistant Experiment

Replication of Kim & Im (2023), *Anthropomorphic response*, Computers in Human Behavior 139.
Replication Group 8: May Hsin-Yu Hung (hh867), Maitri Mudumbi (mm3635).

## What the app does

| Stage | What happens | Logged to |
|---|---|---|
| Consent | Info sheet + 18+ checkbox; **balanced random assignment** to `no_avatar` / `avatar` | `assignments` |
| Background | Age, gender, AI-chatbot use frequency | `participants` |
| Instructions | Trip-planning task | — |
| Chat | **5-minute** timed chat with "Alex". Same model, prompt, temperature, opening line and name in both conditions. Only difference: friendly face avatar vs. a plain grey circle. | `messages` (live, every turn) |
| Survey | 10-item AR scale (7-point) + attention check + **post-chat** manipulation check | `participants` |
| Debrief | Explains the manipulation; shows Prolific completion code | — |

Everything you'd tweak (system prompt, survey items, timer, model) is in **`config.py`**.

> ⚠️ **Before running for real, replace the AR items in `config.py` with the exact wording from Kim & Im's measurement table.** The placeholders cover the same five constructs, but a replication should use the original items.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add your API key
streamlit run app.py
```

Without Google Sheets settings, data goes to `data/*.csv`.

**Test mode:** `http://localhost:8501/?test=1&condition=avatar` (or `no_avatar`) forces a condition. Participant IDs get a `TEST-` prefix, and the analysis script drops them automatically.

## Deploy (Streamlit Community Cloud, free)

1. Push this folder to a GitHub repo. `.gitignore` keeps out secrets and local data.
2. share.streamlit.io → New app → choose the repo, main file `app.py`.
3. App → Settings → **Secrets**: paste your filled-in `secrets.toml`.

**You need Google Sheets when deployed.** Streamlit Cloud wipes local files whenever the app restarts, so CSV data *will* be lost there.

### Google Sheets setup (~10 min)
1. Google Cloud Console → new project → enable **Google Sheets API** and **Google Drive API**.
2. IAM → Service Accounts → create one → Keys → Add key → JSON. Download it.
3. Create an empty Google Sheet and **share it (Editor) with the service account's `client_email`**.
4. Put the JSON fields under `[gcp_service_account]` in secrets, and the sheet's ID (the long string in its URL) as `SHEET_KEY`.
The app creates the `assignments`, `messages` and `participants` tabs itself.

### Prolific
- Study URL: `https://YOUR-APP.streamlit.app/?PROLIFIC_PID={{%PROLIFIC_PID%}}&STUDY_ID={{%STUDY_ID%}}&SESSION_ID={{%SESSION_ID%}}`
- Set `PROLIFIC_COMPLETION_CODE` in secrets to the code from Prolific.
- Desktop-only is recommended. Estimated time is about 10 min.
- Streamlit Cloud apps sleep after inactivity, so open the link yourself right before launching.

## Analysis

Download each sheet tab as CSV into a folder (e.g. `data/`) named `assignments.csv`, `messages.csv`, `participants.csv`.

```bash
# 1. Blind coding sheets: condition hidden, order shuffled
python analysis/analyze.py coding-sheet --data data
#    → coding_sheet.csv. Each of you scores every transcript on the 4 rubric
#      dimensions (0–10, USER lines only) and saves coded_coder1.csv / coded_coder2.csv
#      (columns: code, social_courtesy, emotional_expression, social_connection, humanlike_comm)

# 2. Everything else
python analysis/analyze.py results --data data --equiv 0.5
```

`results` prints and saves:
- attention-check exclusions and final n per condition
- Cronbach's α for the AR scale
- **H1:** Welch t-test, Mann–Whitney U, Cohen's d with 95% CI, and a TOST equivalence test (`--equiv` = bound in d)
- manipulation check (avatar group should rate the assistant as *looking* more human-like)
- automatic per-message counts (politeness words, emojis, emotional words, slang, questions) in `behavioral_features.csv`, which back up the human coding
- inter-rater reliability ICC(2,1) per rubric dimension, then the 4 behavioral comparisons with Holm correction
- `figure1_ar.png` and `figure2_behavior.png` (the two figures from your plan), `results_summary.csv`

## Design notes (for the methods section)

- **Assignment:** each new participant goes to the condition with fewer assignments so far, with ties broken at random. Dropouts still count toward the balance.
- **Fixed duration:** the chat runs 5 minutes with no early exit. Message counts vary, so the automatic features are normalized per message.
- **Mirroring control:** the system prompt tells the AI not to use emojis or slang and not to describe itself. Users tend to copy the AI's style, so this keeps that influence identical across conditions.
- **No-avatar condition:** Streamlit needs an icon, so a plain grey circle with no face is used.
- **Avatar panel (Kim & Im layout):** the chat page has a panel on the left and the chat on the right, in both conditions. In the avatar condition the panel shows an animated avatar (`avatar_component/`). With `AVATAR_STYLE = "character"`, the default, it's an original drawn character, similar to the animated agents in Kim & Im. Its look comes from `CHARACTER_PRESET` in `config.py` ("may" or "maitri"). It breathes, tilts and nods its head, glances around, blinks, raises its eyebrows, shapes its mouth while speaking, and gestures with its hands. Colors are in `CHARACTER_COLORS`. With `AVATAR_STYLE = "photo"`, it animates the photo instead (blinks, sways, mouth movement). In the no-avatar condition the panel is empty, like the paper's no-appearance videos. Both conditions get the same voice (browser text-to-speech), sound bars and "Alex is speaking…" label, so the face is the only difference.
- **Start click:** browsers block speech until there's a click inside the panel, so participants click **Start conversation** first. The 5-minute timer starts then.
- **Photo avatar (current default):** `AVATAR_STYLE = "photo"` with `PHOTO_AVATAR = "may"` animates May's photo (`assets/avatar_may.png`), with her consent. It blinks, breathes, sways, and parts its lips while Alex talks.
- **Changing the photo:** after running `prepare_avatar.py`, add it to `PHOTO_AVATARS` in `config.py` with its eye and mouth positions. Open `?test=1&condition=avatar&landmarks=1` to see green boxes over the eyes and mouth, and adjust them until they line up.
- **Voice:** it differs by browser and operating system; the app picks the first available voice in `VOICE_PREFERENCES`. Set `VOICE_ON = False` to animate silently.
- **Using a real photo:** run `python assets/prepare_avatar.py photo.jpg` to crop and resize it into `assets/avatar.png`. Use an AI-generated face or a properly licensed stock photo, never a real person's photo without permission. Report which you used: how realistic the avatar looks is part of the manipulation, and Kim & Im varied appearance quality.
- **Manipulation check after the chat:** asking about appearance beforehand would draw attention to the avatar.
- **Refresh:** reloading the page restarts the session as a new participant. The consent page warns against it, and you can drop duplicate Prolific IDs in analysis.
