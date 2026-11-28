# EduGenius AI — Smart Learning Assistant

EduGenius AI is a multi-page Streamlit learning assistant with a premium **light theme** with a white, blue, and violet visual system. It includes a dashboard, learning assessment, Gemini-powered tutor, personalized weekly planner, quiz generator, PDF/DOCX/TXT/Markdown analyzer, interactive Plotly analytics, and profile/AI settings.

## Features

- **Dashboard:** session-based study time, completed sessions, quiz performance, plan progress, recent activity, upcoming tasks, and subject results.
- **Learning assessment:** subject and academic-level selection, five MCQs, scored answers, strengths/areas to review, and recommendations.
- **AI study tutor:** follow-up chat with beginner/intermediate/advanced levels, English/Roman Urdu, and four guided modes: concept explanation, step-by-step problem solving, exam revision, and Socratic coaching. Gemini answers are enabled when configured; a clearly identified demo response is used otherwise.
- **Study planner:** creates a seven-day schedule from selected subjects and a stated goal, includes revision/practice blocks, and allows tasks to be checked off.
- **Quiz generator:** generates MCQs for a subject/topic/difficulty using Gemini; if no AI is configured or a response cannot be parsed, the app uses a labeled foundational subject question bank. Scoring and explanations are shown after submission.
- **Document analyzer:** extracts text from PDF, DOCX, TXT, and Markdown and provides summaries, topic extraction, revision notes, practice prompts, definitions, concept explanations, or a study guide. Local demo-mode tools are labeled as such.
- **Learning analytics:** interactive Plotly charts for weekly study hours, scores, subject comparisons, and task completion; includes manual session logging.
- **Settings and privacy:** learner preferences, model selection, an API validation action, privacy information, and a session-data reset control.

The app does **not** fabricate student activity. Charts and metrics use only data entered or generated from actions in the current Streamlit session; empty states are shown until relevant records exist.

## Requirements

- Python 3.10 or newer
- A Google Gemini API key for live AI features (optional; the app runs in demo mode without one)

## Run locally

```bash
cd EduGenius-AI
python -m venv .venv
source .venv/bin/activate       # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).
Run the app with `python -m streamlit run app.py`, not `python app.py`; direct Python execution exits with a launch hint because Streamlit apps need its script context.

## Configure Gemini securely

The app reads a key from the `GEMINI_API_KEY` or `GOOGLE_API_KEY` environment variable, or from Streamlit Secrets. **Never put a real API key in source code, commit it to Git, or share it publicly.**

### Environment variable

```bash
export GEMINI_API_KEY="your-google-ai-studio-key"
python -m streamlit run app.py
```

### Streamlit Secrets (local)

1. Create `.streamlit/secrets.toml` (the example is `.streamlit/secrets.toml.example`).
2. Add your key:

   ```toml
   GEMINI_API_KEY = "your-google-ai-studio-key"
   ```

3. Keep `.streamlit/secrets.toml` out of version control; it is ignored by `.gitignore`.

The model can be selected in **Settings and About → AI settings**. Use **Validate Gemini connection** to test the selected model. Keys are not shown in the interface.

## Deploy to Streamlit Community Cloud

1. Push the contents of this project to a GitHub repository. Do not commit real secrets.
2. In Streamlit Community Cloud, choose **New app**, select the repository and branch, and set the main file path to `streamlit_app.py`.
3. In the app's **Advanced settings → Secrets**, add:

   ```toml
   GEMINI_API_KEY = "your-google-ai-studio-key"
   ```

4. Deploy. Streamlit Cloud installs dependencies from `requirements.txt`. The app also works without secrets in demo mode.

## Data and privacy notes

Profile preferences, chat history, plans, quizzes, assessment results, and uploaded document text are held in `st.session_state` for the active Streamlit session. They are not an account-backed database and may be cleared when the session ends or the app restarts. Uploaded content is processed in memory by this app; when Gemini is configured, relevant prompts or document excerpts are sent to Google's API. Do not upload confidential or sensitive personal information. Review Google's current service terms and data-handling policy before enabling Gemini for a particular use case.

AI-generated educational content can contain errors. Verify important claims and solutions against course materials or trusted references.

## Project files

```text
EduGenius-AI/
├── streamlit_app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .streamlit/
    └── secrets.toml.example
```
