"""
Adaptive Quiz Difficulty Engine.
"""
from config.settings import settings


def recommend_difficulty(topic_accuracy: float | None, attempts: int = 0) -> tuple[str, str]:
    """
    Recommend quiz difficulty based on student's topic accuracy.
    - Below 40%: Easy (Beginner)
    - 40-70%: Medium
    - Above 70%: Hard
    """
    if topic_accuracy is None or attempts == 0:
        return "Medium", "No prior attempts on this topic—starting at Medium difficulty."

    if topic_accuracy < settings.WEAK_TOPIC_THRESHOLD:
        return "Easy", f"Accuracy is {topic_accuracy:.1f}% (<{settings.WEAK_TOPIC_THRESHOLD:.0f}%). Recommending Easy questions to build fundamentals."
    if topic_accuracy <= settings.MEDIUM_TOPIC_THRESHOLD:
        return "Medium", f"Accuracy is {topic_accuracy:.1f}% ({settings.WEAK_TOPIC_THRESHOLD:.0f}-{settings.MEDIUM_TOPIC_THRESHOLD:.0f}%). Recommending Medium questions."
    return "Hard", f"Accuracy is {topic_accuracy:.1f}% (>{settings.MEDIUM_TOPIC_THRESHOLD:.0f}%). Recommending Hard questions to challenge mastery."
