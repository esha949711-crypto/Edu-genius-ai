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
            fig.update_traces(textinfo="label+value", textfont_color="#E8EDF5")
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
            for key in ["study_tasks", "study_sessions", "quiz_attempts", "assessment_attempts", "activities", "chat_history", "active_assessment", "assessment_result", "active_quiz", "quiz_result", "document_text", "document_name", "document_result", "document_result_mode", "planner_subjects"]:
                st.session_state[key] = [] if key in {"study_tasks", "study_sessions", "quiz_attempts", "assessment_attempts", "activities", "chat_history", "planner_subjects"} else None if key in {"active_assessment", "assessment_result", "active_quiz", "quiz_result"} else ""
            st.success("Session learning data has been reset.")
            st.rerun()


def render_sidebar() -> str:
    if st.session_state.get("_route_pending") in PAGE_OPTIONS:
        st.session_state.nav_page = st.session_state.pop("_route_pending")
    with st.sidebar:
        st.markdown("<div style='padding:.5rem 0 1rem'><div style='font:700 1.35rem DM Sans;color:#E8EDF5'>✦ EduGenius<span style='color:#76A9FA'> AI</span></div><div style='color:#A0AEC0;font-size:.79rem;margin-top:.2rem'>SMART LEARNING ASSISTANT</div></div>", unsafe_allow_html=True)
        st.markdown("<div class='section-kicker'>Workspace</div>", unsafe_allow_html=True)
        selected = st.radio("Navigate", PAGE_OPTIONS, key="nav_page", label_visibility="collapsed")
        st.divider()
        name = st.session_state.profile.get("name", "Student")
        st.markdown(f"<div class='glass-card' style='padding:.9rem'><div style='color:#76A9FA;font-weight:700'>◉ &nbsp;{name}</div><div class='small'>{st.session_state.profile.get('level', 'High school')} learner</div></div>", unsafe_allow_html=True)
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
        raise SystemExit("Run this app with `streamlit run app.py`.")
    main()

