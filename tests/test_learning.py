"""
Tests for adaptive difficulty, weak topic detection, and mocked study plan generation.
"""
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from learning.adaptive_quiz import recommend_difficulty
from learning.performance_analyzer import analyze_topic_performance
from learning.weak_topic_detector import detect_weak_topics
from learning.study_planner import StudyPlannerService


def test_adaptive_difficulty_thresholds():
    diff_low, _ = recommend_difficulty(30.0, attempts=3)
    diff_mid, _ = recommend_difficulty(55.0, attempts=3)
    diff_high, _ = recommend_difficulty(85.0, attempts=3)
    assert diff_low == "Easy"
    assert diff_mid == "Medium"
    assert diff_high == "Hard"


def test_weak_topic_detection():
    attempts = [
        SimpleNamespace(topic="Statistics", subject="Math", accuracy=30.0, attempted_at=datetime(2026, 1, 1, tzinfo=timezone.utc)),
        SimpleNamespace(topic="Statistics", subject="Math", accuracy=35.0, attempted_at=datetime(2026, 1, 2, tzinfo=timezone.utc)),
        SimpleNamespace(topic="Statistics", subject="Math", accuracy=38.0, attempted_at=datetime(2026, 1, 3, tzinfo=timezone.utc)),
        SimpleNamespace(topic="Python", subject="CS", accuracy=90.0, attempted_at=datetime(2026, 1, 1, tzinfo=timezone.utc)),
    ]
    perfs = analyze_topic_performance(attempts)
    reports = detect_weak_topics(perfs)
    stats_report = next(r for r in reports if r.topic == "Statistics")
    py_report = next(r for r in reports if r.topic == "Python")
    assert stats_report.status == "Needs Improvement"
    assert stats_report.confidence == "High"
    assert py_report.status == "Strong"
    assert py_report.confidence == "Low"


def test_study_planner_with_mock_gemini():
    mock_client = MagicMock()
    mock_client.generate_json.return_value = {
        "tasks": [
            {"day": "Monday", "topic": "Statistics", "task": "Review probability basics", "duration_minutes": 30}
        ]
    }
    service = StudyPlannerService(gemini_client=mock_client)
    tasks = service.generate_plan("Math", 2.0, 30, ["Statistics"], "Pass exam")
    assert len(tasks) == 1
    assert tasks[0]["topic"] == "Statistics"
