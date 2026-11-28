from __future__ import annotations

import json
import os
import re
import uuid
from collections import Counter
from datetime import date, datetime, timedelta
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
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
      :root { --bg:#070B18; --panel:#111A33; --cyan:#35D9FF; --violet:#A78BFA; --blue:#527BFF; --mint:#55E6B1; --text:#F4F7FF; --muted:#A5B1CA; }
      html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--text); }
      .stApp { background: radial-gradient(ellipse at 10% 0%, rgba(82,123,255,.12), transparent 30%), radial-gradient(ellipse at 90% 10%, rgba(167,139,250,.10), transparent 28%), var(--bg); }
      [data-testid="stHeader"] { background:rgba(7,11,24,.72); }
      [data-testid="stSidebar"] { background:linear-gradient(180deg,#0c1226,#090e1c); border-right:1px solid rgba(165,177,202,.12); }
      [data-testid="stSidebar"] * { color:var(--text); }
      h1,h2,h3,h4 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.025em; color:var(--text) !important; }
      p, label, span, li { color:inherit; }
      .muted { color:var(--muted); }
      .hero { padding:1.55rem 1.8rem; border:1px solid rgba(53,217,255,.22); border-radius:22px; background:linear-gradient(115deg,rgba(17,26,51,.94),rgba(28,31,68,.72) 60%,rgba(31,24,61,.72)); box-shadow:0 14px 42px rgba(0,0,0,.22), inset 0 1px rgba(255,255,255,.04); position:relative; overflow:hidden; }
      .hero:after { content:''; position:absolute; width:210px;height:210px;right:-60px;top:-125px;border-radius:50%;background:rgba(53,217,255,.16);filter:blur(36px); }
      .eyebrow { color:var(--cyan); font-size:.74rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }
      .hero-title { font:700 2rem 'Space Grotesk',sans-serif; margin:.42rem 0 .25rem; color:var(--text); }
      .hero-copy { color:var(--muted); margin:0; max-width:720px; }
      .metric-card, .glass-card { background:linear-gradient(145deg,rgba(19,29,56,.86),rgba(14,21,42,.82)); border:1px solid rgba(165,177,202,.12); border-radius:18px; padding:1.1rem 1.15rem; box-shadow:0 10px 28px rgba(0,0,0,.14),inset 0 1px rgba(255,255,255,.035); height:100%; }
      .metric-label { color:var(--muted); font-size:.82rem; margin-bottom:.52rem; }
      .metric-value { color:var(--text); font:700 1.75rem 'Space Grotesk',sans-serif; line-height:1.1; }
      .metric-note { color:#8290ad; font-size:.76rem; margin-top:.45rem; }
      .card-icon { color:var(--cyan); font-size:1.25rem; margin-bottom:.55rem; }
      .section-kicker { color:var(--cyan); text-transform:uppercase; letter-spacing:.14em; font-size:.72rem; font-weight:700; }
      .stButton>button { border-radius:11px; border:1px solid rgba(53,217,255,.3); background:linear-gradient(100deg,rgba(53,217,255,.15),rgba(167,139,250,.16)); color:#f6f8ff; font-weight:650; transition:.18s ease; }
      .stButton>button:hover { border-color:var(--cyan); box-shadow:0 0 18px rgba(53,217,255,.13); transform:translateY(-1px); color:white; }
      [data-testid="stFormSubmitButton"] button { background:linear-gradient(105deg,#3268de,#8062dd); border:0; }
      .stTextInput input, .stTextArea textarea, .stNumberInput input, [data-baseweb="select"] > div, [data-testid="stDateInput"] input { background:#0c142a !important; color:var(--text) !important; border-color:rgba(165,177,202,.18) !important; border-radius:10px !important; }
      [data-testid="stMetric"] { background:#111a33; padding:1rem; border-radius:15px; border:1px solid rgba(165,177,202,.12); }
      [data-testid="stMetricLabel"] { color:var(--muted) !important; }
      [data-testid="stMetricValue"] { color:var(--text) !important; }
      [data-testid="stAlert"] { border-radius:12px; }
      hr { border-color:rgba(165,177,202,.12); }
      .status-pill { display:inline-block;padding:.25rem .62rem;border-radius:999px;background:rgba(85,230,177,.12);color:#85f2c7;font-size:.75rem;border:1px solid rgba(85,230,177,.22); }
      .small { font-size:.86rem; color:var(--muted); }
      @media(max-width:700px){ .hero{padding:1.2rem}.hero-title{font-size:1.55rem}.metric-value{font-size:1.4rem} }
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
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    try:
        key = key or st.secrets.get("GEMINI_API_KEY") or st.secrets.get("GOOGLE_API_KEY")
    except Exception:
        pass
    return key.strip() if isinstance(key, str) and key.strip() else None


def ai_generate(prompt: str, *, json_mode: bool = False) -> str | None:
    """Call Gemini when configured. None signals the caller to use its disclosed demo fallback."""
    api_key = get_api_key()
    if not api_key or genai is None:
        return None
    model = st.session_state.get("gemini_model", "gemini-2.5-flash")
    try:
        client = genai.Client(api_key=api_key)
        config: dict[str, Any] = {"temperature": 0.35}
        if json_mode:
            config["response_mime_type"] = "application/json"
        response = client.models.generate_content(model=model, contents=prompt, config=config)
        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            st.session_state.last_ai_error = "Gemini returned an empty response. Please try again."
            return None
        st.session_state.last_ai_error = ""
        return text.strip()
    except Exception as exc:
        st.session_state.last_ai_error = f"Gemini could not complete the request ({type(exc).__name__}). Check your key, model name, and connection, then retry."
        return None
