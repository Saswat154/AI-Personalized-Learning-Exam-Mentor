"""
AI Notes Generator UI with TXT and PDF export.
"""
import streamlit as st
from config.constants import NOTES_STYLES, NOTES_TYPES
from database.db import get_db_session
from database import repository as repo
from rag.retrieval_pipeline import RetrievalPipeline
from ai_engine.notes_generator import NotesGeneratorService, export_notes_to_pdf_bytes
from ai_engine.gemini_client import GeminiServiceError


def render_notes(user_id: int) -> None:
    st.markdown("## AI Notes Generator")
    st.caption("Generate structured revision notes from any topic or your uploaded PDF documents.")

    with get_db_session() as db:
        docs = repo.list_user_documents(db, user_id)
        doc_map = {"None (Topic-based)": None} | {d.filename: d.id for d in docs}

    col1, col2 = st.columns(2)
    with col1:
        topic = st.text_input("Topic or Chapter Name", placeholder="e.g., Logistic Regression, Photosynthesis")
        note_type = st.selectbox("Notes Type", NOTES_TYPES)
    with col2:
        selected_doc = st.selectbox("Source Document (Optional)", list(doc_map.keys()))
        style = st.selectbox("Format / Style", NOTES_STYLES)

    if st.button("Generate Notes"):
        if not topic.strip():
            st.warning("Please enter a topic name.")
        else:
            with st.spinner("Generating study notes with Gemini..."):
                try:
                    excerpts = None
                    doc_id = doc_map[selected_doc]
                    if doc_id is not None:
                        excerpts = RetrievalPipeline().retrieve_context(
                            question=topic.strip(), user_id=user_id, document_id=doc_id, top_k=6
                        )
                    content, sources = NotesGeneratorService().generate_notes(
                        topic=topic.strip(),
                        note_type=note_type,
                        style=style,
                        document_excerpts=excerpts,
                    )
                    with get_db_session() as db:
                        repo.save_generated_note(
                            db=db,
                            user_id=user_id,
                            title=topic.strip(),
                            note_type=note_type,
                            style=style,
                            content=content,
                            sources_text=sources,
                        )
                        repo.log_study_session(db, user_id, "notes", subject=note_type, topic=topic.strip(), duration_minutes=10)
                    st.session_state["latest_note"] = {
                        "title": topic.strip(),
                        "content": content,
                        "sources": sources,
                    }
                except GeminiServiceError as exc:
                    st.error(str(exc))

    latest = st.session_state.get("latest_note")
    if latest:
        st.markdown("---")
        st.markdown(f"### {latest['title']}")
        if latest["sources"]:
            st.caption(f"Sources: {latest['sources']}")
        st.markdown(latest["content"])

        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "Download as TXT",
                data=latest["content"],
                file_name=f"{latest['title'].replace(' ', '_')}_notes.txt",
                mime="text/plain",
            )
        with d2:
            pdf_bytes = export_notes_to_pdf_bytes(latest["title"], latest["content"])
            st.download_button(
                "Download as PDF",
                data=pdf_bytes,
                file_name=f"{latest['title'].replace(' ', '_')}_notes.pdf",
                mime="application/pdf",
            )

    with get_db_session() as db:
        saved_notes = repo.list_user_notes(db, user_id)
        if saved_notes:
            with st.expander("Saved Notes History"):
                for n in saved_notes[:10]:
                    st.markdown(f"**{n.title}** ({n.note_type} | {n.style}) — `{n.created_at.strftime('%Y-%m-%d %H:%M')}`")
                    st.markdown(n.content[:400] + ("..." if len(n.content) > 400 else ""))
                    st.markdown("---")
