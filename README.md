# 🎬 YouTube Summarizer

An AI-powered tool that takes any YouTube link and generates a clean, structured summary using **Groq (Llama 3.3 70B)** — completely free, no credit card needed.

---

## What It Does

Given any YouTube URL, the app produces:

- **Short Summary** — 2-3 sentence overview
- **Detailed Summary** — Full paragraph covering the video's content and flow
- **Key Points** — Bullet-point breakdown of the main ideas
- **Actionable Takeaways** — Practical insights you can apply
- **Download options** — Save summary and transcript as `.txt` files
- **Non-English support** — Auto-detects and translates transcripts to English

---

## Tech Stack

| Component | Tool Used |
|---|---|
| UI Framework | Streamlit |
| AI Model | Llama 3.3 70B via Groq API (free) |
| Transcript Extraction | youtube-transcript-api |
| Translation | deep-translator (Google Translate) |
| Language | Python 3.10+ |

---

## Project Structure

```
yt-summarizer/
├── app.py                  ← Main Streamlit application
├── requirements.txt        ← Python dependencies
├── README.md               ← This file
└── .streamlit/
    └── secrets.toml        ← API key stored here (never share this)
```

---

## Setup Instructions

### Step 1 — Get a Free Groq API Key

1. Go to **https://console.groq.com/keys**
2. Sign up with Google (free, no credit card)
3. Click **"Create API Key"**
4. Copy the key — it starts with `gsk_`

---

### Step 2 — Add Your API Key

Open `.streamlit/secrets.toml` and paste your key:

```toml
GROQ_API_KEY = "gsk_your_actual_key_here"
```

> ⚠️ Never upload or share this file. Add `.streamlit/secrets.toml` to `.gitignore` if using Git.

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 — Run the App

```bash
streamlit run app.py
```

The app opens automatically at **http://localhost:8501**

---

## How to Use

1. Paste any YouTube URL into the input box
2. Click **✨ Summarize**
3. Wait 5–15 seconds while the AI processes the transcript
4. View your summary — or download it as a `.txt` file

Supported URL formats:
```
https://www.youtube.com/watch?v=VIDEO_ID
https://youtu.be/VIDEO_ID
https://www.youtube.com/shorts/VIDEO_ID
https://www.youtube.com/live/VIDEO_ID
```

---

## Edge Cases Handled

| Situation | How It's Handled |
|---|---|
| Invalid or malformed URL | Validated before any API call — clear error shown |
| Private or deleted video | Caught as `VideoUnavailable` — error message displayed |
| Transcripts disabled by creator | Caught as `TranscriptsDisabled` — error message displayed |
| No transcript available | Caught as `NoTranscriptFound` — error message displayed |
| Non-English video | Language auto-detected, transcript translated to English |
| Very long video | Transcript capped at 80,000 characters before sending to AI |
| Very short video / Reels | Warning shown if transcript is under 30 words |
| Empty transcript | Caught explicitly — error message displayed |

---

## Why Groq?

- ✅ Free tier — **14,400 requests/day**
- ✅ No credit card required
- ✅ Extremely fast (responses in 1–2 seconds)
- ✅ Runs Llama 3.3 70B — a high-quality open-source model

---

## Common Errors

**`KeyError: GROQ_API_KEY`**
→ Your `secrets.toml` file is missing or the key name is wrong. It must say `GROQ_API_KEY = "gsk_..."`.

**`Request connection error`**
→ Your API key is incorrect or the `.streamlit/secrets.toml` file is in the wrong folder.

**`No transcript found`**
→ The video doesn't have captions enabled. Try a different video.

**`Port already in use`**
→ Run on a different port: `streamlit run app.py --server.port 8502`

---

## How AI Helped Build This

This project was built with the assistance of Claude (Anthropic). AI helped with:
- Structuring the summarization prompt for clean, parseable output
- Handling edge cases across different YouTube URL formats
- Translating non-English transcripts before passing to the model
- Designing the dark-themed UI with YouTube-inspired styling