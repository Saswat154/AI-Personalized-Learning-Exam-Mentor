"""
AI Study Assistant service supporting 5 explanation modes and conversation history.
"""
from config.constants import EXPLANATION_MODES
from ai_engine.gemini_client import GeminiClient, get_gemini_client
from ai_engine.prompts import STUDY_ASSISTANT_SYSTEM


class StudyAssistantService:
    """Handles conversational educational Q&A with Gemini."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini = gemini_client or get_gemini_client()

    def ask(
        self,
        question: str,
        mode: str = "Beginner Mode",
        history: list[dict[str, str]] | None = None,
    ) -> str:
        mode_instruction = EXPLANATION_MODES.get(mode, EXPLANATION_MODES["Beginner Mode"])
        history_block = ""
        if history:
            recent = history[-6:]  # Keep last 6 turns for context
            formatted = [f"{m['role'].upper()}: {m['content']}" for m in recent]
            history_block = "RECENT CONVERSATION:\n" + "\n".join(formatted) + "\n\n"

        prompt = (
            f"EXPLANATION MODE: {mode}\n"
            f"MODE GUIDELINES: {mode_instruction}\n\n"
            f"{history_block}"
            f"STUDENT QUESTION:\n{question}"
        )
        return self.gemini.generate_text(prompt=prompt, system_instruction=STUDY_ASSISTANT_SYSTEM)
