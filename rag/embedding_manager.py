"""
Hugging Face Sentence Transformers embedding manager.
"""
from functools import lru_cache
from sentence_transformers import SentenceTransformer
from config.settings import settings


@lru_cache(maxsize=1)
def _load_embedding_model(model_name: str) -> SentenceTransformer:
    return SentenceTransformer(model_name)


class EmbeddingManager:
    """Generates dense vector embeddings using Sentence Transformers."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = _load_embedding_model(self.model_name)
        embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        model = _load_embedding_model(self.model_name)
        embedding = model.encode([query], show_progress_bar=False, normalize_embeddings=True)
        return embedding[0].tolist()
