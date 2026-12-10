"""
Student Dashboard page with real database metrics and Plotly visualizations.
"""
import plotly.express as px
import streamlit as st
from analytics.dashboard_metrics import get_student_dashboard_data
from learning.performance_analyzer import analyze_topic_performance
from learning.weak_topic_detector import detect_weak_topics
from ui.styles import render_metric_card


def render_dashboard(user_id: int) -> None:
    data = get_student_dashboard_data(user_id)

    st.markdown(f"## Welcome back, {data['full_name']}")
    st.caption(
        f"Student ID: `{data['student_uid']}` | Level: {data['education_level']} | "
        f"Interests: {data['learning_interests'] or 'Not specified'}"
    )

    # Top KPI row
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_metric_card("Study Sessions", str(data["total_sessions"]))
    with c2:
        render_metric_card("Documents", str(data["total_documents"]))
    with c3:
        render_metric_card("Quizzes Done", str(data["total_quizzes"]))
    with c4:
        render_metric_card("Avg Accuracy", f"{data['overall_accuracy']}%")
    with c5:
        render_metric_card("Learning Streak", f"{data['streak']}d")

    # Empty state for brand-new students
    if data["total_sessions"] == 0 and data["total_quizzes"] == 0 and data["total_documents"] == 0:
        st.info(
            "You're all set! Start by asking a question in **AI Study Assistant**, "
            "uploading a PDF in **PDF Documents**, or taking a quiz in **AI Quiz Generator** "
            "to see your personalized analytics here."
        )
        return

    # Charts Row 1
    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("### Weekly Study Activity")
        sessions_df = data["sessions_df"]
        if not sessions_df.empty:
            daily = sessions_df.groupby("date", as_index=False)["duration_minutes"].sum()
            fig = px.bar(
                daily,
                x="date",
                y="duration_minutes",
                labels={"date": "Date", "duration_minutes": "Minutes"},
                template="plotly_dark",
                color_discrete_sequence=["#7C3AED"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No study sessions recorded yet.")

    with col_right:
        st.markdown("### Quiz Performance Over Time")
        attempts_df = data["attempts_df"]
        if not attempts_df.empty:
            fig = px.line(
                attempts_df.sort_values("date"),
                x="date",
                y="accuracy",
                markers=True,
                labels={"date": "Attempt Date", "accuracy": "Accuracy (%)"},
                template="plotly_dark",
                color_discrete_sequence=["#3B82F6"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("Complete a quiz to track your score progression.")

    # Charts Row 2: Subject-wise accuracy & Weak Topics
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("### Subject-Wise Accuracy")
        attempts_df = data["attempts_df"]
        if not attempts_df.empty:
            subj = attempts_df.groupby("subject", as_index=False)["accuracy"].mean()
            fig = px.bar(
                subj,
                x="subject",
                y="accuracy",
                labels={"subject": "Subject", "accuracy": "Avg Accuracy (%)"},
                template="plotly_dark",
                color_discrete_sequence=["#10B981"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No subject quiz data yet.")

    with col_b:
        st.markdown("### Weak & Recommended Topics")
        perfs = analyze_topic_performance(data["attempts_raw"])
        reports = detect_weak_topics(perfs)
        if reports:
            for r in reports[:5]:
                badge = "🔴" if r.status == "Needs Improvement" else ("🟡" if r.status == "Average" else "🟢")
                st.markdown(f"{badge} **{r.topic}** ({r.avg_accuracy}% | {r.attempts} attempts) — _{r.status}_")
        else:
            st.caption("Take quizzes across topics to unlock weak-topic detection.")

    # Recent Activity & Upcoming Tasks
    c_rec, c_task = st.columns(2)
    with c_rec:
        st.markdown("### Recent Activity")
        if data["recent_sessions"]:
            for s in data["recent_sessions"]:
                st.markdown(f"- **{s['type'].title()}** | {s['subject']} {('— ' + s['topic']) if s['topic'] else ''} `{s['time']}`")
        else:
            st.caption("No recent activity.")

    with c_task:
        st.markdown("### Upcoming Study Tasks")
        if data["upcoming_tasks"]:
            for t in data["upcoming_tasks"]:
                st.markdown(f"- **{t['day']}**: {t['topic']} — {t['task']} ({t['duration']} min)")
        else:
            st.caption("No pending study tasks. Generate a plan in **Study Planner**!")
