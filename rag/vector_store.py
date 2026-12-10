"""
Persistent ChromaDB vector store with strict user-level isolation.
"""
from typing import Any
import chromadb
from config.settings import settings
from rag.text_chunker import TextChunk


class VectorStore:
    """Manages persistent ChromaDB collections with user ownership filtering."""

    COLLECTION_NAME = "student_documents"

    def __init__(self, persist_directory: str | None = None):
        self.persist_directory = persist_directory or settings.CHROMA_PERSIST_DIRECTORY
        self._client = chromadb.PersistentClient(path=self.persist_directory)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: list[TextChunk], embeddings: list[list[float]]) -> int:
        if not chunks:
            return 0
        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {
                "user_id": int(c.user_id),
                "document_id": int(c.document_id),
                "filename": str(c.filename),
                "page_number": int(c.page_number),
            }
            for c in chunks
        ]
        self._collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def query(
        self,
        query_embedding: list[float],
        user_id: int,
        top_k: int = 5,
        document_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query chunks strictly owned by user_id (and optionally filtered by document_id)."""
        if document_id is not None:
            where_filter: dict[str, Any] = {
                "$and": [
                    {"user_id": {"$eq": int(user_id)}},
                    {"document_id": {"$eq": int(document_id)}},
                ]
            }
        else:
            where_filter = {"user_id": {"$eq": int(user_id)}}

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        hits: list[dict[str, Any]] = []
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        for doc, meta, dist in zip(docs, metas, dists):
            hits.append(
                {
                    "text": doc,
                    "filename": meta.get("filename", "Unknown"),
                    "page_number": meta.get("page_number", 0),
                    "document_id": meta.get("document_id", 0),
                    "score": round(1.0 - float(dist), 4),
                }
            )
        return hits

    def delete_document_chunks(self, user_id: int, document_id: int) -> None:
        """Delete all chunks belonging to a specific user's document."""
        self._collection.delete(
            where={
                "$and": [
                    {"user_id": {"$eq": int(user_id)}},
                    {"document_id": {"$eq": int(document_id)}},
                ]
            }
        )
