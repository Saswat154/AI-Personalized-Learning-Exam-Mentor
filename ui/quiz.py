"""
AI Quiz Generator & Examination UI with timer, adaptive difficulty, and SQLite persistence.
"""
import time
import streamlit as st
from config.constants import QUIZ_DIFFICULTIES, QUIZ_QUESTION_COUNTS, QUIZ_QUESTION_TYPES
from database.db import get_db_session
from database import repository as repo
from rag.retrieval_pipeline import RetrievalPipeline
from ai_engine.quiz_generator import QuizGeneratorService, QuizValidationError
from ai_engine.gemini_client import GeminiServiceError
from learning.adaptive_quiz import recommend_difficulty
from learning.performance_analyzer import analyze_topic_performance


def render_quiz(user_id: int) -> None:
    st.markdown("## AI Quiz Generator & Exam")
    st.caption("Take timed quizzes from topics or uploaded PDFs. Answers lock upon submission.")

    with get_db_session() as db:
        docs = repo.list_user_documents(db, user_id)
        doc_map = {"None (Topic-based)": None} | {d.filename: d.id for d in docs}
        attempts = repo.list_user_quiz_attempts(db, user_id)

    perfs = analyze_topic_performance(attempts)
    perf_by_topic = {p.topic.lower(): p for p in perfs}

    col1, col2 = st.columns(2)
    with col1:
        subject = st.text_input("Subject", value="Computer Science")
        topic = st.text_input("Topic", value="Python Data Structures")
        num_q = st.selectbox("Number of Questions", QUIZ_QUESTION_COUNTS)
    with col2:
        selected_doc = st.selectbox("Source Document (Optional)", list(doc_map.keys()))
        q_type = st.selectbox("Question Type", QUIZ_QUESTION_TYPES)

        # Adaptive difficulty recommendation
        matched_perf = perf_by_topic.get(topic.strip().lower())
        rec_diff, rec_reason = recommend_difficulty(
            matched_perf.avg_accuracy if matched_perf else None,
            matched_perf.attempts if matched_perf else 0,
        )
        st.caption(f"Adaptive Recommendation: **{rec_diff}** — {rec_reason}")
        default_idx = QUIZ_DIFFICULTIES.index(rec_diff) if rec_diff in QUIZ_DIFFICULTIES else 1
        difficulty = st.selectbox("Difficulty", QUIZ_DIFFICULTIES, index=default_idx)

    if st.button("Generate Quiz"):
        if not subject.strip() or not topic.strip():
            st.warning("Please enter both Subject and Topic.")
        else:
            with st.spinner("Generating validated quiz questions..."):
                try:
                    excerpts = None
                    doc_id = doc_map[selected_doc]
                    if doc_id is not None:
                        excerpts = RetrievalPipeline().retrieve_context(
                            question=topic.strip(), user_id=user_id, document_id=doc_id, top_k=6
                        )
                    questions = QuizGeneratorService().generate_quiz(
                        subject=subject.strip(),
                        topic=topic.strip(),
                        num_questions=num_q,
                        difficulty=difficulty,
                        question_type=q_type,
                        document_excerpts=excerpts,
                    )
                    with get_db_session() as db:
                        quiz = repo.create_quiz_with_questions(
                            db=db,
                            user_id=user_id,
                            subject=subject.strip(),
                            topic=topic.strip(),
                            difficulty=difficulty,
                            question_type=q_type,
                            questions_data=questions,
                            source_document_id=doc_id,
                        )
                        q_records = [
                            {
                                "id": qq.id,
                                "question": qq.question_text,
                                "options": questions[idx]["options"],
                                "correct_answer": qq.correct_answer,
                                "explanation": qq.explanation,
                            }
                            for idx, qq in enumerate(quiz.questions)
                        ]
                        quiz_id = quiz.id

                    st.session_state["active_quiz"] = {
                        "quiz_id": quiz_id,
                        "subject": subject.strip(),
                        "topic": topic.strip(),
                        "difficulty": difficulty,
                        "question_type": q_type,
                        "questions": q_records,
                        "start_time": time.time(),
                        "submitted": False,
                        "results": None,
                    }
                    st.rerun()
                except (QuizValidationError, GeminiServiceError) as exc:
                    st.error(str(exc))

    active = st.session_state.get("active_quiz")
    if not active:
        return

    st.markdown("---")
    elapsed = int(time.time() - active["start_time"])
    st.markdown(f"### {active['subject']} — {active['topic']} ({active['difficulty']})")
    if not active["submitted"]:
        st.caption(f"Timer running: {elapsed // 60}m {elapsed % 60}s elapsed")

    with st.form("quiz_exam_form"):
        user_answers = {}
        for idx, q in enumerate(active["questions"], start=1):
            st.markdown(f"**Q{idx}. {q['question']}**")
            if q["options"]:
                user_answers[q["id"]] = st.radio(
                    f"Select answer for Q{idx}",
                    q["options"],
                    key=f"q_ans_{q['id']}",
                    disabled=active["submitted"],
                    label_visibility="collapsed",
                )
            else:
                user_answers[q["id"]] = st.text_input(
                    f"Your answer for Q{idx}",
                    key=f"q_ans_{q['id']}",
                    disabled=active["submitted"],
                )

        submitted_btn = st.form_submit_button("Submit Quiz", disabled=active["submitted"])

    if submitted_btn and not active["submitted"]:
        time_taken = int(time.time() - active["start_time"])
        correct_count = 0
        responses_data = []
        for q in active["questions"]:
            u_ans = str(user_answers.get(q["id"], "")).strip()
            c_ans = str(q["correct_answer"]).strip()
            is_corr = u_ans.lower() == c_ans.lower()
            if is_corr:
                correct_count += 1
            responses_data.append(
                {"question_id": q["id"], "user_answer": u_ans, "is_correct": is_corr}
            )

        total = len(active["questions"])
        incorrect_count = total - correct_count
        accuracy = round((correct_count / total) * 100.0, 1) if total else 0.0
        score = float(correct_count)

        with get_db_session() as db:
            repo.save_quiz_attempt(
                db=db,
                user_id=user_id,
                quiz_id=active["quiz_id"],
                subject=active["subject"],
                topic=active["topic"],
                difficulty=active["difficulty"],
                total_questions=total,
                correct_answers=correct_count,
                incorrect_answers=incorrect_count,
                score=score,
                accuracy=accuracy,
                time_taken_seconds=time_taken,
                responses_data=responses_data,
            )
            repo.log_study_session(
                db, user_id, "quiz", subject=active["subject"], topic=active["topic"], duration_minutes=max(1, time_taken // 60)
            )

        active["submitted"] = True
        active["results"] = {
            "correct": correct_count,
            "total": total,
            "accuracy": accuracy,
            "time_taken": time_taken,
            "user_answers": user_answers,
        }
        st.rerun()

    if active["submitted"] and active["results"]:
        res = active["results"]
        st.success(
            f"Quiz Submitted! Score: **{res['correct']}/{res['total']}** "
            f"({res['accuracy']}%) | Time: {res['time_taken']}s"
        )
        for idx, q in enumerate(active["questions"], start=1):
            u_ans = str(res["user_answers"].get(q["id"], "")).strip()
            c_ans = str(q["correct_answer"]).strip()
            if u_ans.lower() == c_ans.lower():
                st.markdown(f"**Q{idx}:** ✅ Correct (`{u_ans}`)")
            else:
                st.markdown(f"**Q{idx}:** ❌ Incorrect (Your answer: `{u_ans}` | Correct: `{c_ans}`)")
                st.caption(f"Explanation: {q['explanation']}")
