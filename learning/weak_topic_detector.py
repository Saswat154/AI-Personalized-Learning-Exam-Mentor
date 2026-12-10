"""
Weak Topic Detector classifying topics into Strong, Average, and Needs Improvement.
"""
from dataclasses import dataclass
from config.constants import (
    TOPIC_STATUS_AVERAGE,
    TOPIC_STATUS_NEEDS_IMPROVEMENT,
    TOPIC_STATUS_STRONG,
)
from config.settings import settings
from learning.performance_analyzer import TopicPerformance


@dataclass
class WeakTopicReport:
    topic: str
    subject: str
    attempts: int
    avg_accuracy: float
    trend: str
    confidence: str
    status: str
    recommended_action: str


def classify_topic_status(avg_accuracy: float) -> str:
    if avg_accuracy < settings.WEAK_TOPIC_THRESHOLD:
        return TOPIC_STATUS_NEEDS_IMPROVEMENT
    if avg_accuracy <= settings.MEDIUM_TOPIC_THRESHOLD:
        return TOPIC_STATUS_AVERAGE
    return TOPIC_STATUS_STRONG


def recommend_action(status: str, trend: str, confidence: str) -> str:
    if confidence == "Low":
        return f"Take at least {settings.MIN_ATTEMPTS_FOR_CONFIDENCE} quizzes to build reliable data."
    if status == TOPIC_STATUS_NEEDS_IMPROVEMENT:
        return "Review core concepts with AI Study Assistant, generate revision notes, and practice Easy quizzes."
    if status == TOPIC_STATUS_AVERAGE:
        if trend == "Declining":
            return "Performance is declining—schedule a revision session and practice Medium quizzes."
        return "Practice Medium-to-Hard questions to push accuracy above 70%."
    return "Strong mastery! Maintain with periodic revision and Hard practice."


def detect_weak_topics(performances: list[TopicPerformance]) -> list[WeakTopicReport]:
    """Generate weak topic reports from analyzed topic performances."""
    reports: list[WeakTopicReport] = []
    for p in performances:
        status = classify_topic_status(p.avg_accuracy)
        action = recommend_action(status, p.trend, p.confidence)
        reports.append(
            WeakTopicReport(
                topic=p.topic,
                subject=p.subject,
                attempts=p.attempts,
                avg_accuracy=p.avg_accuracy,
                trend=p.trend,
                confidence=p.confidence,
                status=status,
                recommended_action=action,
            )
        )
    return reports
