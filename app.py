import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
)
from deep_translator import GoogleTranslator
from urllib.parse import urlparse, parse_qs
import re

# ====== CONFIG ======
# API key is read from .streamlit/secrets.toml
GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
client = Groq(api_key=GROQ_API_KEY)
MODEL_NAME = "llama-3.3-70b-versatile"   # Best free model on Groq — 14,400 req/day
MAX_TRANSCRIPT_CHARS = 80000

# ====== PAGE CONFIG ======
st.set_page_config(
    page_title="YouTube Summarizer",
    page_icon="▶️",
    layout="wide"
)

# ====== STYLING ======
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;600;700&display=swap');

.stApp { background: #0f0f0f; color: #fff; }

.big-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 4rem;
    letter-spacing: 3px;
    background: linear-gradient(90deg, #FF0000, #ff6b6b, #FF0000);
    background-size: 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center;
    animation: shimmer 3s infinite linear;
    margin-bottom: 0;
}
@keyframes shimmer { 0%{background-position:0%} 100%{background-position:200%} }

.subtitle {
    text-align: center;
    color: #aaa;
    font-family: 'Inter', sans-serif;
    font-size: 1.1rem;
    margin-top: 0.2rem;
    margin-bottom: 2rem;
}
.card {
    background: #1a1a1a;
    border-radius: 16px;
    padding: 1.5rem 2rem;
    border-left: 5px solid #FF0000;
    margin-bottom: 1.2rem;
    box-shadow: 0 4px 20px rgba(255,0,0,0.1);
    font-family: 'Inter', sans-serif;
}
.card h3 {
    color: #FF0000;
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.5rem;
    letter-spacing: 1px;
    margin-bottom: 0.8rem;
}
.card p { color: #ddd; line-height: 1.7; }

.stButton>button {
    background: #FF0000 !important;
    color: white !important;
    border: none !important;
    border-radius: 30px !important;
    padding: 0.6rem 2rem !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    font-family: 'Inter', sans-serif !important;
    box-shadow: 0 4px 20px rgba(255,0,0,0.35) !important;
    transition: all 0.2s !important;
    width: 100%;
}
.stButton>button:hover {
    background: #cc0000 !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 24px rgba(255,0,0,0.5) !important;
}
.stDownloadButton>button {
    background: #222 !important;
    color: #fff !important;
    border: 1px solid #444 !important;
    border-radius: 30px !important;
    font-family: 'Inter', sans-serif !important;
}
.stTextInput>div>div>input {
    background: #1a1a1a !important;
    color: white !important;
    border: 2px solid #333 !important;
    border-radius: 12px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 1rem !important;
    padding: 0.6rem 1rem !important;
}
.stTextInput>div>div>input:focus {
    border-color: #FF0000 !important;
    box-shadow: 0 0 0 2px rgba(255,0,0,0.2) !important;
}
.loader-wrap {
    text-align: center;
    padding: 2rem;
    background: #1a1a1a;
    border-radius: 16px;
    margin: 1rem 0;
}
.bounce { display:inline-block; font-size:5rem; animation: bounce 1s infinite; }
@keyframes bounce {
    0%,100% { transform: translateY(0) rotate(-5deg); }
    50% { transform: translateY(-20px) rotate(5deg); }
}
.spin { display:inline-block; font-size:2rem; animation: spin 2s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }
.stExpander {
    background: #1a1a1a !important;
    border: 1px solid #333 !important;
    border-radius: 12px !important;
}
</style>
""", unsafe_allow_html=True)

# ====== HEADER ======
st.markdown('<h1 class="big-title">▶️ YouTube Summarizer</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Paste any YouTube link — get an instant AI-powered summary ✨</p>', unsafe_allow_html=True)

# ====== SESSION STATE ======
for k, v in {
    "short_summary": None, "detailed_summary": None,
    "key_points": None, "takeaways": None,
    "transcript_en": None, "transcript_orig": None,
    "orig_lang": None, "video_id": None, "error": None
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ====== HELPERS ======
def extract_video_id(url: str):
    """Extract 11-character video ID from any YouTube URL format."""
    if not url:
        return None
    url = url.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url):
        return url
    try:
        p = urlparse(url)
        if "youtu.be" in p.netloc:
            return p.path.lstrip("/").split("/")[0]
        if "youtube.com" in p.netloc:
            if p.path == "/watch":
                return parse_qs(p.query).get("v", [None])[0]
            for prefix in ("/shorts/", "/embed/", "/live/"):
                if p.path.startswith(prefix):
                    return p.path.split(prefix)[1].split("/")[0]
    except Exception:
        return None
    return None

def fetch_transcript(video_id: str):
    """Fetch transcript in English if available, otherwise fall back to any language."""
    api = YouTubeTranscriptApi()
    tlist = api.list(video_id)
    try:
        t = tlist.find_transcript(['en'])
    except NoTranscriptFound:
        available = [tr for tr in tlist]
        if not available:
            raise NoTranscriptFound(video_id, [])
        t = available[0]
    fetched = t.fetch()
    text = " ".join(s.text for s in fetched)
    return text, t.language_code

def translate_to_en(text: str):
    """Translate non-English transcript to English in chunks."""
    size = 4500
    translated = []
    for i in range(0, len(text), size):
        chunk = GoogleTranslator(source='auto', target='en').translate(text[i:i+size])
        translated.append(chunk)
    return " ".join(translated)

def summarize_with_groq(text: str):
    """Send transcript to Groq (Llama 3.3 70B) and parse structured summary."""
    if len(text) > MAX_TRANSCRIPT_CHARS:
        text = text[:MAX_TRANSCRIPT_CHARS] + "\n\n[Transcript truncated — video exceeds length limit]"

    prompt = f"""You are a professional YouTube video summarizer. Analyze the transcript below and return a structured summary.

Return EXACTLY in this format with no extra text before or after:

SHORT_SUMMARY:
[2-3 sentence overview of the entire video]

DETAILED_SUMMARY:
[A thorough paragraph covering the main content, context, and flow of the video]

KEY_POINTS:
- [Point 1]
- [Point 2]
- [Point 3]
- [Point 4]
- [Point 5]

TAKEAWAYS:
- [Actionable insight 1]
- [Actionable insight 2]
- [Actionable insight 3]

Transcript:
{text}"""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500,
        temperature=0.3,
    )
    raw = response.choices[0].message.content

    def extract_section(tag, next_tag, text):
        pattern = rf"{tag}:\n(.*?)(?={next_tag}:|$)"
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else ""

    return {
        "short_summary":    extract_section("SHORT_SUMMARY",    "DETAILED_SUMMARY", raw) or "Summary not available.",
        "detailed_summary": extract_section("DETAILED_SUMMARY", "KEY_POINTS",       raw) or "Detailed summary not available.",
        "key_points":       extract_section("KEY_POINTS",       "TAKEAWAYS",        raw) or "- No key points found.",
        "takeaways":        extract_section("TAKEAWAYS",        "ZZZEND",           raw) or "- No takeaways found.",
    }

# ====== INPUT ======
col1, col2 = st.columns([5, 1])
with col1:
    url = st.text_input(
        "YouTube URL",
        placeholder="https://www.youtube.com/watch?v=...",
        label_visibility="collapsed"
    )
with col2:
    go = st.button("✨ Summarize")

# ====== MAIN LOGIC ======
if go:
    st.session_state.error = None
    for k in ["short_summary","detailed_summary","key_points","takeaways",
              "transcript_en","transcript_orig","orig_lang","video_id"]:
        st.session_state[k] = None

    vid = extract_video_id(url)

    if not vid:
        st.session_state.error = "❌ Invalid YouTube URL. Please paste a valid link."
    else:
        loader = st.empty()
        loader.markdown("""
        <div class="loader-wrap">
          <div class="bounce">🤖</div>
          <h3 style="color:#FF0000;font-family:'Bebas Neue',sans-serif;font-size:2rem;letter-spacing:2px;">
            AI is reading the video for you...
          </h3>
          <div class="spin">⚙️</div>
          <p style="color:#aaa;">This may take a moment for longer videos ☕</p>
        </div>""", unsafe_allow_html=True)

        try:
            transcript, lang = fetch_transcript(vid)

            if not transcript.strip():
                raise ValueError("Transcript is empty.")

            word_count = len(transcript.split())
            st.session_state.transcript_orig = transcript
            st.session_state.orig_lang = lang

            transcript_en = translate_to_en(transcript) if lang != "en" else transcript
            st.session_state.transcript_en = transcript_en

            result = summarize_with_groq(transcript_en)
            st.session_state.short_summary    = result["short_summary"]
            st.session_state.detailed_summary = result["detailed_summary"]
            st.session_state.key_points       = result["key_points"]
            st.session_state.takeaways        = result["takeaways"]
            st.session_state.video_id         = vid

            if word_count < 30:
                st.session_state.error = "⚠️ Very short transcript detected — summary may be limited."

        except TranscriptsDisabled:
            st.session_state.error = "🚫 Transcripts are disabled for this video."
        except NoTranscriptFound:
            st.session_state.error = "🚫 No transcript found for this video."
        except VideoUnavailable:
            st.session_state.error = "🚫 Video is unavailable, private, or has been removed."
        except Exception as e:
            st.session_state.error = f"⚠️ Something went wrong: {e}"
        finally:
            loader.empty()

# ====== OUTPUT ======
if st.session_state.error:
    st.error(st.session_state.error)

if st.session_state.short_summary:

    if st.session_state.video_id:
        st.image(
            f"https://img.youtube.com/vi/{st.session_state.video_id}/hqdefault.jpg",
            use_container_width=False, width=480
        )

    if st.session_state.orig_lang and st.session_state.orig_lang != "en":
        st.info(f"🌍 Original language detected: {st.session_state.orig_lang} — translated to English for summarization.")

    st.markdown(f"""
    <div class='card'>
        <h3>⚡ SHORT SUMMARY</h3>
        <p>{st.session_state.short_summary}</p>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class='card'>
        <h3>📖 DETAILED SUMMARY</h3>
        <p>{st.session_state.detailed_summary}</p>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class='card'>
        <h3>🎯 KEY POINTS</h3>
        <p>{st.session_state.key_points.replace(chr(10), '<br>')}</p>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class='card'>
        <h3>💡 ACTIONABLE TAKEAWAYS</h3>
        <p>{st.session_state.takeaways.replace(chr(10), '<br>')}</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### ⬇️ Downloads")
    full_text = f"""YOUTUBE VIDEO SUMMARY
=====================

SHORT SUMMARY:
{st.session_state.short_summary}

DETAILED SUMMARY:
{st.session_state.detailed_summary}

KEY POINTS:
{st.session_state.key_points}

TAKEAWAYS:
{st.session_state.takeaways}
"""
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("📄 Download Summary", full_text, file_name="summary.txt")
    with c2:
        st.download_button("📜 Download Transcript (EN)", st.session_state.transcript_en, file_name="transcript_en.txt")
    with c3:
        if st.session_state.orig_lang and st.session_state.orig_lang != "en":
            st.download_button(
                f"🌍 Download Original ({st.session_state.orig_lang})",
                st.session_state.transcript_orig,
                file_name=f"transcript_{st.session_state.orig_lang}.txt"
            )

    with st.expander("📜 View Full English Transcript"):
        st.write(st.session_state.transcript_en)

    if st.session_state.orig_lang and st.session_state.orig_lang != "en":
        with st.expander(f"🌍 View Original Transcript ({st.session_state.orig_lang})"):
            st.write(st.session_state.transcript_orig)

    st.divider()

    if st.button("🔄 Summarize Another Video"):
        for k in ["short_summary","detailed_summary","key_points","takeaways",
                  "transcript_en","transcript_orig","orig_lang","video_id","error"]:
            st.session_state[k] = None
        st.rerun()