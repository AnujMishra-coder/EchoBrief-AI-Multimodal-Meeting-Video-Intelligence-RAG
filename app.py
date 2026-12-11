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

:root {
    --bg: #07070d;
    --surface: rgba(17, 17, 27, 0.76);
    --surface-2: rgba(25, 25, 39, 0.88);
    --border: rgba(255, 255, 255, 0.08);
    --border-bright: rgba(167, 139, 250, 0.45);
    --accent: #7c3aed;
    --accent-glow: #a78bfa;
    --accent-2: #06b6d4;
    --accent-3: #f472b6;
    --text: #f8fafc;
    --text-soft: #cbd5e1;
    --text-muted: #7c85a6;
    --success: #10b981;
    --warning: #f59e0b;
}

/* ── Global Reset & Ambient Backdrop ── */
html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
    overflow-x: hidden;
}

header[data-testid="stHeader"] {
    background: rgba(7, 7, 13, 0.68) !important;
    backdrop-filter: blur(12px);
}

.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: radial-gradient(rgba(167, 139, 250, 0.11) 1px, transparent 1px);
    background-size: 28px 28px;
    pointer-events: none;
    z-index: 0;
}

.stApp::after {
    content: '';
    position: fixed;
    top: -18%;
    left: 12%;
    width: 76vw;
    height: 55vh;
    background:
        radial-gradient(circle at 25% 40%, rgba(124, 58, 237, 0.16), transparent 55%),
        radial-gradient(circle at 75% 30%, rgba(6, 182, 212, 0.12), transparent 55%),
        radial-gradient(circle at 50% 80%, rgba(244, 114, 182, 0.06), transparent 55%);
    filter: blur(64px);
    pointer-events: none;
    z-index: 0;
    animation: auroraFloat 16s ease-in-out infinite alternate;
}

@keyframes auroraFloat {
    0%   { transform: translate(0px, 0px) scale(1); }
    100% { transform: translate(22px, 16px) scale(1.05); }
}

.block-container {
    position: relative;
    z-index: 1;
    padding-top: 4.2rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1400px;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(14, 14, 24, 0.97) 0%, rgba(9, 9, 16, 0.99) 100%) !important;
    border-right: 1px solid var(--border) !important;
    backdrop-filter: blur(20px);
}

[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 0.72rem;
    margin-bottom: 0.25rem;
}

.sidebar-logo {
    width: 40px;
    height: 40px;
    border-radius: 12px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.34), rgba(6, 182, 212, 0.24));
    border: 1px solid rgba(167, 139, 250, 0.44);
    box-shadow: 0 0 18px rgba(124, 58, 237, 0.26);
}

.sidebar-footer {
    margin-top: 1.5rem;
    padding-top: 0.9rem;
    border-top: 1px solid var(--border);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--text-muted) !important;
    letter-spacing: 0.06em;
}

/* ── Typography ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
    letter-spacing: -0.02em;
}

.brand-gradient {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    background: linear-gradient(120deg, #ffffff 10%, #c4b5fd 52%, #22d3ee 95%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

/* ── Landing Hero ── */
.landing-hero {
    text-align: center;
    padding: 1.6rem 1rem 1.2rem;
}

.hero-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.32rem 0.85rem;
    border-radius: 999px;
    background: rgba(124, 58, 237, 0.14);
    border: 1px solid rgba(167, 139, 250, 0.32);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--accent-glow);
    margin-bottom: 1.15rem;
}

.hero-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--accent-2);
    box-shadow: 0 0 10px var(--accent-2);
    animation: pulse 2s infinite;
}

.hero-orb {
    width: 72px;
    height: 72px;
    margin: 0 auto 1.15rem;
    border-radius: 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.3), rgba(6, 182, 212, 0.24));
    border: 1px solid rgba(167, 139, 250, 0.45);
    box-shadow: 0 0 42px rgba(124, 58, 237, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.16);
}

.hero-title-lg {
    font-size: clamp(2.3rem, 5vw, 3.6rem);
    line-height: 1.06;
    margin: 0;
}

.hero-sub-lg {
    font-size: 1rem;
    color: var(--text-muted);
    max-width: 560px;
    margin: 0.7rem auto 0;
    line-height: 1.65;
}

/* Workflow Strip */
.workflow-strip {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    max-width: 960px;
    margin: 1.6rem auto 0;
    text-align: left;
}

@media (max-width: 768px) {
    .workflow-strip { grid-template-columns: 1fr; }
}

.step-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--accent-2);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 0.45rem;
}

/* ── Session Command Bar (Active Workspace Top) ── */
.session-banner {
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.16) 0%, rgba(17, 17, 27, 0.88) 55%, rgba(6, 182, 212, 0.12) 100%);
    backdrop-filter: blur(20px);
    border: 1px solid rgba(167, 139, 250, 0.28);
    border-radius: 18px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1.15rem;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.session-top-row {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    margin-bottom: 0.45rem;
    flex-wrap: wrap;
}

.session-title-text {
    font-family: 'Syne', sans-serif;
    font-size: clamp(1.25rem, 2.2vw, 1.7rem);
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.75rem 0;
    line-height: 1.25;
}

.meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    align-items: center;
}

.meta-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.71rem;
    color: var(--text-soft);
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 999px;
    padding: 0.22rem 0.7rem;
}

/* ── Glass Cards ── */
.card {
    background: var(--surface);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.3rem 1.45rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
    box-shadow:
        0 10px 30px rgba(0, 0, 0, 0.34),
        inset 0 1px 0 rgba(255, 255, 255, 0.06);
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}

.card:hover {
    transform: translateY(-2px);
    border-color: rgba(167, 139, 250, 0.34);
    box-shadow:
        0 16px 38px rgba(0, 0, 0, 0.44),
        0 0 22px rgba(124, 58, 237, 0.11),
        inset 0 1px 0 rgba(255, 255, 255, 0.09);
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
    margin-bottom: 0.8rem;
}

.card-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.71rem;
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
    font-size: 0.84rem;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

.card-content {
    font-size: 0.9rem;
    line-height: 1.7;
    color: var(--text-soft);
}

.card-content ul {
    margin: 0.3rem 0 0 0;
    padding-left: 1.15rem;
}

.card-content li {
    margin-bottom: 0.42rem;
}

.card-content li::marker {
    color: var(--accent-glow);
}

.card-content strong {
    color: var(--text);
    font-weight: 600;
}

/* ── Badges ── */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.22rem 0.68rem;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    font-weight: 500;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.badge-purple { background: rgba(124, 58, 237, 0.18); color: #c4b5fd; border: 1px solid rgba(167, 139, 250, 0.35); }
.badge-cyan   { background: rgba(6, 182, 212, 0.15);  color: #67e8f9; border: 1px solid rgba(6, 182, 212, 0.35); }
.badge-green  { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.35); }
.badge-amber  { background: rgba(245, 158, 11, 0.15); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.35); }

/* ── Chat Copilot Panel ── */
.chat-panel-header {
    background: var(--surface);
    backdrop-filter: blur(18px);
    border: 1px solid rgba(6, 182, 212, 0.28);
    border-radius: 14px;
    padding: 0.85rem 1.1rem;
    margin-bottom: 0.65rem;
    position: relative;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.chat-panel-header::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, #06b6d4, #8b5cf6);
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(11, 11, 20, 0.8) !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    backdrop-filter: blur(16px);
}

[data-testid="stChatMessage"] {
    background: rgba(255, 255, 255, 0.035) !important;
    border: 1px solid rgba(255, 255, 255, 0.07) !important;
    border-radius: 14px !important;
    padding: 0.72rem 0.95rem !important;
    margin-bottom: 0.5rem !important;
}

[data-testid="stChatMessage"] p {
    font-size: 0.875rem !important;
    line-height: 1.62 !important;
    color: var(--text-soft) !important;
}

[data-testid="stChatInput"] {
    background: transparent !important;
    margin-top: 0.35rem;
}

[data-testid="stChatInput"] > div {
    background: var(--surface-2) !important;
    border: 1px solid rgba(167, 139, 250, 0.32) !important;
    border-radius: 12px !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.28);
}

[data-testid="stChatInput"] textarea {
    color: var(--text) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 0.88rem !important;
}

/* ── Expander (Full Transcript) ── */
[data-testid="stExpander"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 16px !important;
    overflow: hidden;
}

[data-testid="stExpander"] summary {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--text-soft) !important;
    padding: 0.9rem 1.25rem !important;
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

.stButton > button {
    background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 55%, #0891b2 100%) !important;
    background-size: 160% 160% !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    border-radius: 10px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.84rem !important;
    letter-spacing: 0.05em !important;
    padding: 0.6rem 1.25rem !important;
    text-transform: uppercase !important;
    transition: all 0.24s ease !important;
    box-shadow: 0 6px 20px rgba(124, 58, 237, 0.32) !important;
}

.stButton > button:hover {
    transform: translateY(-2px) !important;
    background-position: right center !important;
    box-shadow: 0 10px 28px rgba(124, 58, 237, 0.5) !important;
}

.stButton > button[kind="secondary"],
.stDownloadButton > button {
    background: rgba(24, 24, 38, 0.88) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-soft) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.8rem !important;
    text-transform: none !important;
    letter-spacing: 0.01em !important;
    box-shadow: none !important;
    border-radius: 10px !important;
    padding: 0.48rem 0.9rem !important;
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
    padding: 0.54rem 0.82rem;
    background: rgba(255, 255, 255, 0.03);
    border-radius: 10px;
    margin: 0.35rem 0;
    border: 1px solid var(--border);
    font-size: 0.78rem;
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
    gap: 0.55rem;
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
    gap: 0.65rem;
    margin-top: 0.85rem;
}

/* ── Transcript Box ── */
.transcript-box {
    background: rgba(10, 10, 18, 0.82);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.25rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    line-height: 1.85;
    max-height: 360px;
    overflow-y: auto;
    color: var(--text-soft);
    word-break: break-word;
}

.speaker-tag {
    color: var(--accent-2);
    font-weight: 600;
}

hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
    margin: 1.25rem 0 !important;
}

[data-testid="stMarkdownContainer"] p { color: var(--text-soft) !important; }
label { color: var(--text-muted) !important; font-size: 0.8rem !important; }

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
    "pipeline_done": False,
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ─── Helpers ────────────────────────────────────────────────────────────────────
def format_card_html(text: str) -> str:
    """Safely convert plain text / markdown bullets & bold into clean HTML."""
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
    """Highlight speaker prefixes like 'Priya:' and preserve line breaks safely."""
    escaped = html.escape(text.strip())
    highlighted = re.sub(
        r"(?m)^([A-Za-z][A-Za-z0-9 _.-]{0,24}:)",
        r'<span class="speaker-tag">\1</span>',
        escaped,
    )
    return highlighted.replace("\n", "<br>")


def count_speakers(text: str) -> int:
    speakers = re.findall(r"(?m)^([A-Za-z][A-Za-z0-9 _.-]{0,24}):", text.strip())
    return len(set(s.strip().lower() for s in speakers))


def build_markdown_brief(r: dict) -> str:
    return (
        f"# {r['title']}\n\n"
        f"## Executive Summary\n{r['summary']}\n\n"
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


def execute_pipeline(mode: str, uploaded_file=None, source_url: str = "", language: str = "english"):
    st.session_state.pipeline_done = False
    st.session_state.result = None
    st.session_state.chat_history = []
    st.session_state.pipeline_steps = {k: "pending" for k, _, _ in PIPELINE_STEPS}

    progress_placeholder = st.empty()
    temp_path = None

    def update_step(key, state):
        st.session_state.pipeline_steps[key] = state
        render_live_pipeline(progress_placeholder)

    try:
        render_live_pipeline(progress_placeholder)

        if mode == "Upload File":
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

        elif mode == "YouTube URL":
            update_step("audio", "done")
            update_step("transcript", "active")
            transcript = get_youtube_transcript(source_url.strip())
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
        decisions = extract_key_decisions(transcript)
        questions = extract_questions(transcript)
        update_step("extract", "done")

        update_step("rag", "active")
        rag_chain = build_rag_chain(transcript)
        update_step("rag", "done")

        st.session_state.result = {
            "title": title,
            "source_label": mode,
            "transcript": transcript,
            "summary": summary,
            "action_items": action_items,
            "key_decisions": decisions,
            "open_questions": questions,
            "rag_chain": rag_chain,
        }
        st.session_state.pipeline_done = True
        time.sleep(0.3)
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


# ─── Isolated Live RAG Chat Fragment (zero full-page reruns, auto-scrolls) ──────
@st.fragment
def render_chat_panel():
    r = st.session_state.result
    if not r:
        return

    msg_count = len(st.session_state.chat_history) // 2

    hdr_col, clr_col = st.columns([4.2, 1.3], vertical_alignment="center")
    with hdr_col:
        st.markdown(
            '<div class="chat-panel-header" style="margin-bottom:0">'
            '<div class="card-title" style="margin:0"><span class="card-icon">💬</span> Meeting Copilot</div>'
            f'<span class="badge badge-cyan">{msg_count} Q&amp;A</span>'
            '</div>',
            unsafe_allow_html=True,
        )
    with clr_col:
        if st.button(
            "🗑️ Clear",
            key="clear_rag_chat",
            type="secondary",
            use_container_width=True,
            disabled=msg_count == 0,
        ):
            st.session_state.chat_history = []
            st.rerun(scope="fragment")

    st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)

    quick_prompts = [
        "Who owns each action item and deadline?",
        "What are the main open risks or blockers?",
        "Draft a concise follow-up email from this meeting.",
    ]
    pending_prompt = None

    chat_box = st.container(height=500, border=True)
    with chat_box:
        if not st.session_state.chat_history:
            st.markdown(
                '<div style="text-align:center;padding:2.2rem 1rem 1.2rem;color:var(--text-muted)">'
                '<div style="font-size:1.9rem;margin-bottom:0.45rem">🧠</div>'
                '<div style="font-family:\'Syne\',sans-serif;font-weight:700;font-size:1.02rem;color:var(--text)">'
                'Ask anything about this session'
                '</div>'
                '<div style="font-size:0.83rem;margin-top:0.3rem">'
                'Grounded directly in your transcript. Try a starter prompt or type below:'
                '</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            for prompt in quick_prompts:
                if st.button(f"✦  {prompt}", key=f"qp_{prompt}", type="secondary", use_container_width=True):
                    pending_prompt = prompt
        else:
            for msg in st.session_state.chat_history:
                avatar = "👤" if msg["role"] == "user" else "🤖"
                with st.chat_message(msg["role"], avatar=avatar):
                    st.markdown(msg["content"])

    typed_prompt = st.chat_input(
        "Ask about decisions, owners, timelines…",
        key="meeting_rag_chat_input",
    )
    active_prompt = pending_prompt or typed_prompt

    if active_prompt and active_prompt.strip():
        clean_q = active_prompt.strip()
        with chat_box:
            with st.chat_message("user", avatar="👤"):
                st.markdown(clean_q)
            with st.chat_message("assistant", avatar="🤖"):
                with st.spinner("Searching transcript…"):
                    answer = ask_question(r["rag_chain"], clean_q)
                st.markdown(answer)

        st.session_state.chat_history.append({"role": "user", "content": clean_q})
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        st.rerun(scope="fragment")


# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">'
        f'<div class="sidebar-logo">{LOGO_SVG_SM}</div>'
        '<div>'
        '<div class="brand-gradient" style="font-size:1.3rem;line-height:1.1">EchoBrief AI</div>'
        '<div style="font-family:\'JetBrains Mono\',monospace;font-size:0.62rem;color:var(--text-muted);letter-spacing:0.14em;text-transform:uppercase;margin-top:0.15rem">Meeting Intelligence</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")

    st.markdown('<span class="badge badge-purple">Input Source</span>', unsafe_allow_html=True)
    st.markdown("<div style='height:0.45rem'></div>", unsafe_allow_html=True)

    input_mode = st.radio(
        "Source Type",
        ["Upload File", "YouTube URL", "Sample Meeting"],
        label_visibility="collapsed",
    )
    uploaded_file = None
    source = ""

    if input_mode == "Upload File":
        uploaded_file = st.file_uploader(
            "Upload Audio / Video",
            type=["mp3", "wav", "mp4", "m4a"],
        )
        language = st.selectbox("Spoken Language", ["english", "hinglish"], index=0)
    elif input_mode == "YouTube URL":
        source = st.text_input("YouTube URL", placeholder="https://youtube.com/watch?v=...")
        language = "english"
    else:
        st.caption("Preloaded Q4 product launch meeting for instant testing.")
        language = "english"

    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)
    run_btn = st.button("⚡ Analyse Meeting", use_container_width=True)

    if st.session_state.pipeline_done:
        st.markdown("---")
        st.markdown('<span class="badge badge-green">Pipeline Complete</span>', unsafe_allow_html=True)
        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
        sidebar_steps = "".join(
            render_step_bar(label, step, icon) for step, icon, label in PIPELINE_STEPS
        )
        st.markdown(sidebar_steps, unsafe_allow_html=True)

    st.markdown(
        '<div class="sidebar-footer">Audio · Video · YouTube · RAG Q&amp;A</div>',
        unsafe_allow_html=True,
    )

# ─── Trigger Pipeline from Sidebar ──────────────────────────────────────────────
if run_btn:
    if input_mode == "Upload File" and uploaded_file is None:
        st.error("Please upload an audio or video file.")
    elif input_mode == "YouTube URL" and not source.strip():
        st.error("Please enter a YouTube URL.")
    else:
        execute_pipeline(input_mode, uploaded_file=uploaded_file, source_url=source, language=language)

# ─── Active Results Workspace ───────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result
    word_count = len(r["transcript"].split())
    est_minutes = max(1, round(word_count / 145))
    speaker_count = count_speakers(r["transcript"])

    speaker_pill = (
        f'<span class="meta-pill">👥 {speaker_count} speakers</span>'
        if speaker_count > 0
        else ""
    )

    # Compact Session Command Bar
    banner_col, actions_col = st.columns([4.4, 1.4], vertical_alignment="center")
    with banner_col:
        st.markdown(
            '<div class="session-banner" style="margin-bottom:0">'
            '<div class="session-top-row">'
            '<span class="badge badge-purple">📌 Analysed Session</span>'
            f'<span class="badge badge-cyan">{html.escape(r.get("source_label", "Meeting"))}</span>'
            '</div>'
            f'<div class="session-title-text">{html.escape(str(r["title"]))}</div>'
            '<div class="meta-row">'
            f'<span class="meta-pill">📝 {word_count:,} words</span>'
            f'<span class="meta-pill">⏱️ ~{est_minutes} min spoken</span>'
            f'{speaker_pill}'
            '<span class="meta-pill">🧠 RAG Ready</span>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    with actions_col:
        st.download_button(
            label="⬇️ Export Brief (.md)",
            data=build_markdown_brief(r),
            file_name="meeting_brief.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if st.button("↺ New Session", type="secondary", use_container_width=True):
            st.session_state.result = None
            st.session_state.chat_history = []
            st.session_state.pipeline_done = False
            st.session_state.pipeline_steps = {}
            st.rerun()

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # Split Workspace: Left = Structured Intelligence | Right = Always-On RAG Copilot
    insights_col, chat_col = st.columns([1.4, 1.0], gap="large")

    with insights_col:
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

        st.markdown(
            '<div class="card card-green">'
            '<div class="card-header">'
            '<div class="card-title"><span class="card-icon">✅</span> Action Items</div>'
            '<span class="badge badge-green">Tasks</span>'
            '</div>'
            f'<div class="card-content">{format_card_html(r["action_items"])}</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        d_col, q_col = st.columns(2, gap="medium")
        with d_col:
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

        with q_col:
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

        with st.expander(f"📝 Full Transcript · {word_count:,} words", expanded=False):
            st.markdown(
                f'<div class="transcript-box">{format_transcript_html(r["transcript"])}</div>',
                unsafe_allow_html=True,
            )

    with chat_col:
        render_chat_panel()

# ─── Landing / Empty State ──────────────────────────────────────────────────────
else:
    st.markdown(
        '<div class="landing-hero">'
        '<div class="hero-pill"><span class="hero-pill-dot"></span>AI Meeting &amp; Video Intelligence</div>'
        f'<div class="hero-orb">{LOGO_SVG_LG}</div>'
        '<div class="brand-gradient hero-title-lg">EchoBrief AI</div>'
        '<div class="hero-sub-lg">'
        'Turn recordings, audio files &amp; YouTube videos into structured executive briefs, '
        'tracked action items, and an interactive RAG copilot.'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    _, cta_col, _ = st.columns([1.4, 1.2, 1.4])
    with cta_col:
        if st.button("⚡ Try Sample Meeting Instantly", use_container_width=True):
            execute_pipeline("Sample Meeting")

    st.markdown(
        '<div class="workflow-strip">'
        '<div class="card card-purple">'
        '<div class="step-num">01 · Ingest</div>'
        '<div class="card-title" style="margin-bottom:0.55rem"><span class="card-icon">🎙️</span> Smart Transcription</div>'
        '<div class="card-content" style="font-size:0.84rem">'
        'Upload MP3, WAV, MP4, M4A files or paste a YouTube link with English &amp; Hinglish speech support.'
        '</div>'
        '</div>'
        '<div class="card card-green">'
        '<div class="step-num">02 · Distill</div>'
        '<div class="card-title" style="margin-bottom:0.55rem"><span class="card-icon">✨</span> Structured Brief</div>'
        '<div class="card-content" style="font-size:0.84rem">'
        'Automatically extracts executive summaries, owners &amp; action items, key decisions, and open questions.'
        '</div>'
        '</div>'
        '<div class="card card-cyan">'
        '<div class="step-num">03 · Interrogate</div>'
        '<div class="card-title" style="margin-bottom:0.55rem"><span class="card-icon">🧠</span> Side-by-Side RAG Chat</div>'
        '<div class="card-content" style="font-size:0.84rem">'
        'Ask grounded follow-up questions live next to your notes and export the full meeting brief as Markdown.'
        '</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )
