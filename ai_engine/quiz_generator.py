"""
AI Quiz Generator with strict JSON schema validation.
"""
from typing import Any
from ai_engine.gemini_client import GeminiClient, GeminiServiceError, get_gemini_client
from ai_engine.prompts import QUIZ_SYSTEM_PROMPT


class QuizValidationError(Exception):
    """Raised when generated quiz JSON fails schema validation."""


def validate_quiz_payload(data: Any, question_type: str, expected_count: int) -> list[dict[str, Any]]:
    """Validate quiz JSON returned by Gemini. Never invent missing answers."""
    if not isinstance(data, dict) or "questions" not in data:
        raise QuizValidationError("Quiz JSON must be an object with a 'questions' list.")

    questions = data["questions"]
    if not isinstance(questions, list) or len(questions) == 0:
        raise QuizValidationError("Quiz 'questions' list is empty.")

    validated: list[dict[str, Any]] = []
    for idx, q in enumerate(questions[:expected_count], start=1):
        if not isinstance(q, dict):
            raise QuizValidationError(f"Question {idx} is not a valid object.")
        q_text = str(q.get("question", "")).strip()
        correct = str(q.get("correct_answer", "")).strip()
        explanation = str(q.get("explanation", "")).strip()

        if not q_text or not correct:
            raise QuizValidationError(f"Question {idx} is missing 'question' or 'correct_answer'.")

        options = q.get("options", [])
        if "Multiple-Choice" in question_type:
            if not isinstance(options, list) or len(options) != 4:
                raise QuizValidationError(f"MCQ Question {idx} must have exactly 4 options.")
            options = [str(o).strip() for o in options]
        elif "True or False" in question_type:
            options = ["True", "False"]
        else:
            options = []

        validated.append(
            {
                "question": q_text,
                "options": options,
                "correct_answer": correct,
                "explanation": explanation or "No explanation provided.",
            }
        )
    return validated


class QuizGeneratorService:
    """Generates validated quizzes using Gemini structured JSON output."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini = gemini_client or get_gemini_client()

    def generate_quiz(
        self,
        subject: str,
        topic: str,
        num_questions: int,
        difficulty: str,
        question_type: str,
        document_excerpts: list[dict] | None = None,
    ) -> list[dict[str, Any]]:
        context_block = ""
        if document_excerpts:
            excerpts_text = "\n---\n".join(
                f"[{e['filename']} p.{e['page_number']}] {e['text']}" for e in document_excerpts
            )
            context_block = f"\nBASE QUESTIONS ON THESE DOCUMENT EXCERPTS:\n{excerpts_text}\n"

        prompt = (
            f"Generate exactly {num_questions} {difficulty} difficulty {question_type} "
            f"on Subject: '{subject}', Topic: '{topic}'.\n"
            f"{context_block}\n"
            f"Return JSON with this exact schema:\n"
            f'{{"questions": [{{"question": "...", "options": ["A", "B", "C", "D"], '
            f'"correct_answer": "...", "explanation": "..."}}]}}\n'
            f"For True or False, options must be ['True', 'False']. "
            f"For Short-Answer, options can be []."
        )
        raw_json = self.gemini.generate_json(prompt=prompt, system_instruction=QUIZ_SYSTEM_PROMPT)
        return validate_quiz_payload(raw_json, question_type, num_questions)
