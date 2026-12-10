"""
Performance Analyzer using Pandas, NumPy, and Scikit-learn LinearRegression for trend detection.
"""
from dataclasses import dataclass
from typing import Any
import numpy as np
from sklearn.linear_model import LinearRegression
from config.settings import settings


@dataclass
class TopicPerformance:
    topic: str
    subject: str
    attempts: int
    avg_accuracy: float
    trend: str  # "Improving", "Declining", "Stable", "Low Confidence"
    confidence: str  # "High", "Low"


def compute_trend(accuracies: list[float]) -> str:
    """Use Scikit-learn LinearRegression to detect improvement or decline over attempts."""
    if len(accuracies) < settings.MIN_ATTEMPTS_FOR_CONFIDENCE:
        return "Low Confidence"
    X = np.arange(len(accuracies)).reshape(-1, 1)
    y = np.array(accuracies, dtype=float)
    model = LinearRegression()
    model.fit(X, y)
    slope = float(model.coef_[0])
    if slope > 2.0:
        return "Improving"
    if slope < -2.0:
        return "Declining"
    return "Stable"


def analyze_topic_performance(quiz_attempts: list[Any]) -> list[TopicPerformance]:
    """Aggregate quiz attempts by topic and compute accuracy, confidence, and trend."""
    if not quiz_attempts:
        return []

    # Sort chronologically for trend analysis
    ordered = sorted(quiz_attempts, key=lambda a: a.attempted_at)
    grouped: dict[str, list[Any]] = {}
    for att in ordered:
        grouped.setdefault(att.topic, []).append(att)

    results: list[TopicPerformance] = []
    for topic, atts in grouped.items():
        accs = [float(a.accuracy) for a in atts]
        avg_acc = round(sum(accs) / len(accs), 1)
        count = len(atts)
        confidence = "High" if count >= settings.MIN_ATTEMPTS_FOR_CONFIDENCE else "Low"
        trend = compute_trend(accs)
        results.append(
            TopicPerformance(
                topic=topic,
                subject=atts[-1].subject,
                attempts=count,
                avg_accuracy=avg_acc,
                trend=trend,
                confidence=confidence,
            )
        )
    return sorted(results, key=lambda r: r.avg_accuracy)
