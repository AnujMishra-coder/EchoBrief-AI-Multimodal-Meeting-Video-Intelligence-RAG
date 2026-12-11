import html
import os
import re
import tempfile
import time
import streamlit as st
from dotenv import load_dotenv
from utils.audio_processor import process_input, get_youtube_transcript
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

SAMPLE_TRANSCRIPT = """
Priya: Good morning everyone. Let's review our Q4 product launch timeline.
Rohan: The new checkout API is passing all integration tests. I'll deploy it to staging by Thursday evening.
Priya: Great. We decided to drop the legacy CSV export feature for v1 so we don't delay the release.
Ananya: Agreed. I'll update the onboarding docs and publish the release notes by Friday 5 PM.
Rohan: One open question—do we have final approval from legal on the updated data retention policy?
Priya: Not yet. I'll follow up with legal tomorrow morning. Also, we still need to decide whether to enable EU region failover before launch or in the January sprint.
Ananya: Sounds good. Let's sync again Monday at 10 AM to confirm go-live readiness.
"""

PIPELINE_STEPS = [
    ("audio",      "🔊", "Audio Processing"),
    ("transcript", "📝", "Transcription"),
    ("title",      "🏷️", "Title Generation"),
    ("summary",    "📋", "Summarisation"),
    ("extract",    "✨", "Key Extraction"),
    ("rag",        "🧠", "RAG Indexing"),
]

LOGO_SVG_LG = (
    '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 12V10M8 16V8M12 19V5M16 15V9M20 13V11" stroke="url(#ebGradLg)" stroke-width="2.4" stroke-linecap="round"/>'
    '<defs><linearGradient id="ebGradLg" x1="4" y1="5" x2="20" y2="19" gradientUnits="userSpaceOnUse">'
    '<stop stop-color="#c4b5fd"/><stop offset="1" stop-color="#22d3ee"/>'
    '</linearGradient></defs></svg>'
)

LOGO_SVG_SM = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 12V10M8 16V8M12 19V5M16 15V9M20 13V11" stroke="url(#ebGradSm)" stroke-width="2.5" stroke-linecap="round"/>'
    '<defs><linearGradient id="ebGradSm" x1="4" y1="5" x2="20" y2="19" gradientUnits="userSpaceOnUse">'
    '<stop stop-color="#c4b5fd"/><stop offset="1" stop-color="#22d3ee"/>'
    '</linearGradient></defs></svg>'
)

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EchoBrief AI — Meeting & Video Intelligence",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root Variables ── */
:root {
    --bg: #07070d;
    --surface: rgba(17, 17, 27, 0.72);
    --surface-solid: #11111b;
    --surface-2: rgba(26, 26, 40, 0.85);
    --border: rgba(255, 255, 255, 0.08);
    --border-bright: rgba(159, 103, 255, 0.45);
    --accent: #7c3aed;
    --accent-glow: #a78bfa;
    --accent-2: #06b6d4;
    --accent-3: #f472b6;
    --text: #f1f5f9;
    --text-soft: #cbd5e1;
    --text-muted: #7c85a6;
    --success: #10b981;
    --warning: #f59e0b;
    --danger: #f43f5e;
}

/* ── Global Reset ── */
html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
    overflow-x: hidden;
}

/* Make Streamlit top bar blend seamlessly */
header[data-testid="stHeader"] {
    background: rgba(7, 7, 13, 0.65) !important;
    backdrop-filter: blur(12px);
}

/* Subtle dot grid overlay */
.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: radial-gradient(rgba(167, 139, 250, 0.12) 1px, transparent 1px);
    background-size: 28px 28px;
    pointer-events: none;
    z-index: 0;
}

/* Ambient aurora glow */
.stApp::after {
    content: '';
    position: fixed;
    top: -15%;
    left: 15%;
    width: 70vw;
    height: 55vh;
    background:
        radial-gradient(circle at 25% 40%, rgba(124, 58, 237, 0.16), transparent 55%),
        radial-gradient(circle at 75% 30%, rgba(6, 182, 212, 0.12), transparent 55%),
        radial-gradient(circle at 50% 80%, rgba(244, 114, 182, 0.07), transparent 55%);
    filter: blur(60px);
    pointer-events: none;
    z-index: 0;
    animation: auroraFloat 14s ease-in-out infinite alternate;
}

@keyframes auroraFloat {
    0%   { transform: translate(0px, 0px) scale(1); }
    100% { transform: translate(24px, 18px) scale(1.06); }
}

.block-container {
    position: relative;
    z-index: 1;
    padding-top: 4.4rem !important;
    max-width: 1280px;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(14, 14, 24, 0.96) 0%, rgba(10, 10, 18, 0.98) 100%) !important;
    border-right: 1px solid var(--border) !important;
    backdrop-filter: blur(20px);
}

[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
    letter-spacing: -0.02em;
}

/* ── Hero & Brand Lockup ── */
.hero-wrap {
    margin-bottom: 1.5rem;
}

.hero-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.3rem 0.78rem;
    border-radius: 999px;
    background: rgba(124, 58, 237, 0.14);
    border: 1px solid rgba(167, 139, 250, 0.3);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--accent-glow);
    margin-bottom: 0.8rem;
}

.hero-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--accent-2);
    box-shadow: 0 0 10px var(--accent-2);
    animation: pulse 2s infinite;
}

.brand-row {
    display: flex;
    align-items: center;
    gap: 1rem;
}

.brand-logo {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.32), rgba(6, 182, 212, 0.25));
    border: 1px solid rgba(167, 139, 250, 0.45);
    box-shadow: 0 0 28px rgba(124, 58, 237, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.15);
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    margin-bottom: 0.25rem;
}

.sidebar-logo {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.32), rgba(6, 182, 212, 0.24));
    border: 1px solid rgba(167, 139, 250, 0.42);
    box-shadow: 0 0 18px rgba(124, 58, 237, 0.25);
}

.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2.1rem, 4.5vw, 3.3rem);
    font-weight: 800;
    line-height: 1.06;
    margin: 0;
    background: linear-gradient(120deg, #ffffff 10%, #c4b5fd 50%, #22d3ee 95%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.hero-sub {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 0.95rem;
    color: var(--text-muted);
    margin-top: 0.35rem;
}

/* ── Glass Cards ── */
.card {
    background: var(--surface);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.4rem 1.5rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
    box-shadow:
        0 10px 30px rgba(0, 0, 0, 0.35),
        inset 0 1px 0 rgba(255, 255, 255, 0.06);
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}

.card:hover {
    transform: translateY(-2px);
    border-color: rgba(167, 139, 250, 0.35);
    box-shadow:
        0 16px 40px rgba(0, 0, 0, 0.45),
        0 0 24px rgba(124, 58, 237, 0.12),
        inset 0 1px 0 rgba(255, 255, 255, 0.1);
}

.card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    opacity: 0.85;
}

.card-purple::before { background: linear-gradient(90deg, #8b5cf6, #ec4899); }
.card-green::before  { background: linear-gradient(90deg, #10b981, #06b6d4); }
.card-amber::before  { background: linear-gradient(90deg, #f59e0b, #fb7185); }
.card-cyan::before   { background: linear-gradient(90deg, #06b6d4, #6366f1); }

.card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.9rem;
}

.card-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--text-muted);
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.card-icon {
    width: 26px;
    height: 26px;
    border-radius: 8px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

.card-content {
    font-size: 0.92rem;
    line-height: 1.72;
    color: var(--text-soft);
}

.card-content ul {
    margin: 0.35rem 0 0 0;
    padding-left: 1.15rem;
}

.card-content li {
    margin-bottom: 0.45rem;
}

.card-content li::marker {
    color: var(--accent-glow);
}

.card-content strong {
    color: var(--text);
    font-weight: 600;
}

/* ── Session Banner ── */
.session-banner {
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.16) 0%, rgba(17, 17, 27, 0.85) 55%, rgba(6, 182, 212, 0.12) 100%);
    backdrop-filter: blur(20px);
    border: 1px solid rgba(167, 139, 250, 0.28);
    border-radius: 18px;
    padding: 1.5rem 1.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.session-title-text {
    font-family: 'Syne', sans-serif;
    font-size: clamp(1.3rem, 2.5vw, 1.85rem);
    font-weight: 700;
    color: #ffffff;
    margin: 0.35rem 0 0.9rem 0;
    line-height: 1.25;
}

.meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    align-items: center;
}

.meta-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    color: var(--text-soft);
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 999px;
    padding: 0.25rem 0.75rem;
}

/* ── Badges ── */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.24rem 0.7rem;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 500;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.badge-purple { background: rgba(124, 58, 237, 0.18); color: #c4b5fd; border: 1px solid rgba(167, 139, 250, 0.35); }
.badge-cyan   { background: rgba(6, 182, 212, 0.15);  color: #67e8f9; border: 1px solid rgba(6, 182, 212, 0.35); }
.badge-green  { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); }
.badge-amber  { background: rgba(245, 158, 11, 0.15); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.35); }

/* ── Stateful Workspace Pill Nav (scoped only to Workspace View) ── */
div[role="radiogroup"][aria-label="Workspace View"] {
    display: inline-flex !important;
    flex-direction: row !important;
    flex-wrap: wrap;
    gap: 0.4rem;
    background: rgba(17, 17, 27, 0.72);
    padding: 0.38rem;
    border-radius: 14px;
    border: 1px solid var(--border);
    margin-bottom: 1.15rem;
}

div[role="radiogroup"][aria-label="Workspace View"] > label {
    background: transparent;
    border-radius: 10px;
    padding: 0.48rem 1.1rem !important;
    margin: 0 !important;
    cursor: pointer;
    transition: all 0.2s ease;
    border: 1px solid transparent;
}

div[role="radiogroup"][aria-label="Workspace View"] > label > div:first-child {
    display: none !important;
}

div[role="radiogroup"][aria-label="Workspace View"] > label p {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    color: var(--text-muted) !important;
    margin: 0 !important;
}

div[role="radiogroup"][aria-label="Workspace View"] > label:hover p {
    color: #ffffff !important;
}

div[role="radiogroup"][aria-label="Workspace View"] > label:has(input:checked) {
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.38), rgba(6, 182, 212, 0.26));
    border-color: rgba(167, 139, 250, 0.4);
    box-shadow: 0 4px 16px rgba(124, 58, 237, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.15);
}

div[role="radiogroup"][aria-label="Workspace View"] > label:has(input:checked) p {
    color: #ffffff !important;
}

/* ── Inputs & Buttons ── */
.stTextInput > div > div > input,
.stSelectbox > div > div {
    background: var(--surface-2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    padding: 0.55rem 0.85rem !important;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.stTextInput > div > div > input:focus {
    border-color: var(--accent-glow) !important;
    box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.22) !important;
}

[data-testid="stFileUploaderDropzone"] {
    background: rgba(26, 26, 40, 0.55) !important;
    border: 1px dashed rgba(167, 139, 250, 0.35) !important;
    border-radius: 12px !important;
}

/* Primary Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 55%, #0891b2 100%) !important;
    background-size: 160% 160% !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    border-radius: 10px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.06em !important;
    padding: 0.62rem 1.35rem !important;
    text-transform: uppercase !important;
    transition: all 0.25s ease !important;
    box-shadow: 0 6px 20px rgba(124, 58, 237, 0.32) !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    transform: translateY(-2px) !important;
    background-position: right center !important;
    box-shadow: 0 10px 28px rgba(124, 58, 237, 0.5) !important;
}

/* Secondary & Download Buttons */
.stButton > button[kind="secondary"],
.stDownloadButton > button {
    background: rgba(26, 26, 40, 0.85) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-soft) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.82rem !important;
    text-transform: none !important;
    letter-spacing: 0.01em !important;
    box-shadow: none !important;
    border-radius: 999px !important;
    padding: 0.48rem 1rem !important;
    white-space: nowrap !important;
}

.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {
    border-color: var(--border-bright) !important;
    color: #ffffff !important;
    background: rgba(124, 58, 237, 0.16) !important;
    transform: translateY(-1px) !important;
}

/* ── Progress / Status ── */
.status-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.58rem 0.85rem;
    background: rgba(255, 255, 255, 0.03);
    border-radius: 10px;
    margin: 0.38rem 0;
    border: 1px solid var(--border);
    font-size: 0.8rem;
    transition: border-color 0.2s, background 0.2s;
}

.status-bar.is-active {
    border-color: rgba(167, 139, 250, 0.5);
    background: rgba(124, 58, 237, 0.14);
}

.status-bar.is-done {
    border-color: rgba(16, 185, 129, 0.28);
}

.status-left {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}

.status-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.dot-active  { background: var(--accent-glow); box-shadow: 0 0 10px var(--accent-glow); animation: pulse 1.2s infinite; }
.dot-done    { background: var(--success); box-shadow: 0 0 8px rgba(16, 185, 129, 0.6); }
.dot-pending { background: rgba(255, 255, 255, 0.16); }

@keyframes pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50%      { opacity: 0.45; transform: scale(0.85); }
}

.stepper-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 0.7rem;
    margin-top: 0.9rem;
}

/* ── Chat ── */
.chat-container {
    background: var(--surface);
    backdrop-filter: blur(16px);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.35rem;
    max-height: 460px;
    overflow-y: auto;
    margin-bottom: 1rem;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

.chat-msg {
    margin-bottom: 1.1rem;
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
}

.chat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    font-weight: 500;
    letter-spacing: 0.12em;
    text-transform: uppercase;
}

.chat-bubble {
    display: inline-block;
    padding: 0.8rem 1.1rem;
    border-radius: 14px;
    font-size: 0.9rem;
    line-height: 1.65;
    max-width: 82%;
}

.user-label  { color: var(--accent-glow); }
.bot-label   { color: var(--accent-2); }

.user-bubble {
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.28), rgba(79, 70, 229, 0.22));
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-bottom-right-radius: 4px;
    align-self: flex-end;
    color: #ffffff;
}

.bot-bubble {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(6, 182, 212, 0.26);
    border-bottom-left-radius: 4px;
    align-self: flex-start;
    color: var(--text-soft);
}

/* ── Transcript Box ── */
.transcript-box {
    background: rgba(10, 10, 18, 0.8);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.35rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    line-height: 1.85;
    max-height: 440px;
    overflow-y: auto;
    color: var(--text-soft);
    word-break: break-word;
}

.speaker-tag {
    color: var(--accent-2);
    font-weight: 600;
}

/* ── Empty State Feature Grid ── */
.empty-hero {
    text-align: center;
    padding: 2.6rem 1.5rem 2rem;
}

.empty-orb {
    width: 78px;
    height: 78px;
    margin: 0 auto 1.25rem;
    border-radius: 22px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.28), rgba(6, 182, 212, 0.22));
    border: 1px solid rgba(167, 139, 250, 0.4);
    box-shadow: 0 0 40px rgba(124, 58, 237, 0.28);
}

.feature-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    max-width: 920px;
    margin: 2rem auto 0;
    text-align: left;
}

@media (max-width: 768px) {
    .feature-grid { grid-template-columns: 1fr; }
}

/* ── Misc Overrides ── */
hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
    margin: 1.5rem 0 !important;
}

[data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}

[data-testid="stMarkdownContainer"] p { color: var(--text-soft) !important; }
label { color: var(--text-muted) !important; font-size: 0.8rem !important; }

/* Custom scrollbar */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.14); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent-glow); }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────────
for key, default in {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
    "active_view": "overview",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ─── Helpers ────────────────────────────────────────────────────────────────────
def format_card_html(text: str) -> str:
    """Safely convert plain text / simple markdown bullets & bold into clean HTML."""
    if not text:
        return '<span style="color:var(--text-muted)">None detected.</span>'
    escaped = html.escape(str(text).strip())
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)

    lines = escaped.splitlines()
    out = []
    in_list = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if re.match(r"^([-•*]|\d+\.)\s+", stripped):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = re.sub(r"^([-•*]|\d+\.)\s+", "", stripped)
            out.append(f"<li>{item}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p style='margin:0 0 0.55rem 0;'>{stripped}</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def format_transcript_html(text: str) -> str:
    """Highlight speaker prefixes like 'Priya:' and keep line breaks safe in HTML."""
    escaped = html.escape(text.strip())
    highlighted = re.sub(
        r"(?m)^([A-Za-z][A-Za-z0-9 _.-]{0,24}:)",
        r'<span class="speaker-tag">\1</span>',
        escaped,
    )
    return highlighted.replace("\n", "<br>")


def build_markdown_brief(r: dict) -> str:
    return (
        f"# {r['title']}\n\n"
        f"## Summary\n{r['summary']}\n\n"
        f"## Action Items\n{r['action_items']}\n\n"
        f"## Key Decisions\n{r['key_decisions']}\n\n"
        f"## Open Questions\n{r['open_questions']}\n\n"
        f"---\n## Full Transcript\n{r['transcript']}\n"
    )


def render_step_bar(label: str, key: str, icon: str) -> str:
    state = st.session_state.pipeline_steps.get(key, "pending")
    dot_cls = {"active": "dot-active", "done": "dot-done"}.get(state, "dot-pending")
    bar_cls = {"active": "is-active", "done": "is-done"}.get(state, "")
    status_txt = {"active": "Running", "done": "✓", "pending": "—"}.get(state, "—")
    return (
        f'<div class="status-bar {bar_cls}">'
        f'<div class="status-left"><div class="status-dot {dot_cls}"></div><span>{icon} {label}</span></div>'
        f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:0.68rem;color:var(--text-muted)">{status_txt}</span>'
        f'</div>'
    )


def render_live_pipeline(placeholder):
    cards_html = "".join(
        render_step_bar(label, key, icon) for key, icon, label in PIPELINE_STEPS
    )
    placeholder.markdown(
        '<div class="card card-purple">'
        '<div class="card-header">'
        '<div class="card-title"><span class="card-icon">⚡</span> Live Analysis Pipeline</div>'
        '<span class="badge badge-purple">Processing</span>'
        '</div>'
        f'<div class="stepper-grid">{cards_html}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def run_chat_query(rag_chain, question: str):
    with st.spinner("Searching transcript & generating answer…"):
        answer = ask_question(rag_chain, question)
    st.session_state.chat_history.append({"role": "user", "content": question})
    st.session_state.chat_history.append({"role": "assistant", "content": answer})


# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">'
        f'<div class="sidebar-logo">{LOGO_SVG_SM}</div>'
        '<div>'
        '<div class="hero-title" style="font-size:1.35rem;line-height:1.1">EchoBrief AI</div>'
        '<div style="font-family:\'JetBrains Mono\',monospace;font-size:0.64rem;color:var(--text-muted);letter-spacing:0.14em;text-transform:uppercase;margin-top:0.15rem">Meeting Intelligence</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")

    st.markdown('<span class="badge badge-purple">Input Source</span>', unsafe_allow_html=True)
    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)

    input_mode = st.radio(
        "Source Type",
        ["Upload File", "YouTube URL", "Sample Meeting"],
        label_visibility="collapsed",
    )
    uploaded_file = None
    source = ""

    if input_mode == "Upload File":
        uploaded_file = st.file_uploader(
            "Upload Audio/Video",
            type=["mp3", "wav", "mp4", "m4a"],
        )
        language = st.selectbox("Spoken Language", ["english", "hinglish"], index=0)
    elif input_mode == "YouTube URL":
        source = st.text_input("YouTube URL", placeholder="https://youtube.com/watch?v=...")
        language = "english"
    else:
        st.caption("Instant demo using a preloaded Q4 product launch meeting transcript.")
        language = "english"

    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
    run_btn = st.button("⚡ Analyse Meeting", use_container_width=True)

    if st.session_state.pipeline_done:
        st.markdown("---")
        st.markdown('<span class="badge badge-green">Pipeline Complete</span>', unsafe_allow_html=True)
        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
        sidebar_steps = "".join(
            render_step_bar(label, step, icon) for step, icon, label in PIPELINE_STEPS
        )
        st.markdown(sidebar_steps, unsafe_allow_html=True)

# ─── Main Area Header ───────────────────────────────────────────────────────────
st.markdown(
    '<div class="hero-wrap">'
    '<div class="hero-pill"><span class="hero-pill-dot"></span>AI Meeting &amp; Video Intelligence</div>'
    '<div class="brand-row">'
    f'<div class="brand-logo">{LOGO_SVG_LG}</div>'
    '<div>'
    '<div class="hero-title">EchoBrief AI</div>'
    '<div class="hero-sub">Turn meetings, audio recordings &amp; YouTube videos into crisp briefs, action items, and RAG Q&amp;A.</div>'
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

# ── Run Pipeline ────────────────────────────────────────────────────────────────
if run_btn:
    if input_mode == "Upload File" and uploaded_file is None:
        st.error("Please upload an audio or video file.")
    elif input_mode == "YouTube URL" and not source.strip():
        st.error("Please enter a YouTube URL.")
    else:
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.active_view = "overview"
        st.session_state.pipeline_steps = {k: "pending" for k, _, _ in PIPELINE_STEPS}

        progress_placeholder = st.empty()
        temp_path = None

        def update_step(key, state):
            st.session_state.pipeline_steps[key] = state
            render_live_pipeline(progress_placeholder)

        try:
            render_live_pipeline(progress_placeholder)

            if input_mode == "Upload File":
                suffix = os.path.splitext(uploaded_file.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uploaded_file.read())
                    temp_path = tmp.name

                update_step("audio", "active")
                chunks = process_input(temp_path)
                update_step("audio", "done")

                update_step("transcript", "active")
                transcript = transcribe_all(chunks, language)
                update_step("transcript", "done")

            elif input_mode == "YouTube URL":
                update_step("audio", "done")
                update_step("transcript", "active")
                transcript = get_youtube_transcript(source.strip())
                update_step("transcript", "done")

            else:
                update_step("audio", "done")
                update_step("transcript", "done")
                transcript = SAMPLE_TRANSCRIPT.strip()

            update_step("title", "active")
            title = generate_title(transcript)
            update_step("title", "done")

            update_step("summary", "active")
            summary = summarize(transcript)
            update_step("summary", "done")

            update_step("extract", "active")
            action_items = extract_action_items(transcript)
            decisions    = extract_key_decisions(transcript)
            questions    = extract_questions(transcript)
            update_step("extract", "done")

            update_step("rag", "active")
            rag_chain = build_rag_chain(transcript)
            update_step("rag", "done")

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            st.session_state.pipeline_done = True
            time.sleep(0.35)
            progress_placeholder.empty()
            st.rerun()

        except Exception as e:
            for k, _, _ in PIPELINE_STEPS:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            progress_placeholder.error(f"❌ Error: {e}")

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

# ── Results Dashboard ───────────────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result
    word_count = len(r["transcript"].split())
    est_minutes = max(1, round(word_count / 145))

    # Hero Session Banner + Download Action
    banner_col, dl_col = st.columns([4.5, 1.5], vertical_alignment="center")
    with banner_col:
        st.markdown(
            '<div class="session-banner">'
            '<span class="badge badge-purple">📌 Analysed Session</span>'
            f'<div class="session-title-text">{html.escape(str(r["title"]))}</div>'
            '<div class="meta-row">'
            f'<span class="meta-pill">📝 {word_count:,} words</span>'
            f'<span class="meta-pill">⏱️ ~{est_minutes} min spoken</span>'
            '<span class="meta-pill">🧠 RAG Ready</span>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    with dl_col:
        st.download_button(
            label="⬇️ Export Brief",
            data=build_markdown_brief(r),
            file_name="meeting_brief.md",
            mime="text/markdown",
            use_container_width=True,
        )

    # Stateful Navigation Bar (stays locked on Chat after every rerun)
    msg_count = len(st.session_state.chat_history) // 2
    nav_labels = {
        "overview": "✨ Insights Overview",
        "chat": f"💬 Ask Meeting ({msg_count})",
        "transcript": "📝 Full Transcript",
    }
    active_view = st.radio(
        "Workspace View",
        options=["overview", "chat", "transcript"],
        format_func=lambda k: nav_labels[k],
        horizontal=True,
        label_visibility="collapsed",
        key="active_view",
    )

    # ── View 1: Insights Bento Grid ──────────────────────────────────────────
    if active_view == "overview":
        st.markdown(
            '<div class="card card-purple">'
            '<div class="card-header">'
            '<div class="card-title"><span class="card-icon">📋</span> Executive Summary</div>'
            '<span class="badge badge-purple">Overview</span>'
            '</div>'
            f'<div class="card-content">{format_card_html(r["summary"])}</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.markdown(
                '<div class="card card-green" style="height:100%">'
                '<div class="card-header">'
                '<div class="card-title"><span class="card-icon">✅</span> Action Items</div>'
                '<span class="badge badge-green">Tasks</span>'
                '</div>'
                f'<div class="card-content">{format_card_html(r["action_items"])}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        with c2:
            st.markdown(
                '<div class="card card-amber" style="height:100%">'
                '<div class="card-header">'
                '<div class="card-title"><span class="card-icon">🔑</span> Key Decisions</div>'
                '<span class="badge badge-amber">Agreed</span>'
                '</div>'
                f'<div class="card-content">{format_card_html(r["key_decisions"])}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        with c3:
            st.markdown(
                '<div class="card card-cyan" style="height:100%">'
                '<div class="card-header">'
                '<div class="card-title"><span class="card-icon">❓</span> Open Questions</div>'
                '<span class="badge badge-cyan">Follow-Up</span>'
                '</div>'
                f'<div class="card-content">{format_card_html(r["open_questions"])}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

    # ── View 2: Interactive RAG Chat ─────────────────────────────────────────
    elif active_view == "chat":
        st.markdown(
            '<div style="font-size:0.78rem;color:var(--text-muted);margin-bottom:0.5rem">Quick prompts:</div>',
            unsafe_allow_html=True,
        )
        q_cols = st.columns(3, gap="small")
        quick_prompts = [
            "Who is responsible for each action item?",
            "What are the main risks or blockers?",
            "Draft a short follow-up email from this meeting.",
        ]
        for col, prompt in zip(q_cols, quick_prompts):
            with col:
                if st.button(f"✦ {prompt}", key=f"qp_{prompt}", type="secondary", use_container_width=True):
                    run_chat_query(r["rag_chain"], prompt)
                    st.rerun()

        st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)

        if st.session_state.chat_history:
            chat_parts = ['<div class="chat-container">']
            for msg in st.session_state.chat_history:
                if msg["role"] == "user":
                    chat_parts.append(
                        '<div class="chat-msg" style="align-items:flex-end">'
                        '<span class="chat-label user-label">You</span>'
                        f'<div class="chat-bubble user-bubble">{html.escape(msg["content"])}</div>'
                        '</div>'
                    )
                else:
                    chat_parts.append(
                        '<div class="chat-msg" style="align-items:flex-start">'
                        '<span class="chat-label bot-label">🤖 Assistant</span>'
                        f'<div class="chat-bubble bot-bubble">{format_card_html(msg["content"])}</div>'
                        '</div>'
                    )
            chat_parts.append("</div>")
            st.markdown("".join(chat_parts), unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="card" style="text-align:center;padding:2.4rem 1.5rem">'
                '<div style="font-size:2.1rem;margin-bottom:0.5rem">💬</div>'
                '<div style="font-family:\'Syne\',sans-serif;font-weight:700;font-size:1.05rem;color:var(--text)">'
                'Ask anything about this meeting'
                '</div>'
                '<div style="color:var(--text-muted);font-size:0.85rem;margin-top:0.35rem">'
                'Click a quick prompt above or type your own question below.'
                '</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        with st.form("rag_chat_form", clear_on_submit=True):
            chat_col1, chat_col2 = st.columns([5.2, 1], gap="small")
            with chat_col1:
                user_input = st.text_input(
                    "Your question",
                    placeholder="Ask about decisions, deadlines, owners…",
                    label_visibility="collapsed",
                )
            with chat_col2:
                send_btn = st.form_submit_button("Send →", use_container_width=True)

        if send_btn and user_input.strip():
            run_chat_query(r["rag_chain"], user_input.strip())
            st.rerun()

        if st.session_state.chat_history:
            if st.button("🗑️ Clear Conversation", type="secondary"):
                st.session_state.chat_history = []
                st.rerun()

    # ── View 3: Full Transcript ──────────────────────────────────────────────
    elif active_view == "transcript":
        st.markdown(
            '<div class="card card-cyan">'
            '<div class="card-header">'
            '<div class="card-title"><span class="card-icon">📝</span> Full Transcript</div>'
            f'<span class="badge badge-cyan">{word_count:,} Words</span>'
            '</div>'
            f'<div class="transcript-box">{format_transcript_html(r["transcript"])}</div>'
            '</div>',
            unsafe_allow_html=True,
        )

# ── Empty State ─────────────────────────────────────────────────────────────────
else:
    st.markdown(
        '<div class="empty-hero">'
        f'<div class="empty-orb">{LOGO_SVG_LG}</div>'
        '<div style="font-family:\'Syne\',sans-serif;font-size:1.75rem;font-weight:800;color:#fff;margin-bottom:0.55rem">'
        'Ready to Decode Your Next Meeting'
        '</div>'
        '<div style="color:var(--text-muted);font-size:0.92rem;max-width:480px;margin:0 auto;line-height:1.7">'
        'Upload an audio or video file, paste a YouTube link, or try the '
        '<strong style="color:var(--text)">Sample Meeting</strong> from the sidebar to see the full pipeline in action.'
        '</div>'
        '<div class="feature-grid">'
        '<div class="card card-purple">'
        '<div class="card-title"><span class="card-icon">🎙️</span> Smart Transcription</div>'
        '<div class="card-content" style="font-size:0.84rem">Supports MP3, WAV, MP4, M4A, YouTube links, and English / Hinglish speech.</div>'
        '</div>'
        '<div class="card card-green">'
        '<div class="card-title"><span class="card-icon">✨</span> Structured Extraction</div>'
        '<div class="card-content" style="font-size:0.84rem">Automatically separates executive summaries, action items, decisions, and open questions.</div>'
        '</div>'
        '<div class="card card-cyan">'
        '<div class="card-title"><span class="card-icon">🧠</span> Conversational RAG</div>'
        '<div class="card-content" style="font-size:0.84rem">Chat directly with your transcript to verify owners, dates, or draft follow-up emails.</div>'
        '</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )
