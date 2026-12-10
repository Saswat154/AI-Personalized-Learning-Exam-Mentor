"""
Weak Topic Detection & Personalized Study Planner UI.
"""
import streamlit as st
from database.db import get_db_session
from database import repository as repo
from learning.performance_analyzer import analyze_topic_performance
from learning.weak_topic_detector import detect_weak_topics
from learning.study_planner import StudyPlannerService
from ai_engine.gemini_client import GeminiServiceError


def render_study_plan(user_id: int) -> None:
    st.markdown("## Weak Topics & Personalized Study Planner")

    with get_db_session() as db:
        attempts = repo.list_user_quiz_attempts(db, user_id)
        plans = repo.list_user_study_plans(db, user_id)
        latest_plan = plans[0] if plans else None
        tasks_snapshot = (
            [
                {
                    "id": t.id,
                    "day": t.day_label,
                    "topic": t.topic,
                    "task": t.task_description,
                    "duration": t.duration_minutes,
                    "completed": t.is_completed,
                }
                for t in latest_plan.tasks
            ]
            if latest_plan
            else []
        )
        plan_id = latest_plan.id if latest_plan else None
        plan_title = latest_plan.title if latest_plan else None

    # Weak Topic Detection Section
    st.markdown("### Weak Topic Analysis")
    perfs = analyze_topic_performance(attempts)
    reports = detect_weak_topics(perfs)
    weak_topic_names = [r.topic for r in reports if r.status == "Needs Improvement"]

    if not reports:
        st.info("Complete quizzes to see your topic-wise strengths and weaknesses.")
    else:
        for r in reports:
            badge = "🔴" if r.status == "Needs Improvement" else ("🟡" if r.status == "Average" else "🟢")
            with st.expander(f"{badge} {r.topic} ({r.subject}) — {r.avg_accuracy}% | {r.status}"):
                st.markdown(f"- **Attempts:** {r.attempts} (Confidence: {r.confidence})")
                st.markdown(f"- **Trend:** {r.trend}")
                st.markdown(f"- **Recommended Action:** {r.recommended_action}")

    st.markdown("---")
    st.markdown("### Generate Personalized Study Plan")
    with st.form("study_plan_form"):
        c1, c2 = st.columns(2)
        with c1:
            subjects = st.text_input("Subjects", value="Python, Machine Learning, Statistics")
            daily_hours = st.number_input("Available Daily Study Hours", min_value=0.5, max_value=12.0, value=2.0, step=0.5)
        with c2:
            pref_duration = st.selectbox("Preferred Session Duration (mins)", [20, 30, 45, 60], index=1)
            exam_date = st.text_input("Target Exam Date (Optional)", placeholder="e.g., 2026-05-15")
        goals = st.text_area("Learning Goals", value="Strengthen weak topics and complete daily practice quizzes.")
        gen_btn = st.form_submit_button("Generate / Regenerate Study Plan")

    if gen_btn:
        with st.spinner("Creating your personalized 7-day study plan..."):
            try:
                tasks_data = StudyPlannerService().generate_plan(
                    subjects=subjects,
                    daily_hours=daily_hours,
                    preferred_duration_mins=pref_duration,
                    weak_topics=weak_topic_names,
                    goals=goals,
                    exam_date=exam_date.strip() or None,
                )
                with get_db_session() as db:
                    repo.create_study_plan_with_tasks(
                        db=db,
                        user_id=user_id,
                        title=f"Study Plan ({subjects[:40]})",
                        subjects=subjects,
                        daily_hours=daily_hours,
                        exam_date=exam_date.strip() or None,
                        goals=goals,
                        tasks_data=tasks_data,
                    )
                    repo.log_study_session(db, user_id, "study_plan", subject=subjects[:40], duration_minutes=5)
                st.success("Study plan generated and saved!")
                st.rerun()
            except (ValueError, GeminiServiceError) as exc:
                st.error(str(exc))

    if plan_id and tasks_snapshot:
        st.markdown("---")
        completed_count = sum(1 for t in tasks_snapshot if t["completed"])
        pct = round((completed_count / len(tasks_snapshot)) * 100, 1)
        st.markdown(f"### Active Plan: {plan_title} ({completed_count}/{len(tasks_snapshot)} tasks — {pct}%)")
        st.progress(pct / 100.0)

        for t in tasks_snapshot:
            c1, c2, c3 = st.columns([1, 6, 1])
            with c1:
                checked = st.checkbox("Done", value=t["completed"], key=f"task_chk_{t['id']}", label_visibility="collapsed")
                if checked != t["completed"]:
                    with get_db_session() as db:
                        repo.toggle_study_task(db, user_id, t["id"], checked)
                    st.rerun()
            with c2:
                text = f"**{t['day']}** | {t['topic']}: {t['task']} ({t['duration']} min)"
                st.markdown(f"~~{text}~~" if t["completed"] else text)
            with c3:
                if st.button("Del", key=f"del_task_{t['id']}"):
                    with get_db_session() as db:
                        repo.delete_study_task(db, user_id, t["id"])
                    st.rerun()
