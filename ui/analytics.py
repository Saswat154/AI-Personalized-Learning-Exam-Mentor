"""
Learning Analytics & History UI with 5 Plotly charts and searchable history.
"""
import plotly.express as px
import streamlit as st
from analytics.dashboard_metrics import get_student_dashboard_data
from database.db import get_db_session
from database import repository as repo


def render_analytics(user_id: int) -> None:
    st.markdown("## Learning Analytics & History")
    data = get_student_dashboard_data(user_id)

    if data["total_quizzes"] == 0 and data["total_sessions"] == 0:
        st.info("No learning data yet. Complete quizzes or study sessions to view your analytics.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Accuracy", f"{data['overall_accuracy']}%")
    c2.metric("Total Quizzes", data["total_quizzes"])
    c3.metric("Questions Attempted", data["total_questions"])
    c4.metric("Study Sessions", data["total_sessions"])

    attempts_df = data["attempts_df"]
    sessions_df = data["sessions_df"]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 1. Score Improvement Over Time")
        if not attempts_df.empty:
            fig = px.line(attempts_df.sort_values("date"), x="date", y="accuracy", markers=True, template="plotly_dark")
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No quiz attempts yet.")

    with col2:
        st.markdown("### 2. Topic-Wise Accuracy")
        if not attempts_df.empty:
            topic_df = attempts_df.groupby("topic", as_index=False)["accuracy"].mean()
            fig = px.bar(topic_df, x="topic", y="accuracy", template="plotly_dark", color_discrete_sequence=["#8B5CF6"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No topic data yet.")

    col3, col4 = st.columns(2)
    with col3:
        st.markdown("### 3. Correct vs Incorrect Answers")
        if data["total_questions"] > 0:
            fig = px.pie(
                names=["Correct", "Incorrect"],
                values=[data["total_correct"], data["total_incorrect"]],
                template="plotly_dark",
                color_discrete_sequence=["#10B981", "#EF4444"],
            )
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No questions attempted yet.")

    with col4:
        st.markdown("### 4. Weekly Study Activity")
        if not sessions_df.empty:
            daily = sessions_df.groupby("date", as_index=False)["duration_minutes"].sum()
            fig = px.bar(daily, x="date", y="duration_minutes", template="plotly_dark", color_discrete_sequence=["#3B82F6"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No study sessions yet.")

    st.markdown("### 5. Subject Performance Comparison")
    if not attempts_df.empty:
        subj_df = attempts_df.groupby("subject", as_index=False)["accuracy"].mean()
        fig = px.bar(subj_df, x="subject", y="accuracy", template="plotly_dark", color_discrete_sequence=["#06B6D4"])
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("### Learning History")
    search_q = st.text_input("Filter history by topic or subject", placeholder="Type to filter...")
    with get_db_session() as db:
        q_attempts = repo.list_user_quiz_attempts(db, user_id)
        evals = repo.list_user_evaluations(db, user_id)

        if q_attempts:
            st.markdown("#### Quiz Attempts")
            for a in q_attempts:
                if search_q and search_q.lower() not in f"{a.subject} {a.topic}".lower():
                    continue
                st.markdown(
                    f"- **{a.subject} — {a.topic}** ({a.difficulty}) | "
                    f"Score: {a.correct_answers}/{a.total_questions} ({a.accuracy}%) | "
                    f"`{a.attempted_at.strftime('%Y-%m-%d %H:%M')}`"
                )

        if evals:
            st.markdown("#### Descriptive Answer Evaluations")
            for e in evals:
                if search_q and search_q.lower() not in f"{e.subject} {e.topic}".lower():
                    continue
                st.markdown(
                    f"- **{e.subject} — {e.topic}** | Score: {e.score_out_of_10}/10 | "
                    f"`{e.evaluated_at.strftime('%Y-%m-%d %H:%M')}`"
                )
