"""
Application settings loaded from environment variables and Streamlit secrets.
"""
import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file if present
load_dotenv(BASE_DIR / ".env")


def _is_writable_dir(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        test_file = path / ".write_test"
        test_file.touch()
        test_file.unlink()
        return True
    except Exception:
        return False


_WRITABLE_BASE = BASE_DIR if _is_writable_dir(BASE_DIR) else Path(tempfile.gettempdir()) / "ai_learning_mentor"
_WRITABLE_BASE.mkdir(parents=True, exist_ok=True)


def _get_secret(key: str, default: str = "") -> str:
    """Retrieve a configuration value from environment or Streamlit secrets."""
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


class Settings:
    """Centralized application configuration."""

    APP_NAME: str = "AI Learning Mentor"
    APP_SUBTITLE: str = "AI Personalized Learning & Exam Mentor"

    # Gemini API
    GEMINI_API_KEY: str = _get_secret("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = _get_secret("GEMINI_MODEL", "gemini-3.5-flash-lite")
    GEMINI_TIMEOUT_SECONDS: int = int(_get_secret("GEMINI_TIMEOUT_SECONDS", "60"))

    # Database
    DATABASE_URL: str = _get_secret(
        "DATABASE_URL", f"sqlite:///{(_WRITABLE_BASE / 'learning_mentor.db').as_posix()}"
    )

    # Storage
    UPLOAD_DIR: Path = _WRITABLE_BASE / "storage" / "uploads"
    CHROMA_PERSIST_DIRECTORY: str = _get_secret(
        "CHROMA_PERSIST_DIRECTORY", str(_WRITABLE_BASE / "storage" / "chroma_db")
    )

    # Embeddings & RAG
    EMBEDDING_MODEL: str = _get_secret(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    CHUNK_SIZE: int = int(_get_secret("CHUNK_SIZE", "800"))
    CHUNK_OVERLAP: int = int(_get_secret("CHUNK_OVERLAP", "150"))
    TOP_K_RETRIEVAL: int = int(_get_secret("TOP_K_RETRIEVAL", "5"))

    # File upload limits
    MAX_UPLOAD_SIZE_MB: int = int(_get_secret("MAX_UPLOAD_SIZE_MB", "25"))
    MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    # Adaptive Learning Thresholds
    WEAK_TOPIC_THRESHOLD: float = 40.0
    MEDIUM_TOPIC_THRESHOLD: float = 70.0
    MIN_ATTEMPTS_FOR_CONFIDENCE: int = 3

    @classmethod
    def ensure_directories(cls) -> None:
        """Ensure required storage directories exist."""
        cls.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        Path(cls.CHROMA_PERSIST_DIRECTORY).mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
