"""
ChatGPT-style AI Study Assistant UI with 5 explanation modes and conversation history.
"""
import streamlit as st
from config.constants import EXPLANATION_MODES
from database.db import get_db_session
from database import repository as repo
from ai_engine.study_assistant import StudyAssistantService
from ai_engine.gemini_client import GeminiServiceError


def render_study_assistant(user_id: int) -> None:
    st.markdown("## AI Study Assistant")
    st.caption("Ask any educational question and choose an explanation mode tailored to your goal.")

    col_mode, col_conv, col_new = st.columns([2, 3, 1])
    with col_mode:
        mode = st.selectbox("Explanation Mode", list(EXPLANATION_MODES.keys()), key="assistant_mode")

    with get_db_session() as db:
        convs = repo.list_user_conversations(db, user_id)
        conv_options = {f"{c.title} ({c.updated_at.strftime('%m/%d %H:%M')})": c.id for c in convs}

    with col_new:
        st.write("")
        st.write("")
        if st.button("New Chat", use_container_width=True):
            with get_db_session() as db:
                new_conv = repo.create_conversation(db, user_id, "New Study Session", mode)
                st.session_state["active_conv_id"] = new_conv.id
            st.rerun()

    with col_conv:
        if conv_options:
            labels = list(conv_options.keys())
            selected_label = st.selectbox("Conversation History", labels, key="conv_selector")
            selected_conv_id = conv_options[selected_label]
            if st.session_state.get("active_conv_id") not in conv_options.values():
                st.session_state["active_conv_id"] = selected_conv_id
            else:
                st.session_state["active_conv_id"] = selected_conv_id
        else:
            st.session_state["active_conv_id"] = None

    active_conv_id = st.session_state.get("active_conv_id")

    if active_conv_id:
        if st.button("Delete Current Conversation"):
            with get_db_session() as db:
                repo.delete_user_conversation(db, user_id, active_conv_id)
            st.session_state["active_conv_id"] = None
            st.rerun()

        with get_db_session() as db:
            messages = repo.get_conversation_messages(db, user_id, active_conv_id)
            msg_list = [
                {
                    "role": m.role,
                    "content": m.content,
                    "time": m.created_at.strftime("%H:%M"),
                }
                for m in messages
            ]
    else:
        msg_list = []

    # Render chat history
    for m in msg_list:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            st.caption(m["time"])

    # Chat input
    user_prompt = st.chat_input("Ask a question, request an example, or paste a concept...")
    if user_prompt:
        if not active_conv_id:
            with get_db_session() as db:
                conv = repo.create_conversation(
                    db, user_id, title=user_prompt[:45], mode=mode
                )
                active_conv_id = conv.id
                st.session_state["active_conv_id"] = active_conv_id

        with get_db_session() as db:
            repo.add_chat_message(db, user_id, active_conv_id, "user", user_prompt)

        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking with Gemini..."):
                try:
                    service = StudyAssistantService()
                    reply = service.ask(
                        question=user_prompt,
                        mode=mode,
                        history=[{"role": m["role"], "content": m["content"]} for m in msg_list],
                    )
                    st.markdown(reply)
                    with get_db_session() as db:
                        repo.add_chat_message(db, user_id, active_conv_id, "assistant", reply)
                        repo.log_study_session(db, user_id, "chat", subject=mode, topic=user_prompt[:60], duration_minutes=10)
                except GeminiServiceError as exc:
                    st.error(str(exc))
