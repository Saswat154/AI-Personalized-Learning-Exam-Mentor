"""
PDF Document Intelligence (RAG) UI: Upload, Manage, and Chat with Documents.
"""
from pathlib import Path
import streamlit as st
from config.settings import settings
from auth.security import sanitize_filename
from database.db import get_db_session
from database import repository as repo
from rag.pdf_processor import PDFProcessingError, compute_file_hash
from rag.retrieval_pipeline import RetrievalPipeline
from rag.vector_store import VectorStore
from ai_engine.gemini_client import GeminiServiceError


def render_documents(user_id: int) -> None:
    st.markdown("## PDF Document Intelligence (RAG)")
    st.caption("Upload study PDFs, inspect indexed chunks, and ask grounded questions with page citations.")

    uploaded_file = st.file_uploader(
        f"Upload a PDF (Max {settings.MAX_UPLOAD_SIZE_MB} MB)",
        type=["pdf"],
        key="pdf_uploader",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
            st.error(f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB limit.")
        elif st.button("Process & Index PDF"):
            file_hash = compute_file_hash(file_bytes)
            with get_db_session() as db:
                existing = repo.get_document_by_hash(db, user_id, file_hash)
                if existing:
                    st.warning(f"Duplicate detected: `{existing.filename}` is already indexed.")
                else:
                    safe_name = sanitize_filename(uploaded_file.name)
                    user_dir = settings.UPLOAD_DIR / f"user_{user_id}"
                    user_dir.mkdir(parents=True, exist_ok=True)
                    dest_path = user_dir / f"{file_hash[:8]}_{safe_name}"
                    dest_path.write_bytes(file_bytes)

                    doc = repo.create_document(
                        db=db,
                        user_id=user_id,
                        filename=safe_name,
                        file_path=str(dest_path),
                        file_hash=file_hash,
                        file_size_bytes=len(file_bytes),
                    )
                    doc_id = doc.id

                    with st.spinner("Extracting text, chunking, and generating embeddings..."):
                        try:
                            pipeline = RetrievalPipeline()
                            pages, chunks = pipeline.index_pdf(
                                file_path=str(dest_path),
                                document_id=doc_id,
                                user_id=user_id,
                                filename=safe_name,
                            )
                            repo.update_document_indexing(db, user_id, doc_id, pages, chunks, True)
                            repo.log_study_session(db, user_id, "rag", subject="PDF Indexing", topic=safe_name, duration_minutes=5)
                            st.success(f"Indexed `{safe_name}` ({pages} pages, {chunks} chunks).")
                        except PDFProcessingError as exc:
                            repo.delete_user_document(db, user_id, doc_id)
                            dest_path.unlink(missing_ok=True)
                            st.error(str(exc))

    st.markdown("---")
    st.markdown("### Your Uploaded Documents")
    with get_db_session() as db:
        docs = repo.list_user_documents(db, user_id)
        doc_list = [
            {
                "id": d.id,
                "filename": d.filename,
                "file_path": d.file_path,
                "size_kb": round(d.file_size_bytes / 1024, 1),
                "pages": d.page_count,
                "chunks": d.chunk_count,
                "indexed": d.is_indexed,
            }
            for d in docs
        ]

    if not doc_list:
        st.info("No PDFs uploaded yet. Upload a textbook chapter, lecture notes, or paper above.")
        return

    for d in doc_list:
        c1, c2, c3, c4 = st.columns([4, 2, 1, 1])
        with c1:
            st.markdown(f"**{d['filename']}** — {d['size_kb']} KB | {d['pages']} pages | {d['chunks']} chunks")
        with c2:
            st.caption("Indexed" if d["indexed"] else "Not Indexed")
        with c3:
            if st.button("Reprocess", key=f"reproc_{d['id']}"):
                with st.spinner("Reprocessing..."):
                    try:
                        VectorStore().delete_document_chunks(user_id, d["id"])
                        pages, chunks = RetrievalPipeline().index_pdf(
                            d["file_path"], d["id"], user_id, d["filename"]
                        )
                        with get_db_session() as db:
                            repo.update_document_indexing(db, user_id, d["id"], pages, chunks, True)
                        st.success("Reprocessed!")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
        with c4:
            if st.button("Delete", key=f"del_doc_{d['id']}"):
                VectorStore().delete_document_chunks(user_id, d["id"])
                Path(d["file_path"]).unlink(missing_ok=True)
                with get_db_session() as db:
                    repo.delete_user_document(db, user_id, d["id"])
                st.rerun()

    st.markdown("---")
    st.markdown("### Ask Your Documents (Grounded RAG Q&A)")
    doc_filter_options = {"All My Documents": None} | {d["filename"]: d["id"] for d in doc_list}
    selected_doc_label = st.selectbox("Filter by Document", list(doc_filter_options.keys()))
    rag_question = st.text_input("Enter your question about the uploaded PDF(s)")

    if st.button("Search & Answer") and rag_question.strip():
        with st.spinner("Retrieving relevant passages and generating answer..."):
            try:
                pipeline = RetrievalPipeline()
                answer, hits = pipeline.answer_question(
                    question=rag_question.strip(),
                    user_id=user_id,
                    document_id=doc_filter_options[selected_doc_label],
                )
                st.markdown("#### Answer")
                st.markdown(answer)

                if hits:
                    with st.expander("Source References"):
                        for h in hits:
                            st.markdown(f"**{h['filename']} — Page {h['page_number']}** (Relevance: {h['score']})")
                            st.caption(h["text"][:350] + ("..." if len(h["text"]) > 350 else ""))

                with get_db_session() as db:
                    repo.log_study_session(db, user_id, "rag", subject=selected_doc_label, topic=rag_question[:60], duration_minutes=10)
            except GeminiServiceError as exc:
                st.error(str(exc))
