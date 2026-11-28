from __future__ import annotations

import json
import os
import re
import uuid
from collections import Counter
from datetime import date, datetime, timedelta
from html import escape as html_escape
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

# Optional document readers are included in requirements.txt; imports remain guarded
# so the app can still start and explain a missing dependency clearly.
try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - handled at runtime
    PdfReader = None
try:
    from docx import Document
except ImportError:  # pragma: no cover - handled at runtime
    Document = None

try:
    from google import genai
except ImportError:  # pragma: no cover - handled at runtime
    genai = None

APP_NAME = "EduGenius AI"
PAGE_OPTIONS = [
    "Dashboard", "Learning Assessment", "AI Study Tutor", "Personalized Study Planner",
    "Smart Quiz Generator", "Document Analyzer", "Learning Analytics", "Settings and About",
]
SUBJECTS = ["Mathematics", "Physics", "Biology", "Chemistry", "Computer Science", "History", "English"]
LEVELS = ["Middle school", "High school", "Undergraduate", "Graduate"]

# ----------------------------- Theme and shared state -----------------------------
def apply_theme() -> None:
    st.markdown("""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');
      :root {
        --navy:#14213D; --navy-deep:#0B1730; --navy-mid:#1B3157;
        --blue:#2563EB; --blue-bright:#3B82F6; --teal:#14B8A6;
        --white:#FFFFFF; --offwhite:#F8FAFC; --ink:#1E293B;
        --muted:#64748B; --line:#E2E8F0;
        --shadow:0 16px 38px rgba(2,12,32,.22);
      }
      html,body,[class*="css"] { font-family:'DM Sans',sans-serif; }
      html { scroll-behavior:smooth; }
      .stApp {
        color:#F8FAFC;
        background:
          radial-gradient(ellipse at 86% 0%,rgba(37,99,235,.25),transparent 34%),
          radial-gradient(ellipse at 4% 68%,rgba(20,184,166,.12),transparent 30%),
          linear-gradient(135deg,#0B1730 0%,#14213D 54%,#102747 100%);
      }
      [data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"] { background:transparent; }
      .main .block-container { max-width:1500px; padding:1.65rem clamp(1rem,3vw,2.6rem) 3rem; }
      [data-testid="stHeader"] { background:rgba(11,23,48,.82); backdrop-filter:blur(16px); }
      [data-testid="stToolbar"] { right:1rem; }
      [data-testid="stSidebar"] {
        background:linear-gradient(180deg,#0B1730 0%,#14213D 58%,#1B3157 100%);
        border-right:1px solid rgba(191,211,245,.16);
        box-shadow:12px 0 34px rgba(0,0,0,.2);
      }
      [data-testid="stSidebar"] > div:first-child { background:transparent; }
      [data-testid="stSidebar"] * { color:#F7FAFF; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#B8C7DD; }
      [data-testid="stSidebar"] hr { border-color:rgba(207,222,245,.17); }
      [data-testid="stSidebar"] [data-testid="stRadio"] > label { display:none; }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap:.34rem; }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] {
        min-height:43px; padding:.62rem .8rem; border-radius:12px;
        border:1px solid transparent; transition:all .18s ease;
      }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"]:hover {
        background:rgba(255,255,255,.08); border-color:rgba(191,211,245,.2);
      }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"][aria-checked="true"] {
        background:linear-gradient(105deg,rgba(37,99,235,.34),rgba(20,184,166,.16));
        border-color:rgba(130,171,255,.35); box-shadow:inset 3px 0 0 #14B8A6;
        color:#FFFFFF; font-weight:700;
      }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] > div:first-child { display:none; }
      [data-testid="stSidebar"] [data-testid="stRadio"] [role="radio"] p { color:#EAF1FC; font-size:.9rem; font-weight:600; }
      h1,h2,h3,h4 {
        font-family:'Plus Jakarta Sans','DM Sans',sans-serif !important;
        color:#FFFFFF !important; letter-spacing:-.035em !important; font-weight:750 !important;
      }
      h1 { font-size:2rem !important; line-height:1.18 !important; }
      h2 { font-size:1.45rem !important; } h3 { font-size:1.12rem !important; }
      p,li,label { color:#E8EEF8; }
      [data-testid="stMarkdownContainer"] p,[data-testid="stCaptionContainer"],.stCaption { color:#C1CEE0; }
      .muted,.small { color:#AFC0D7 !important; }
      .hero {
        position:relative; overflow:hidden; padding:clamp(1.45rem,3vw,2.2rem);
        border:1px solid rgba(255,255,255,.75); border-radius:22px;
        background:linear-gradient(118deg,#FFFFFF 0%,#F5F8FF 66%,#EAFBF8 100%);
        box-shadow:0 18px 42px rgba(0,0,0,.2);
      }
      .hero:after {
        content:""; position:absolute; width:230px; height:230px; right:-85px; top:-125px;
        border-radius:50%; background:linear-gradient(135deg,rgba(37,99,235,.16),rgba(20,184,166,.13));
        pointer-events:none;
      }
      .eyebrow,.section-kicker { color:#2563EB; font-size:.7rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
      .hero-title { font:800 clamp(1.65rem,3vw,2.2rem) 'Plus Jakarta Sans',sans-serif; margin:.42rem 0 .35rem; color:#14213D; letter-spacing:-.045em; line-height:1.18; }
      .hero-copy { color:#64748B; margin:0; max-width:780px; line-height:1.65; }
      .metric-card,.glass-card {
        background:#FFFFFF; color:#1E293B; border:1px solid #E2E8F0;
        border-radius:18px; padding:1.15rem 1.2rem; box-shadow:var(--shadow); height:100%;
      }
      .metric-card { min-height:148px; transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease; }
      .metric-card:hover,.glass-card:hover { transform:translateY(-2px); box-shadow:0 20px 44px rgba(0,0,0,.25); border-color:#BFD3F7; }
      .metric-label { color:#64748B; font-size:.8rem; font-weight:700; margin-bottom:.55rem; }
      .metric-value { color:#14213D; font:800 1.8rem 'Plus Jakarta Sans',sans-serif; line-height:1.1; letter-spacing:-.045em; }
      .metric-note { color:#64748B; font-size:.74rem; margin-top:.5rem; line-height:1.45; }
      .card-icon {
        display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px;
        border-radius:11px; background:linear-gradient(135deg,#EAF1FF,#E6FBF7);
        color:#2563EB; font-size:1.15rem; margin-bottom:.55rem;
      }
      .stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button {
        border-radius:11px; border:1px solid #D8E2F0; background:#FFFFFF;
        color:#1E293B; font-weight:700; min-height:2.6rem; transition:all .18s ease;
      }
      .stButton>button:hover,.stDownloadButton>button:hover {
        border-color:#93B4F8; background:#EFF6FF; color:#1D4ED8; transform:translateY(-1px);
      }
      .stButton>button[kind="primary"],[data-testid="stFormSubmitButton"] button {
        background:linear-gradient(105deg,#2563EB,#1D4ED8); border-color:#2563EB;
        color:#FFFFFF; box-shadow:0 7px 18px rgba(37,99,235,.25);
      }
      .stButton>button[kind="primary"]:hover,[data-testid="stFormSubmitButton"] button:hover {
        background:linear-gradient(105deg,#1D4ED8,#0F766E); color:#FFFFFF;
      }
      .stTextInput input,.stTextArea textarea,.stNumberInput input,[data-baseweb="select"] > div,
      [data-testid="stDateInput"] input,[data-testid="stChatInput"] textarea {
        background:#FFFFFF !important; color:#1E293B !important;
        border:1px solid #D8E2F0 !important; border-radius:11px !important;
      }
      [data-baseweb="select"] * { color:#1E293B !important; }
      [data-testid="stMetric"] {
        background:#FFFFFF; color:#1E293B; border:1px solid #E2E8F0;
        border-radius:16px; padding:1rem; box-shadow:var(--shadow);
      }
      [data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"] { color:#1E293B !important; }
      [data-testid="stAlert"] { background:#FFFFFF; color:#1E293B; border:1px solid #DDE6F2; border-radius:13px; }
      [data-testid="stAlert"] p { color:#334155; }
      [data-testid="stTabs"] [data-baseweb="tab-list"] {
        padding:.25rem; background:rgba(255,255,255,.09);
        border:1px solid rgba(210,224,245,.18); border-radius:13px; gap:.25rem;
      }
      [data-testid="stTabs"] [data-baseweb="tab"] { color:#D8E4F5; border-radius:9px; padding:.6rem .9rem; }
      [data-testid="stTabs"] [aria-selected="true"] {
        background:#FFFFFF; color:#1D4ED8 !important; box-shadow:0 2px 10px rgba(0,0,0,.14);
      }
      [data-testid="stExpander"] { background:#FFFFFF; color:#1E293B; border:1px solid #E0E7F1; border-radius:13px; }
      [data-testid="stExpander"] summary,[data-testid="stExpander"] summary p { color:#1E293B !important; }
      [data-testid="stChatMessage"] { background:#FFFFFF; color:#1E293B; border:1px solid #E1E7F1; border-radius:14px; }
      [data-testid="stChatMessage"] p,[data-testid="stChatMessage"] li { color:#334155; }
      [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) { background:#EFF6FF; border-color:#D7E6FF; }
      [data-testid="stProgress"] { background:rgba(255,255,255,.16); border-radius:999px; overflow:hidden; }
      [data-testid="stProgress"] > div > div { background:linear-gradient(90deg,#2563EB,#14B8A6); border-radius:999px; }
      [data-testid="stFileUploader"] section { background:#FFFFFF; color:#1E293B; border:1.5px dashed #AFC5E8; border-radius:14px; }
      [data-testid="stFileUploader"] section * { color:#334155; }
      [data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid #DDE5F2; border-radius:12px; overflow:hidden; }
      .status-pill { display:inline-block; padding:.3rem .72rem; border-radius:999px; background:#DDF8EF; color:#087F70; font-size:.75rem; font-weight:800; border:1px solid #B8EBDD; }
      hr { border-color:rgba(205,220,245,.18); }
      input[type="radio"],input[type="checkbox"] { accent-color:#2563EB; }
      :focus-visible { outline:2px solid #14B8A6 !important; outline-offset:2px; }
      @media(max-width:700px) {
        .main .block-container { padding-top:1rem; }
        .hero { border-radius:17px; padding:1.25rem; }
        .hero-title { font-size:1.55rem; }
        .metric-value { font-size:1.45rem; }
      }
      @media(prefers-reduced-motion:reduce) { *,*::before,*::after { transition:none !important; animation:none !important; } }
    </style>
    """, unsafe_allow_html=True)


def init_state() -> None:
    defaults: dict[str, Any] = {
        "nav_page": "Dashboard", "profile": {"name": "Student", "level": "High school", "language": "English"},
        "study_tasks": [], "study_sessions": [], "quiz_attempts": [], "assessment_attempts": [],
        "activities": [], "chat_history": [], "active_assessment": None, "assessment_result": None,
        "active_quiz": None, "quiz_result": None, "document_text": "", "document_name": "",
        "gemini_model": "gemini-2.5-flash", "last_ai_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def add_activity(label: str) -> None:
    st.session_state.activities.insert(0, {"label": label, "when": datetime.now().strftime("%b %d · %H:%M")})
    st.session_state.activities = st.session_state.activities[:12]


def get_api_key() -> str | None:
    """Read the Gemini key from Streamlit Secrets first, then environment variables."""
    candidates: list[str | None] = []
    try:
        candidates.extend([st.secrets.get("GEMINI_API_KEY"), st.secrets.get("GOOGLE_API_KEY")])
    except Exception:
        pass
    candidates.extend([os.getenv("GEMINI_API_KEY"), os.getenv("GOOGLE_API_KEY")])
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return None


def ai_generate(prompt: str, *, json_mode: bool = False) -> str | None:
    """Generate content with Gemini; return None so callers can use their disclosed demo fallback."""
    api_key = get_api_key()
    if not api_key:
        st.session_state.last_ai_error = "Gemini API key is not configured. Add GEMINI_API_KEY to Streamlit Secrets."
        return None
    if genai is None:
        st.session_state.last_ai_error = "Google GenAI SDK is missing. Install the requirements.txt dependencies."
        return None

    model = st.session_state.get("gemini_model", "gemini-2.5-flash")
    client = None
    try:
        client = genai.Client(api_key=api_key)
        config: dict[str, Any] = {"temperature": 0.35}
        if json_mode:
            config["response_mime_type"] = "application/json"
        response = client.models.generate_content(model=model, contents=prompt, config=config)
        generated = getattr(response, "text", None)
        if not isinstance(generated, str) or not generated.strip():
            st.session_state.last_ai_error = "Gemini returned an empty response. Please retry your request."
            return None
        st.session_state.last_ai_error = ""
        return generated.strip()
    except Exception as exc:
        st.session_state.last_ai_error = (
            f"Gemini request failed ({type(exc).__name__}). Verify that your API key is valid, "
            f"the selected model '{model}' is available to your key, and the deployment has internet access."
        )
        return None
    finally:
        if client is not None:
            close = getattr(client, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass


def parse_json_response(text: str) -> Any | None:
    try:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return None


def chart_layout(fig: go.Figure, height: int = 300) -> go.Figure:
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#D8E4F5", "family": "DM Sans"},
        margin={"l": 8, "r": 8, "t": 24, "b": 8},
        legend={"bgcolor": "rgba(255,255,255,.06)", "font": {"color": "#E8EEF8"}},
        xaxis={"gridcolor": "rgba(210,224,245,.16)", "zerolinecolor": "rgba(210,224,245,.22)", "tickfont": {"color": "#C1CEE0"}},
        yaxis={"gridcolor": "rgba(210,224,245,.16)", "zerolinecolor": "rgba(210,224,245,.22)", "tickfont": {"color": "#C1CEE0"}},
    )
    return fig


def metric_card(label: str, value: str, note: str, icon: str = "✦") -> None:
    st.markdown(f"<div class='metric-card'><div class='card-icon'>{icon}</div><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div><div class='metric-note'>{note}</div></div>", unsafe_allow_html=True)


def page_header(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(f"<div class='hero'><div class='eyebrow'>{kicker}</div><div class='hero-title'>{title}</div><p class='hero-copy'>{subtitle}</p></div>", unsafe_allow_html=True)
    st.write("")


def local_text_fallback(text: str, action: str) -> str:
    """Transparent lightweight demo-mode text utilities; not presented as AI output."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 25]
    words = re.findall(r"[A-Za-z][A-Za-z'-]{3,}", text.lower())
    common = {"this", "that", "with", "from", "there", "which", "their", "about", "have", "were", "will", "your", "into", "than", "then", "also", "these", "those", "when", "what", "where", "because", "while", "such", "being", "each", "more", "some", "most", "over", "under", "very", "often", "other", "does", "using", "used", "study", "document"}
    keywords = [w for w, _ in Counter(w for w in words if w not in common).most_common(8)]
    if action == "Summarize document":
        return "**Demo-mode extractive summary**\n\n" + " ".join(sentences[:5] or [text[:900]]) + "\n\n*This local preview selects opening sentences; connect Gemini for a contextual summary.*"
    if action == "Extract important topics":
        return "**Frequent terms to review**\n\n" + (" · ".join(f"`{w}`" for w in keywords) if keywords else "No clear keywords found; try a longer document.") + "\n\n*Frequency-based preview, not semantic topic extraction.*"
    if action == "Create revision notes":
        return "**Revision notes · demo mode**\n\n" + "\n".join(f"- {s}" for s in (sentences[:6] or [text[:900]])) + "\n\n*These are extracted statements. Gemini can produce structured, contextual notes.*"
    if action == "Generate practice questions":
        return "**Practice prompts · demo mode**\n\n" + "\n".join([f"{i+1}. Explain the significance of **{term}** in this material." for i, term in enumerate(keywords[:5])]) + "\n\n*Prompts are derived from frequent terms and are not verified answers.*"
    if action == "Find key definitions":
        candidates = [s for s in sentences if re.search(r"\b(is|are|refers to|defined as|means)\b", s, re.I)]
        return "**Definition candidates · demo mode**\n\n" + "\n".join(f"- {s}" for s in candidates[:8]) if candidates else "No definition-style sentences found in the extracted text."
    if action == "Explain a difficult concept":
        return "**Concept explanation · demo mode**\n\nUse the passage below as your starting point, then identify its main idea, unfamiliar terms, and one example of how it applies.\n\n> " + (sentences[0] if sentences else text[:450]) + "\n\n*For a tailored explanation, add a Gemini API key and specify the concept in the document prompt.*"
    return "**Study guide · demo mode**\n\n" + "\n".join(f"- Review: **{term}**" for term in keywords[:7]) + "\n- Write a short summary from memory.\n- Revisit sections where you cannot explain the idea without notes."


# ----------------------------- Content banks -----------------------------
ASSESSMENT_BANK: dict[str, list[dict[str, Any]]] = {
    "Mathematics": [
        {"q": "If 3x + 5 = 20, what is x?", "options": ["3", "5", "7", "15"], "answer": "5", "why": "Subtract 5 to get 3x = 15, then divide by 3."},
        {"q": "What is the area of a triangle with base 8 and height 6?", "options": ["14", "24", "48", "28"], "answer": "24", "why": "Area = ½ × base × height = ½ × 8 × 6."},
        {"q": "Which is equivalent to (a + b)²?", "options": ["a² + b²", "a² + 2ab + b²", "2a + 2b", "a² − b²"], "answer": "a² + 2ab + b²", "why": "Expand (a+b)(a+b) and collect like terms."},
        {"q": "A fair die is rolled. What is the probability of an even number?", "options": ["1/6", "1/3", "1/2", "2/3"], "answer": "1/2", "why": "Three of six outcomes (2, 4, 6) are even."},
        {"q": "What is the slope through (1, 2) and (3, 8)?", "options": ["2", "3", "4", "6"], "answer": "3", "why": "Slope = (8−2)/(3−1) = 6/2 = 3."},
    ],
    "Physics": [
        {"q": "What is the SI unit of force?", "options": ["Joule", "Newton", "Watt", "Pascal"], "answer": "Newton", "why": "Force is measured in newtons (N), equivalent to kg·m/s²."},
        {"q": "An object travels 100 m in 20 s. Its average speed is…", "options": ["2 m/s", "5 m/s", "20 m/s", "2000 m/s"], "answer": "5 m/s", "why": "Average speed = distance/time = 100/20 = 5 m/s."},
        {"q": "Which particle has a negative electric charge?", "options": ["Proton", "Neutron", "Electron", "Photon"], "answer": "Electron", "why": "Electrons carry a negative elementary charge."},
        {"q": "Energy of motion is called…", "options": ["Potential energy", "Kinetic energy", "Chemical energy", "Thermal capacity"], "answer": "Kinetic energy", "why": "Kinetic energy is the energy an object has due to motion."},
        {"q": "In a series circuit, the current is…", "options": ["Different in each component", "The same through each component", "Always zero", "Independent of voltage"], "answer": "The same through each component", "why": "A series circuit has one path, so the same current passes through each element."},
    ],
    "Biology": [
        {"q": "Which organelle is the primary site of photosynthesis?", "options": ["Mitochondrion", "Chloroplast", "Ribosome", "Nucleus"], "answer": "Chloroplast", "why": "Chloroplasts contain chlorophyll and host photosynthesis in plants."},
        {"q": "DNA is commonly described as a…", "options": ["Single protein chain", "Double helix", "Cell membrane", "Sugar crystal"], "answer": "Double helix", "why": "DNA consists of two complementary strands arranged in a double helix."},
        {"q": "What is the basic structural and functional unit of life?", "options": ["Atom", "Organ", "Cell", "Tissue"], "answer": "Cell", "why": "Cells are the smallest units that carry out life's functions."},
        {"q": "Which blood cells primarily transport oxygen?", "options": ["Platelets", "Red blood cells", "White blood cells", "Stem cells"], "answer": "Red blood cells", "why": "Hemoglobin in red blood cells binds and transports oxygen."},
        {"q": "The process by which cells release energy from glucose is…", "options": ["Photosynthesis", "Cellular respiration", "Osmosis", "Transcription"], "answer": "Cellular respiration", "why": "Cellular respiration breaks down glucose to make usable ATP energy."},
    ],
    "Chemistry": [
        {"q": "The atomic number of an element equals the number of…", "options": ["Neutrons", "Protons", "Electron shells", "Isotopes"], "answer": "Protons", "why": "Atomic number is defined by the number of protons in the nucleus."},
        {"q": "A solution with pH 3 is…", "options": ["Acidic", "Neutral", "Basic", "A salt"], "answer": "Acidic", "why": "Values below 7 are acidic on the pH scale."},
        {"q": "What is the chemical formula for water?", "options": ["CO₂", "H₂O", "O₂", "NaCl"], "answer": "H₂O", "why": "Each water molecule contains two hydrogen atoms and one oxygen atom."},
        {"q": "A covalent bond involves…", "options": ["Sharing electron pairs", "Transferring protons", "Sharing neutrons", "Breaking nuclei"], "answer": "Sharing electron pairs", "why": "Covalent bonds form when atoms share electron pairs."},
        {"q": "Which state has a fixed volume but no fixed shape?", "options": ["Solid", "Liquid", "Gas", "Plasma only"], "answer": "Liquid", "why": "Liquids retain volume but take the shape of their container."},
    ],
    "Computer Science": [
        {"q": "What does a Python list represent?", "options": ["An ordered, mutable collection", "A fixed mathematical constant", "A loop keyword", "A file format"], "answer": "An ordered, mutable collection", "why": "Lists preserve order and can be modified after creation."},
        {"q": "What is the time complexity of binary search on a sorted array?", "options": ["O(1)", "O(log n)", "O(n)", "O(n²)"], "answer": "O(log n)", "why": "Each step halves the remaining search interval."},
        {"q": "Which structure uses FIFO ordering?", "options": ["Stack", "Queue", "Tree", "Heap"], "answer": "Queue", "why": "A queue removes items in the order they were added (first in, first out)."},
        {"q": "In Python, which keyword defines a function?", "options": ["func", "define", "def", "lambda"], "answer": "def", "why": "The def keyword begins a named function definition."},
        {"q": "What does HTTP 404 usually indicate?", "options": ["Successful request", "Resource not found", "Server is encrypted", "Redirect completed"], "answer": "Resource not found", "why": "HTTP 404 is the not-found status code."},
    ],
    "History": [
        {"q": "Which source is generally a primary historical source?", "options": ["A modern textbook", "A diary written during the event", "An encyclopedia summary", "A recent documentary review"], "answer": "A diary written during the event", "why": "A contemporaneous diary is direct evidence from the period being studied."},
        {"q": "What is chronology?", "options": ["Study of maps", "Arrangement of events by time", "Analysis of language", "A type of government"], "answer": "Arrangement of events by time", "why": "Chronology organizes events in the order they occurred."},
        {"q": "An archaeologist primarily studies…", "options": ["Material remains of past societies", "Future economic models", "Weather forecasts", "Modern elections only"], "answer": "Material remains of past societies", "why": "Archaeology interprets artifacts, structures, and other material evidence."},
        {"q": "Why compare multiple historical sources?", "options": ["To remove all interpretation", "To corroborate evidence and identify perspectives", "To guarantee identical accounts", "To avoid asking questions"], "answer": "To corroborate evidence and identify perspectives", "why": "Comparing sources helps assess reliability, corroboration, and viewpoint."},
        {"q": "A historical cause is best described as…", "options": ["A factor that contributed to an event", "A source citation", "The date an event ended", "A map symbol"], "answer": "A factor that contributed to an event", "why": "Causes are conditions or actions that help explain why events occurred."},
    ],
    "English": [
        {"q": "A metaphor is…", "options": ["A direct comparison without like/as", "A repeated consonant sound", "An exaggeration only", "A question with no answer"], "answer": "A direct comparison without like/as", "why": "A metaphor describes one thing as another to suggest a similarity."},
        {"q": "Which word is a conjunction?", "options": ["Quickly", "Although", "Blue", "Garden"], "answer": "Although", "why": "Although connects clauses and signals contrast."},
        {"q": "The central message of a literary work is its…", "options": ["Theme", "Setting", "Meter", "Dialogue"], "answer": "Theme", "why": "Theme is an underlying idea or message developed through a work."},
        {"q": "Which sentence uses the apostrophe correctly?", "options": ["The students book is here.", "The student's book is here.", "The students' book is here's.", "The student's' book is here."], "answer": "The student's book is here.", "why": "The singular possessive student's uses apostrophe-s."},
        {"q": "An inference is…", "options": ["A conclusion drawn from evidence", "A quotation mark", "A chapter heading", "A spelling rule"], "answer": "A conclusion drawn from evidence", "why": "Readers infer by combining textual clues with reasoning."},
    ],
}


def fallback_quiz(subject: str, topic: str, count: int) -> list[dict[str, Any]]:
    bank = ASSESSMENT_BANK.get(subject, ASSESSMENT_BANK["Mathematics"])
    chosen = bank[: min(count, len(bank))]
    return [{**q, "topic": topic} for q in chosen]


def generate_quiz(subject: str, topic: str, difficulty: str, count: int) -> tuple[list[dict[str, Any]], str]:
    prompt = f"""Create exactly {count} original, curriculum-appropriate multiple-choice questions for a student quiz.
Subject: {subject}. Topic: {topic}. Difficulty: {difficulty}.
Return ONLY valid JSON: {{"questions":[{{"question":"...","options":["A...","B...","C...","D..."],"answer":"exactly one option string","explanation":"brief explanation"}}]}}.
Ensure every question has exactly four distinct, plausible options; exactly one correct answer; and a concise, factually correct explanation. Vary the correct option position. Avoid repeated questions, trick wording, ambiguous stems, and unsupported claims. Return exactly the requested number of questions. Do not include markdown."""
    answer = ai_generate(prompt, json_mode=True)
    if answer:
        parsed = parse_json_response(answer)
        questions = parsed.get("questions") if isinstance(parsed, dict) else None
        valid: list[dict[str, Any]] = []
        if isinstance(questions, list):
            for q in questions:
                if not isinstance(q, dict):
                    continue
                question = str(q.get("question", "")).strip()
                options = q.get("options")
                correct = str(q.get("answer", "")).strip()
                if question and isinstance(options, list) and len(options) == 4 and correct in [str(o).strip() for o in options]:
                    valid.append({"q": question, "options": [str(o).strip() for o in options], "answer": correct, "why": str(q.get("explanation", "Review the underlying concept.")), "topic": topic})
        if len(valid) >= 1:
            return valid[:count], "Gemini"
    return fallback_quiz(subject, topic, count), "Demo question bank"


# ---------------------------------- Pages ----------------------------------
def dashboard_page() -> None:
    profile = st.session_state.profile
    name = profile.get("name") or "Student"
    page_header("Your learning cockpit", f"Welcome back, {name}.", "A clear view of your study rhythm, learning activity, and next steps — all in one place.")
    attempts = st.session_state.quiz_attempts + st.session_state.assessment_attempts
    avg_score = round(float(np.mean([a["percent"] for a in attempts]))) if attempts else None
    tasks = st.session_state.study_tasks
    complete = sum(bool(t.get("completed")) for t in tasks)
    progress = round(100 * complete / len(tasks)) if tasks else None
    sessions = st.session_state.study_sessions
    hours = sum(s["minutes"] for s in sessions) / 60
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Study time logged", f"{hours:.1f}h", "From your completed tasks and logged sessions", "◷")
    with c2: metric_card("Learning sessions", str(len(sessions)), "Sessions recorded in this workspace", "◈")
    with c3: metric_card("Quiz performance", f"{avg_score}%" if avg_score is not None else "—", "Average across completed quizzes and assessments" if attempts else "Complete a quiz to establish your baseline", "◎")
    with c4: metric_card("Plan completion", f"{progress}%" if progress is not None else "—", f"{complete} of {len(tasks)} planned tasks complete" if tasks else "Create a study plan to track progress", "✧")
    st.write("")
    week_start = date.today() - timedelta(days=date.today().weekday())
    week_minutes = sum(int(s.get("minutes", 0)) for s in sessions if s.get("date", "") >= week_start.isoformat())
    recorded_days = {s.get("date", "") for s in sessions}
    streak_cursor = date.today() if date.today().isoformat() in recorded_days else date.today() - timedelta(days=1)
    study_streak = 0
    while streak_cursor.isoformat() in recorded_days:
        study_streak += 1
        streak_cursor -= timedelta(days=1)
    st.markdown("### Learning momentum")
    m1, m2, m3 = st.columns(3)
    with m1: metric_card("Study time this week", f"{week_minutes // 60}h {week_minutes % 60}m", "Based on sessions recorded since Monday", "◷")
    with m2: metric_card("Study-day streak", f"{study_streak} day(s)", "Consecutive recorded study days", "✦")
    with m3: metric_card("Assessments completed", str(len(st.session_state.assessment_attempts)), "Learning assessment attempts in this session", "◎")
    st.write("")
    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("### Subject progress")
        by_subject: dict[str, list[float]] = {}
        for attempt in attempts:
            by_subject.setdefault(attempt.get("subject", "Other"), []).append(float(attempt["percent"]))
        if by_subject:
            frame = pd.DataFrame([{"Subject": k, "Score": round(float(np.mean(v)))} for k, v in by_subject.items()])
            fig = px.bar(frame, x="Subject", y="Score", color="Score", color_continuous_scale=["#315E9C", "#76A9FA"], range_y=[0, 100])
            fig.update_layout(coloraxis_showscale=False, yaxis_title="Average score (%)", xaxis_title="")
            st.plotly_chart(chart_layout(fig, 285), use_container_width=True)
        else:
            st.info("Your subject chart will appear after you complete an assessment or quiz. No example student data is shown.")
    with right:
        st.markdown("### Upcoming study tasks")
        upcoming = [t for t in tasks if not t.get("completed")]
        upcoming.sort(key=lambda t: t.get("date", ""))
        if upcoming:
            for task in upcoming[:4]:
                st.markdown(f"<div class='glass-card' style='padding:.85rem 1rem;margin-bottom:.55rem'><strong>{task['subject']}</strong><br><span class='small'>{task['title']} · {task['minutes']} min · {task['date']}</span></div>", unsafe_allow_html=True)
        else:
            st.caption("No pending tasks yet. Build a personalized plan to add your next steps.")
    st.write("")
    st.markdown("### Jump back into learning")
    pages = [("Learning Assessment", "Check what you know"), ("AI Study Tutor", "Ask for an explanation"), ("Personalized Study Planner", "Plan the week ahead"), ("Smart Quiz Generator", "Practice a topic")]
    cols = st.columns(4)
    for i, (dest, label) in enumerate(pages):
        with cols[i]:
            if st.button(f"{dest}  →", key=f"dash_{i}", use_container_width=True):
                st.session_state._route_pending = dest
                st.rerun()
            st.caption(label)
    st.markdown("### Recent activity")
    if st.session_state.activities:
        for event in st.session_state.activities[:5]:
            st.markdown(f"<div style='padding:.52rem 0;border-bottom:1px solid rgba(160,174,192,.12)'><span style='color:#76A9FA'>●</span>&nbsp; {event['label']} <span style='float:right;color:#A0AEC0'>{event['when']}</span></div>", unsafe_allow_html=True)
    else:
        st.caption("Your actions and completed learning sessions will appear here.")


def assessment_page() -> None:
    page_header("Know your starting point", "Learning assessment", "A quick subject check helps you decide what to focus on next. Your score and recommendations are calculated from your answers.")
    if st.session_state.active_assessment is None:
        with st.form("assessment_setup"):
            c1, c2 = st.columns(2)
            subject = c1.selectbox("Subject", SUBJECTS, key="assess_subject")
            level = c2.selectbox("Academic level", LEVELS, index=1, key="assess_level")
            st.caption("Five multiple-choice questions. You can review explanations after submitting.")
            begin = st.form_submit_button("Start assessment", use_container_width=True)
        if begin:
            st.session_state.active_assessment = {"subject": subject, "level": level, "questions": ASSESSMENT_BANK[subject]}
            st.session_state.assessment_result = None
            add_activity(f"Started {subject} learning assessment")
            st.rerun()
    else:
        assessment = st.session_state.active_assessment
        st.markdown(f"#### {assessment['subject']} · {assessment['level']}")
        with st.form("assessment_answers"):
            answers = []
            for idx, q in enumerate(assessment["questions"]):
                ans = st.radio(f"{idx+1}. {q['q']}", q["options"], index=None, key=f"assess_ans_{idx}", horizontal=False)
                answers.append(ans)
            submitted = st.form_submit_button("Submit assessment", use_container_width=True)
        if submitted:
            if any(a is None for a in answers):
                st.warning("Please answer every question before submitting.")
            else:
                questions = assessment["questions"]
                correct = sum(a == q["answer"] for a, q in zip(answers, questions))
                percent = round(100 * correct / len(questions))
                strengths = [q["q"].split("?")[0] for a, q in zip(answers, questions) if a == q["answer"]]
                weaknesses = [q["q"].split("?")[0] for a, q in zip(answers, questions) if a != q["answer"]]
                result = {"subject": assessment["subject"], "level": assessment["level"], "score": correct, "total": len(questions), "percent": percent, "strengths": strengths, "weaknesses": weaknesses, "answers": answers, "questions": questions, "date": date.today().isoformat()}
                st.session_state.assessment_result = result
                st.session_state.assessment_attempts.append(result)
                add_activity(f"Completed {assessment['subject']} assessment · {percent}%")
                st.rerun()
        if st.session_state.assessment_result:
            result = st.session_state.assessment_result
            st.divider()
            st.markdown("### Assessment results")
            st.metric("Score", f"{result['score']} / {result['total']} · {result['percent']}%")
            if result["strengths"]:
                st.success("**Strengths:** " + "; ".join(result["strengths"]))
            if result["weaknesses"]:
                st.warning("**Review next:** " + "; ".join(result["weaknesses"]))
            if result["percent"] >= 80:
                st.markdown("**Recommendation:** Move to more challenging applications and explain your reasoning aloud.")
            elif result["percent"] >= 50:
                st.markdown("**Recommendation:** Revisit the missed concepts, then retry with a topic-focused quiz.")
            else:
                st.markdown("**Recommendation:** Start with foundational examples, short focused sessions, and guided explanations.")
            with st.expander("Review answers and explanations"):
                for i, (q, ans) in enumerate(zip(result["questions"], result["answers"])):
                    good = ans == q["answer"]
                    st.markdown(f"**{i+1}. {'Correct' if good else 'Review this'}** · {q['q']}\n\nYour answer: {ans} · Correct answer: {q['answer']}\n\n{q['why']}")
        if st.button("Start a different assessment", key="assessment_reset"):
            st.session_state.active_assessment = None
            st.session_state.assessment_result = None
            st.rerun()


def tutor_page() -> None:
    page_header("Ask, explore, understand", "AI study tutor", "Get guided explanations, worked examples, exam revision, or coaching that helps you reason independently.")
    key_present = bool(get_api_key())
    st.markdown(f"<span class='status-pill'>{'Gemini connected' if key_present else 'Demo mode · add Gemini API key for live AI'}</span>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    level = c1.selectbox("Explanation level", ["Beginner", "Intermediate", "Advanced"], key="tutor_level")
    language = c2.selectbox("Response language", ["English", "Roman Urdu"], index=0 if st.session_state.profile.get("language") == "English" else 1, key="tutor_language")
    mode = c3.selectbox("Tutoring approach", ["Concept explanation", "Step-by-step problem solving", "Exam revision", "Socratic coaching"], key="tutor_mode")
    mode_guidance = {
        "Concept explanation": "Build intuition first, define key terms, use a familiar analogy, then give one practical example.",
        "Step-by-step problem solving": "Show the method in numbered steps, explain why each step is valid, check units or calculations, and state the final result clearly.",
        "Exam revision": "Prioritize high-value ideas, common misconceptions, a compact revision summary, and one short exam-style practice prompt.",
        "Socratic coaching": "Guide the learner with one focused question or hint at a time. Do not reveal the full solution immediately; respond to the learner's reasoning."
    }
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    question = st.chat_input("Ask about a subject, problem, or concept…", key="tutor_input")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        earlier_turns = st.session_state.chat_history[:-1][-8:]
        context = "\n".join(f"{turn['role'].upper()}: {turn['content']}" for turn in earlier_turns)
        prompt = f"""You are EduGenius AI, a careful and encouraging academic tutor.
Learner level: {level}. Response language: {language}. Tutoring approach: {mode}.
Approach instructions: {mode_guidance[mode]}
Be accurate and age-appropriate. Explain unfamiliar terms, use clear structure, and distinguish established facts from uncertainty. For calculations, show and verify the steps. If the question lacks essential information, ask one concise clarifying question. Do not invent citations or pretend to have read materials that were not supplied. Finish with one brief check-for-understanding question when appropriate.

Recent conversation:
{context or '(no earlier turns)'}

Current question: {question}"""
        response = ai_generate(prompt)
        if response is None:
            issue = "Gemini could not complete a live response, so this is a general study scaffold." if st.session_state.last_ai_error else "No Gemini key is configured, so this is a general study scaffold."
            response = (f"**Demo mode:** {issue}\n\n" +
                        f"I can help you structure this question: **{question}**\n\n" +
                        "1. Identify the key terms and what the question is asking.\n2. List what you already know.\n3. Work through one small example, checking each step.\n\nAdd a Gemini API key in Settings to enable tailored responses.")
            if st.session_state.last_ai_error:
                st.warning(st.session_state.last_ai_error)
        st.session_state.chat_history.append({"role": "assistant", "content": response})
        add_activity(f"Asked the AI study tutor · {mode.lower()}")
        st.rerun()
    if st.session_state.chat_history and st.button("Clear conversation", key="clear_chat"):
        st.session_state.chat_history = []
        st.rerun()


def planner_page() -> None:
    page_header("Make time work for you", "Personalized study planner", "Turn your goal, available time, and subjects into a practical weekly plan with built-in revision and breaks.")
    with st.form("planner_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Student name", value=st.session_state.profile.get("name", "Student"), key="plan_name")
        subjects = c2.multiselect("Subjects to study", SUBJECTS, default=["Mathematics", "Physics"] if not st.session_state.get("planner_subjects") else st.session_state.planner_subjects)
        goal = st.text_input("Academic goal", placeholder="e.g., Prepare for my biology midterm")
        c3, c4, c5 = st.columns(3)
        hours = c3.number_input("Available hours per day", min_value=0.5, max_value=12.0, value=2.0, step=0.5)
        exam_date = c4.date_input("Examination date", min_value=date.today(), value=date.today() + timedelta(days=21))
        difficulty = c5.selectbox("Current difficulty", ["Manageable", "Moderate", "Challenging"])
        create = st.form_submit_button("Build my 7-day plan", use_container_width=True)
    if create:
        if not subjects:
            st.error("Choose at least one subject to create your plan.")
        elif not goal.strip():
            st.error("Add an academic goal so your plan has a clear focus.")
        else:
            st.session_state.profile["name"] = name.strip() or "Student"
            st.session_state.planner_subjects = subjects
            plan = []
            today = date.today()
            daily_minutes = int(hours * 60)
            per_subject = max(20, min(60, daily_minutes // max(1, len(subjects))))
            for day_index in range(7):
                study_date = today + timedelta(days=day_index)
                if study_date > exam_date:
                    break
                subject = subjects[day_index % len(subjects)]
                cycle = day_index // len(subjects)
                if cycle % 3 == 2:
                    title = f"Revision: {subject} key ideas"
                elif difficulty == "Challenging" and cycle % 3 == 1:
                    title = f"Guided practice: {subject} problem set"
                else:
                    title = [f"Review core concepts: {subject}", f"Focused practice: {subject}"][cycle % 2]
                plan.append({"id": uuid.uuid4().hex[:10], "date": study_date.isoformat(), "subject": subject, "title": title, "minutes": per_subject, "goal": goal.strip(), "completed": False})
            st.session_state.study_tasks.extend(plan)
            add_activity(f"Created a 7-day study plan for {len(subjects)} subjects")
            st.success(f"Plan ready with {len(plan)} study blocks. Aim for a 5-minute break between focused blocks.")
            st.rerun()
    st.markdown("### Your study tasks")
    tasks = st.session_state.study_tasks
    if not tasks:
        st.info("Your plan will show here after you create one. Tasks are saved in this session.")
    else:
        for task in sorted(tasks, key=lambda t: t["date"]):
            label = f"{task['date']} · {task['subject']} — {task['title']} ({task['minutes']} min)"
            checked = st.checkbox(label, value=task["completed"], key=f"task_{task['id']}")
            if checked != task["completed"]:
                task["completed"] = checked
                if checked:
                    st.session_state.study_sessions.append({"date": date.today().isoformat(), "minutes": int(task["minutes"]), "subject": task["subject"], "source": "completed task", "task_id": task["id"]})
                    add_activity(f"Completed study task · {task['subject']} ({task['minutes']} min)")
                else:
                    st.session_state.study_sessions = [s for s in st.session_state.study_sessions if not (s.get("source") == "completed task" and s.get("task_id") == task["id"])]
                st.rerun()
        finished = sum(t["completed"] for t in tasks)
        st.progress(finished / len(tasks), text=f"{finished} of {len(tasks)} tasks complete")
        if st.button("Clear completed tasks", key="clear_tasks"):
            done_ids = {t["id"] for t in tasks if t["completed"]}
            st.session_state.study_tasks = [t for t in tasks if not t["completed"]]
            st.session_state.study_sessions = [s for s in st.session_state.study_sessions if s.get("task_id") not in done_ids]
            add_activity("Cleared completed study tasks")
            st.rerun()


def quiz_page() -> None:
    page_header("Practice with purpose", "Smart quiz generator", "Create a short multiple-choice quiz, check your answers, and use the explanations to decide what to review next.")
    with st.form("quiz_setup"):
        c1, c2 = st.columns(2)
        subject = c1.selectbox("Subject", SUBJECTS, key="quiz_subject")
        topic = c2.text_input("Topic", placeholder="e.g., linear equations", key="quiz_topic")
        c3, c4 = st.columns(2)
        difficulty = c3.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"], key="quiz_difficulty")
        count = c4.number_input("Number of questions", min_value=1, max_value=10, value=5, step=1, key="quiz_count")
        generate = st.form_submit_button("Generate quiz", use_container_width=True)
    if generate:
        if not topic.strip():
            st.error("Enter a topic before generating your quiz.")
        else:
            with st.spinner("Preparing questions…"):
                questions, source = generate_quiz(subject, topic.strip(), difficulty, int(count))
            if not questions:
                st.error("Could not prepare a valid quiz. Please try another topic or check the Gemini settings.")
            else:
                st.session_state.active_quiz = {"subject": subject, "topic": topic.strip(), "difficulty": difficulty, "questions": questions, "source": source}
                st.session_state.quiz_result = None
                add_activity(f"Generated {subject} quiz · {topic.strip()}")
                st.rerun()
    quiz = st.session_state.active_quiz
    if quiz:
        st.divider()
        st.markdown(f"### {quiz['topic']} · {quiz['difficulty']} <span class='small'>({quiz['source']})</span>", unsafe_allow_html=True)
        if quiz["source"] == "Demo question bank":
            st.info(f"Demo mode: these are foundational {quiz['subject']} questions from the built-in bank, not questions tailored to ‘{quiz['topic']}’. This set contains {len(quiz['questions'])} question(s). Configure Gemini in Settings for topic-specific quiz generation.")
        with st.form("quiz_answer_form"):
            answers = []
            for idx, q in enumerate(quiz["questions"]):
                answers.append(st.radio(f"{idx+1}. {q['q']}", q["options"], index=None, key=f"quiz_answer_{idx}"))
            submitted = st.form_submit_button("Submit answers", use_container_width=True)
        if submitted:
            if any(a is None for a in answers):
                st.warning("Answer every question before submitting.")
            else:
                questions = quiz["questions"]
                correct = sum(a == q["answer"] for a, q in zip(answers, questions))
                result = {"subject": quiz["subject"], "topic": quiz["topic"], "score": correct, "total": len(questions), "percent": round(100 * correct / len(questions)), "answers": answers, "questions": questions, "date": date.today().isoformat()}
                st.session_state.quiz_result = result
                st.session_state.quiz_attempts.append(result)
                add_activity(f"Completed {quiz['subject']} quiz · {result['percent']}%")
                st.rerun()
        result = st.session_state.quiz_result
        if result:
            st.markdown("### Your results")
            st.metric("Score", f"{result['score']} / {result['total']} · {result['percent']}%")
            if result["percent"] >= 80:
                st.success("Strong work. Try explaining the reasoning behind each answer or raise the difficulty.")
            elif result["percent"] >= 50:
                st.info("Good progress. Review the missed explanations, then retry this topic later.")
            else:
                st.warning("Use the explanations as a guide, revisit the basics, and try a shorter focused session.")
            with st.expander("Answer explanations", expanded=True):
                for i, (q, ans) in enumerate(zip(result["questions"], result["answers"])):
                    st.markdown(f"**{i+1}. {'Correct' if ans == q['answer'] else 'Review'}** · {q['q']}\n\nYour answer: {ans}\n\nCorrect answer: **{q['answer']}**\n\n{q['why']}")


def extract_uploaded_file(uploaded: Any) -> str:
    suffix = uploaded.name.lower().rsplit(".", 1)[-1] if "." in uploaded.name else ""
    if suffix == "txt" or suffix == "md":
        return uploaded.getvalue().decode("utf-8", errors="replace")
    if suffix == "pdf":
        if PdfReader is None:
            raise RuntimeError("PDF support is unavailable. Install the pypdf dependency.")
        reader = PdfReader(uploaded)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == "docx":
        if Document is None:
            raise RuntimeError("Word document support is unavailable. Install python-docx.")
        doc = Document(uploaded)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    raise ValueError("Unsupported file type. Upload PDF, DOCX, TXT, or Markdown.")


def document_page() -> None:
    page_header("Turn reading into understanding", "Document analyzer", "Upload your notes or course material to extract text and build summaries, revision aids, definitions, and practice prompts.")
    uploaded = st.file_uploader("Choose a document", type=["pdf", "docx", "txt", "md"], help="Supported: PDF, DOCX, TXT, Markdown")
    if uploaded:
        try:
            text = extract_uploaded_file(uploaded)
            if not text.strip():
                st.error("No readable text was found. For PDFs, confirm the pages contain selectable text rather than only scanned images.")
            else:
                st.session_state.document_text = text[:60000]
                st.session_state.document_name = uploaded.name
                st.success(f"Extracted {len(text):,} characters from **{uploaded.name}**. Content is held in this session only.")
        except Exception as exc:
            st.error(f"Could not read this document: {exc}")
    text = st.session_state.document_text
    if text:
        st.caption(f"Current document: {st.session_state.document_name} · {len(text):,} characters available for analysis")
        action = st.selectbox("What would you like to create?", ["Summarize document", "Extract important topics", "Create revision notes", "Generate practice questions", "Find key definitions", "Explain a difficult concept", "Generate a study guide"])
        concept = ""
        if action == "Explain a difficult concept":
            concept = st.text_input("Concept to explain", placeholder="Name the concept from your document")
        if st.button("Analyze document", type="primary", key="analyze_document"):
            if action == "Explain a difficult concept" and not concept.strip():
                st.warning("Enter the concept you want explained.")
            else:
                prompt = f"You are an educational study assistant. Work only from the document excerpt and distinguish direct evidence from any reasonable inference. Task: {action}. {('Focus concept: ' + concept + '.') if concept else ''} Format the answer clearly with headings and concise bullet points. If the information is absent, say so.\n\nDOCUMENT EXCERPT:\n{text[:24000]}"
                with st.spinner("Analyzing your document…"):
                    result = ai_generate(prompt)
                if result:
                    st.session_state.document_result = result
                    st.session_state.document_result_mode = "Gemini"
                else:
                    st.session_state.document_result = local_text_fallback(text, action)
                    st.session_state.document_result_mode = "Local demo tools"
                    if st.session_state.last_ai_error:
                        st.warning(st.session_state.last_ai_error)
                add_activity(f"Analyzed document · {action.lower()}")
        if st.session_state.get("document_result"):
            st.markdown(f"<span class='status-pill'>{st.session_state.get('document_result_mode', 'Analysis')}</span>", unsafe_allow_html=True)
            st.markdown(st.session_state.document_result)
        with st.expander("Preview extracted text"):
            st.text(text[:5000] + ("\n…" if len(text) > 5000 else ""))
        if st.button("Clear document from this session", key="clear_doc"):
            st.session_state.document_text = ""
            st.session_state.document_name = ""
            st.session_state.document_result = ""
            st.rerun()
    else:
        st.info("Upload a document to begin. Extracted content stays in the current Streamlit session; avoid uploading sensitive personal information.")


def analytics_page() -> None:
    page_header("See your learning patterns", "Learning analytics", "Explore your study time, practice performance, consistency, and plan completion. Charts use only activity recorded in this session.")
    sessions = st.session_state.study_sessions
    attempts = st.session_state.quiz_attempts + st.session_state.assessment_attempts
    tasks = st.session_state.study_tasks
    distinct_days = len({s["date"] for s in sessions})
    total_minutes = sum(int(s["minutes"]) for s in sessions)
    avg = round(float(np.mean([a["percent"] for a in attempts]))) if attempts else None
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Hours logged", f"{total_minutes/60:.1f}", "Recorded from completed tasks or manual logs", "◷")
    with c2: metric_card("Active days", str(distinct_days), "Days with at least one recorded study session", "◈")
    with c3: metric_card("Average score", f"{avg}%" if avg is not None else "—", f"{len(attempts)} completed attempt(s)" if attempts else "No quiz or assessment attempts yet", "◎")
    with c4: metric_card("Tasks complete", f"{sum(t['completed'] for t in tasks)}/{len(tasks)}" if tasks else "—", "From your saved study plans" if tasks else "Create a study plan to track tasks", "✧")
    st.write("")
    tab1, tab2, tab3 = st.tabs(["Study rhythm", "Performance", "Plan completion"])
    with tab1:
        st.markdown("### Weekly study hours")
        if sessions:
            start = date.today() - timedelta(days=6)
            rows = []
            for i in range(7):
                d = start + timedelta(days=i)
                mins = sum(int(s["minutes"]) for s in sessions if s["date"] == d.isoformat())
                rows.append({"Day": d.strftime("%a · %d"), "Hours": mins / 60, "Date": d.isoformat()})
            fig = px.bar(pd.DataFrame(rows), x="Day", y="Hours", color_discrete_sequence=["#76A9FA"], hover_data=["Date"])
            fig.update_layout(xaxis_title="", yaxis_title="Hours")
            st.plotly_chart(chart_layout(fig, 320), use_container_width=True)
            st.markdown(f"Study consistency: **{distinct_days} day(s)** recorded in this session. A consistent, sustainable routine often helps retention; use your own course demands to choose a realistic pace.")
        else:
            st.info("No study sessions recorded yet. Complete a planner task or use the form below to log a session.")
        with st.expander("Log a study session"):
            with st.form("log_session_form"):
                c1, c2, c3 = st.columns(3)
                subject = c1.selectbox("Subject", SUBJECTS, key="log_subject")
                minutes = c2.number_input("Minutes studied", min_value=1, max_value=720, value=30, step=5, key="log_minutes")
                session_day = c3.date_input("Study date", value=date.today(), max_value=date.today(), key="log_date")
                log = st.form_submit_button("Save session")
            if log:
                st.session_state.study_sessions.append({"date": session_day.isoformat(), "minutes": int(minutes), "subject": subject, "source": "manual log"})
                add_activity(f"Logged {minutes} study minutes · {subject}")
                st.success("Study session recorded.")
                st.rerun()
    with tab2:
        st.markdown("### Quiz score trends")
        if attempts:
            frame = pd.DataFrame([{"Date": a.get("date", ""), "Assessment": a.get("topic", a.get("subject", "Practice")), "Subject": a.get("subject", "Other"), "Score (%)": a["percent"]} for a in attempts])
            frame["Attempt"] = np.arange(1, len(frame) + 1)
            fig = px.line(frame, x="Attempt", y="Score (%)", color="Subject", markers=True, hover_data=["Date", "Assessment"], color_discrete_sequence=["#76A9FA", "#9B8AFB", "#55C99A", "#4C83D8", "#D6A75E"])
            fig.update_layout(xaxis_title="Attempt order", yaxis_title="Score (%)", yaxis_range=[0, 100])
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True)
            subj = frame.groupby("Subject", as_index=False)["Score (%)"].mean()
            subj["Score (%)"] = subj["Score (%)"].round(1)
            st.markdown("### Subject-wise performance")
            fig2 = px.bar(subj, x="Subject", y="Score (%)", color="Score (%)", color_continuous_scale=["#584B8D", "#76A9FA"], range_y=[0, 100])
            fig2.update_layout(coloraxis_showscale=False, xaxis_title="")
            st.plotly_chart(chart_layout(fig2, 280), use_container_width=True)
        else:
            st.info("Complete a quiz or learning assessment to see score trends and subject comparisons.")
    with tab3:
        st.markdown("### Completed versus pending tasks")
        if tasks:
            completed = sum(bool(t["completed"]) for t in tasks)
            frame = pd.DataFrame([{"Status": "Completed", "Tasks": completed}, {"Status": "Pending", "Tasks": len(tasks)-completed}])
            fig = px.pie(frame, names="Status", values="Tasks", hole=.66, color="Status", color_discrete_map={"Completed": "#55C99A", "Pending": "#4C83D8"})
            fig.update_traces(textinfo="label+value", textfont_color="#26334B")
            st.plotly_chart(chart_layout(fig, 310), use_container_width=True)
            st.progress(completed / len(tasks), text=f"{completed} complete · {len(tasks)-completed} pending")
        else:
            st.info("Your task progress visualization appears after you build a study plan.")


def settings_page() -> None:
    page_header("Make it yours", "Settings and about", "Manage your learning preferences and AI configuration. Your personal learning state is stored in this browser session.")
    tab1, tab2, tab3 = st.tabs(["Profile", "AI settings", "About & privacy"])
    with tab1:
        profile = st.session_state.profile
        with st.form("profile_form"):
            name = st.text_input("Display name", value=profile.get("name", "Student"))
            level = st.selectbox("Academic level", LEVELS, index=LEVELS.index(profile.get("level", "High school")) if profile.get("level") in LEVELS else 1)
            language = st.selectbox("Preferred language", ["English", "Roman Urdu"], index=0 if profile.get("language", "English") == "English" else 1)
            save = st.form_submit_button("Save preferences", use_container_width=True)
        if save:
            if not name.strip():
                st.error("Please enter a display name.")
            else:
                st.session_state.profile = {"name": name.strip(), "level": level, "language": language}
                add_activity("Updated learning preferences")
                st.success("Profile preferences saved for this session.")
    with tab2:
        st.markdown("### Gemini connection")
        st.caption("The API key is read from GEMINI_API_KEY / GOOGLE_API_KEY in your environment or Streamlit Secrets. It is never stored in this form or displayed.")
        st.selectbox("Gemini model", ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"], key="gemini_model")
        configured = bool(get_api_key())
        st.markdown(f"<span class='status-pill'>{'API key detected' if configured else 'Demo mode · no key detected'}</span>", unsafe_allow_html=True)
        if genai is None:
            st.warning("The Google GenAI SDK is not installed. Install the dependencies in requirements.txt to enable live Gemini requests.")
        if st.button("Validate Gemini connection", key="validate_gemini"):
            if not configured:
                st.warning("No API key found. Add it to Streamlit Secrets or the GEMINI_API_KEY environment variable.")
            else:
                with st.spinner("Checking the selected Gemini model…"):
                    response = ai_generate("Reply with exactly: connection ok")
                if response:
                    st.success(f"Connection validated. Model response: {response[:180]}")
                else:
                    st.error(st.session_state.last_ai_error or "Could not validate the connection. Check your model and key.")
    with tab3:
        st.markdown("### EduGenius AI")
        st.write("An educational learning assistant for concept explanations, self-assessment, study planning, quizzes, document review, and learning analytics.")
        st.markdown("**Privacy:** This app keeps profile preferences and learning activity in Streamlit session state; that state is not a durable account database and may reset when the session ends. Uploaded documents are processed in-session and are not intentionally written to app files. When Gemini is configured, relevant prompts and text excerpts are sent to Google's API for processing under its applicable terms. Avoid uploading sensitive personal or confidential material.")
        st.markdown("**Learning note:** AI-generated study content can contain mistakes. Check important academic claims against your course materials or trusted sources.")
        if st.button("Reset all session learning data", key="reset_all"):
            for key in ["study_tasks", "study_sessions", "quiz_attempts", "assessment_attempts", "activities", "chat_history", "active_assessment", "assessment_result", "active_quiz", "quiz_result", "document_text", "document_name", "document_result"]:
                st.session_state[key] = [] if key in {"study_tasks", "study_sessions", "quiz_attempts", "assessment_attempts", "activities", "chat_history"} else None if key in {"active_assessment", "assessment_result", "active_quiz", "quiz_result"} else ""
            st.success("Session learning data has been reset.")
            st.rerun()


def render_sidebar() -> str:
    if st.session_state.get("_route_pending") in PAGE_OPTIONS:
        st.session_state.nav_page = st.session_state.pop("_route_pending")
    with st.sidebar:
        st.markdown("<div style='padding:.65rem .35rem 1.15rem'><div style='font:800 1.38rem &quot;Plus Jakarta Sans&quot;,sans-serif;letter-spacing:-.045em;color:#F7FAFF'>✦ EduGenius <span style='background:linear-gradient(90deg,#5268E8,#8B5CF6);-webkit-background-clip:text;background-clip:text;color:transparent'>AI</span></div><div style='color:#8290A3;font-size:.68rem;font-weight:700;letter-spacing:.13em;margin-top:.32rem'>SMART LEARNING WORKSPACE</div></div>", unsafe_allow_html=True)
        st.markdown("<div class='section-kicker'>Workspace</div>", unsafe_allow_html=True)
        nav_icons = {"Dashboard": "⌂", "Learning Assessment": "◎", "AI Study Tutor": "✦", "Personalized Study Planner": "▦", "Smart Quiz Generator": "✓", "Document Analyzer": "▤", "Learning Analytics": "↗", "Settings and About": "⚙"}
        selected = st.radio("Navigate", PAGE_OPTIONS, key="nav_page", label_visibility="collapsed", format_func=lambda page: f"{nav_icons.get(page, '•')}   {page}")
        st.divider()
        name = html_escape(str(st.session_state.profile.get("name", "Student")))
        st.markdown(f"<div class='glass-card' style='padding:.9rem'><div style='color:#5268E8;font-weight:700'>◉ &nbsp;{name}</div><div class='small'>{st.session_state.profile.get('level', 'High school')} learner</div></div>", unsafe_allow_html=True)
        st.markdown("<div style='color:#8290A3;font-size:.72rem;margin-top:1rem'>EDUGENIUS AI · v1.0</div>", unsafe_allow_html=True)
    return selected


def main() -> None:
    st.set_page_config(page_title="EduGenius AI · Smart Learning Assistant", page_icon="✦", layout="wide", initial_sidebar_state="expanded")
    apply_theme()
    init_state()
    selected = render_sidebar()
    routes = {
        "Dashboard": dashboard_page,
        "Learning Assessment": assessment_page,
        "AI Study Tutor": tutor_page,
        "Personalized Study Planner": planner_page,
        "Smart Quiz Generator": quiz_page,
        "Document Analyzer": document_page,
        "Learning Analytics": analytics_page,
        "Settings and About": settings_page,
    }
    routes[selected]()
    st.markdown("<div style='margin-top:2.4rem;padding:.85rem 0;border-top:1px solid rgba(160,174,192,.12);color:#8290A3;font-size:.75rem'>EduGenius AI · Learn with curiosity, build with confidence.</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    if get_script_run_ctx(suppress_warning=True) is None:
        raise SystemExit("Run this app with `python -m streamlit run streamlit_app.py`.")
    main()
