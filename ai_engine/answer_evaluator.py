"""
AI Descriptive Answer Evaluator service.
"""
from typing import Any
from ai_engine.gemini_client import GeminiClient, get_gemini_client
from ai_engine.prompts import EVALUATOR_SYSTEM_PROMPT


class AnswerEvaluatorService:
    """Evaluates descriptive student answers using Gemini."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini = gemini_client or get_gemini_client()

    def evaluate(
        self,
        subject: str,
        topic: str,
        question: str,
        student_answer: str,
        reference_excerpts: list[dict] | None = None,
    ) -> dict[str, Any]:
        ref_block = ""
        if reference_excerpts:
            refs = "\n---\n".join(
                f"[{r['filename']} p.{r['page_number']}] {r['text']}" for r in reference_excerpts
            )
            ref_block = f"\nREFERENCE MATERIAL FROM STUDENT DOCUMENTS:\n{refs}\n"

        prompt = (
            f"SUBJECT: {subject}\n"
            f"TOPIC: {topic}\n"
            f"QUESTION: {question}\n"
            f"STUDENT ANSWER:\n{student_answer}\n"
            f"{ref_block}\n"
            f"Evaluate the answer and return JSON with this exact schema:\n"
            f'{{"score_out_of_10": 0.0, "correct_points": ["..."], "missing_points": ["..."], '
            f'"incorrect_concepts": ["..."], "suggested_improvements": ["..."], '
            f'"model_answer": "...", "reasoning": "..."}}'
        )
        result = self.gemini.generate_json(prompt=prompt, system_instruction=EVALUATOR_SYSTEM_PROMPT)
        score = float(result.get("score_out_of_10", 0.0))
        result["score_out_of_10"] = max(0.0, min(10.0, round(score, 1)))
        return result
