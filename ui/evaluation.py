"""
AI Descriptive Answer Evaluator UI.
"""
import streamlit as st
from database.db import get_db_session
from database import repository as repo
from rag.retrieval_pipeline import RetrievalPipeline
from ai_engine.answer_evaluator import AnswerEvaluatorService
from ai_engine.gemini_client import GeminiServiceError


def render_evaluation(user_id: int) -> None:
    st.markdown("## AI Descriptive Answer Evaluator")
    st.caption(
        "Submit a descriptive answer for AI rubric evaluation. "
        "Note: AI scores are estimates to guide your learning, not official grades."
    )

    with get_db_session() as db:
        docs = repo.list_user_documents(db, user_id)
        doc_map = {"None": None} | {d.filename: d.id for d in docs}

    col1, col2 = st.columns(2)
    with col1:
        subject = st.text_input("Subject", value="Machine Learning")
        topic = st.text_input("Topic", value="Bias-Variance Tradeoff")
    with col2:
        selected_doc = st.selectbox("Compare Against Document (Optional)", list(doc_map.keys()))

    question = st.text_area("Question", placeholder="e.g., Explain the bias-variance tradeoff in supervised learning.")
    student_answer = st.text_area("Your Descriptive Answer", height=160, placeholder="Write your detailed answer here...")

    if st.button("Evaluate Answer"):
        if not question.strip() or not student_answer.strip():
            st.warning("Please enter both a question and your answer.")
        else:
            with st.spinner("Evaluating your answer with Gemini..."):
                try:
                    refs = None
                    doc_id = doc_map[selected_doc]
                    if doc_id is not None:
                        refs = RetrievalPipeline().retrieve_context(
                            question=question.strip(), user_id=user_id, document_id=doc_id, top_k=4
                        )
                    result = AnswerEvaluatorService().evaluate(
                        subject=subject.strip(),
                        topic=topic.strip(),
                        question=question.strip(),
                        student_answer=student_answer.strip(),
                        reference_excerpts=refs,
                    )
                    with get_db_session() as db:
                        repo.save_answer_evaluation(
                            db=db,
                            user_id=user_id,
                            subject=subject.strip(),
                            topic=topic.strip(),
                            question=question.strip(),
                            student_answer=student_answer.strip(),
                            score_out_of_10=result["score_out_of_10"],
                            feedback_dict=result,
                            model_answer=result.get("model_answer", ""),
                        )
                        repo.log_study_session(db, user_id, "evaluation", subject=subject.strip(), topic=topic.strip(), duration_minutes=10)

                    st.success(f"Estimated Score: **{result['score_out_of_10']} / 10**")
                    st.markdown(f"**Reasoning:** {result.get('reasoning', '')}")

                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown("#### Correct Points")
                        for p in result.get("correct_points", []):
                            st.markdown(f"- ✅ {p}")
                        st.markdown("#### Incorrect Concepts")
                        for p in result.get("incorrect_concepts", []):
                            st.markdown(f"- ❌ {p}")
                    with c2:
                        st.markdown("#### Missing Points")
                        for p in result.get("missing_points", []):
                            st.markdown(f"- ⚠️ {p}")
                        st.markdown("#### Suggested Improvements")
                        for p in result.get("suggested_improvements", []):
                            st.markdown(f"- 💡 {p}")

                    with st.expander("Ideal Model Answer"):
                        st.markdown(result.get("model_answer", ""))
                except GeminiServiceError as exc:
                    st.error(str(exc))
