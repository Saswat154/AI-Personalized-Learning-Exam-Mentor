"""
Personalized Study Planner using Gemini and structured validation.
"""
from typing import Any
from ai_engine.gemini_client import GeminiClient, get_gemini_client
from ai_engine.prompts import STUDY_PLANNER_SYSTEM_PROMPT


class StudyPlannerService:
    """Generates personalized study schedules using Gemini."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini = gemini_client or get_gemini_client()

    def generate_plan(
        self,
        subjects: str,
        daily_hours: float,
        preferred_duration_mins: int,
        weak_topics: list[str],
        goals: str,
        exam_date: str | None = None,
    ) -> list[dict[str, Any]]:
        weak_str = ", ".join(weak_topics) if weak_topics else "None identified yet"
        exam_str = exam_date if exam_date else "No specific exam date"

        prompt = (
            f"Create a 7-day personalized study plan.\n"
            f"SUBJECTS: {subjects}\n"
            f"AVAILABLE DAILY HOURS: {daily_hours}\n"
            f"PREFERRED SESSION DURATION: {preferred_duration_mins} minutes\n"
            f"WEAK TOPICS TO PRIORITIZE: {weak_str}\n"
            f"EXAM DATE: {exam_str}\n"
            f"LEARNING GOALS: {goals}\n\n"
            f"Return JSON with this exact schema:\n"
            f'{{"tasks": [{{"day": "Monday", "topic": "...", "task": "...", "duration_minutes": 30}}]}}'
        )
        data = self.gemini.generate_json(prompt=prompt, system_instruction=STUDY_PLANNER_SYSTEM_PROMPT)
        tasks = data.get("tasks", [])
        if not isinstance(tasks, list) or not tasks:
            raise ValueError("Study plan response did not contain a valid 'tasks' list.")

        validated: list[dict[str, Any]] = []
        for t in tasks:
            if not isinstance(t, dict):
                continue
            validated.append(
                {
                    "day": str(t.get("day", "Day 1")),
                    "topic": str(t.get("topic", "General")),
                    "task": str(t.get("task", "Study session")),
                    "duration_minutes": max(10, min(240, int(t.get("duration_minutes", preferred_duration_mins)))),
                }
            )
        return validated
