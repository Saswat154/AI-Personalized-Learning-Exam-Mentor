"""
Computes real student learning metrics from SQLite database records.
"""
from datetime import datetime, timedelta, timezone
from typing import Any
import pandas as pd
from database.db import get_db_session
from database import repository as repo


def calculate_learning_streak(activity_dates: list[datetime]) -> int:
    """Calculate consecutive days of learning activity ending today or yesterday."""
    if not activity_dates:
        return 0
    unique_days = sorted({d.date() for d in activity_dates}, reverse=True)
    today = datetime.now(timezone.utc).date()
    if unique_days[0] < today - timedelta(days=1):
        return 0
    streak = 1
    for i in range(len(unique_days) - 1):
        if unique_days[i] - unique_days[i + 1] == timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def get_student_dashboard_data(user_id: int, database_url: str | None = None) -> dict[str, Any]:
    """Fetch and aggregate all dashboard & analytics data for a student."""
    with get_db_session(database_url) as db:
        user = repo.get_user_by_id(db, user_id)
        documents = repo.list_user_documents(db, user_id)
        attempts = repo.list_user_quiz_attempts(db, user_id)
        evaluations = repo.list_user_evaluations(db, user_id)
        sessions = repo.list_user_study_sessions(db, user_id)
        plans = repo.list_user_study_plans(db, user_id)

        total_quizzes = len(attempts)
        avg_score = round(sum(a.score for a in attempts) / total_quizzes, 1) if total_quizzes else 0.0
        overall_accuracy = round(sum(a.accuracy for a in attempts) / total_quizzes, 1) if total_quizzes else 0.0
        total_questions = sum(a.total_questions for a in attempts)
        total_correct = sum(a.correct_answers for a in attempts)
        total_incorrect = sum(a.incorrect_answers for a in attempts)

        activity_dates = [s.created_at for s in sessions] + [a.attempted_at for a in attempts]
        streak = calculate_learning_streak(activity_dates)

        # Weekly study activity DataFrame
        sessions_df = pd.DataFrame(
            [
                {
                    "date": s.created_at.date(),
                    "activity": s.activity_type,
                    "duration_minutes": s.duration_minutes,
                }
                for s in sessions
            ]
        )

        # Quiz attempts DataFrame
        attempts_df = pd.DataFrame(
            [
                {
                    "date": a.attempted_at,
                    "subject": a.subject,
                    "topic": a.topic,
                    "score": a.score,
                    "accuracy": a.accuracy,
                    "difficulty": a.difficulty,
                }
                for a in attempts
            ]
        )

        # Upcoming tasks from latest plan
        upcoming_tasks = []
        if plans:
            latest_plan = plans[0]
            upcoming_tasks = [
                {
                    "id": t.id,
                    "day": t.day_label,
                    "topic": t.topic,
                    "task": t.task_description,
                    "duration": t.duration_minutes,
                    "completed": t.is_completed,
                }
                for t in latest_plan.tasks
                if not t.is_completed
            ][:5]

        return {
            "full_name": user.full_name if user else "Student",
            "student_uid": user.student_uid if user else "",
            "education_level": user.profile.education_level if user and user.profile else "",
            "learning_interests": user.profile.learning_interests if user and user.profile else "",
            "total_sessions": len(sessions),
            "total_documents": len(documents),
            "total_quizzes": total_quizzes,
            "total_questions": total_questions,
            "total_correct": total_correct,
            "total_incorrect": total_incorrect,
            "avg_score": avg_score,
            "overall_accuracy": overall_accuracy,
            "streak": streak,
            "total_evaluations": len(evaluations),
            "sessions_df": sessions_df,
            "attempts_df": attempts_df,
            "attempts_raw": attempts,
            "upcoming_tasks": upcoming_tasks,
            "recent_sessions": [
                {
                    "type": s.activity_type,
                    "subject": s.subject or "General",
                    "topic": s.topic or "",
                    "time": s.created_at.strftime("%Y-%m-%d %H:%M"),
                }
                for s in sessions[:6]
            ],
        }
