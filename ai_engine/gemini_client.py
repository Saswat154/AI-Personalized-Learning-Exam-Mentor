"""
Google Gemini API client using the official google-genai SDK.
Includes timeout handling, rate-limit error handling, and JSON generation.
"""
import json
import logging
import re
from typing import Any
from google import genai
from google.genai import types
from config.settings import settings

logger = logging.getLogger(__name__)


class GeminiServiceError(Exception):
    """Raised when the Gemini API is unavailable, misconfigured, or returns an error."""


class GeminiClient:
    """Wrapper around the official google-genai SDK."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = (api_key or settings.GEMINI_API_KEY).strip()
        self.model = (model or settings.GEMINI_MODEL).strip()
        self._client = None

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key != "your_gemini_api_key")

    def _get_client(self) -> genai.Client:
        if not self.is_configured():
            raise GeminiServiceError(
                "Gemini API key is not configured. Please set GEMINI_API_KEY in your .env file or Streamlit secrets."
            )
        if self._client is None:
            self._client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000),
            )
        return self._client

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.4,
    ) -> str:
        """Generate a text response from Gemini."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
        )
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            if not response or not response.text:
                raise GeminiServiceError("Gemini returned an empty response.")
            return response.text.strip()
        except GeminiServiceError:
            raise
        except Exception as exc:
            msg = str(exc).lower()
            if "429" in msg or "quota" in msg or "rate" in msg:
                raise GeminiServiceError(
                    "Gemini API rate limit or quota exceeded. Please wait a moment and try again."
                ) from exc
            if "timeout" in msg or "deadline" in msg:
                raise GeminiServiceError(
                    "Gemini API request timed out. Please try again."
                ) from exc
            if "api_key" in msg or "401" in msg or "403" in msg:
                raise GeminiServiceError(
                    "Gemini API authentication failed. Please check your GEMINI_API_KEY."
                ) from exc
            logger.exception("Gemini API error")
            raise GeminiServiceError(f"Gemini API error: {exc}") from exc

    def generate_json(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.2,
    ) -> Any:
        """Generate structured JSON from Gemini and parse it safely."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
            response_mime_type="application/json",
        )
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            raw = (response.text or "").strip()
            if not raw:
                raise GeminiServiceError("Gemini returned an empty JSON response.")
            # Strip markdown code fences if present
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise GeminiServiceError(f"Gemini returned invalid JSON: {exc}") from exc
        except GeminiServiceError:
            raise
        except Exception as exc:
            logger.exception("Gemini JSON generation error")
            raise GeminiServiceError(f"Gemini API error: {exc}") from exc


def get_gemini_client() -> GeminiClient:
    """Factory function for GeminiClient."""
    return GeminiClient()
