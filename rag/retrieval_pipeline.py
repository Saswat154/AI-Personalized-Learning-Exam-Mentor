"""
End-to-end RAG retrieval and grounded answer generation pipeline.
"""
from typing import Any
from config.settings import settings
from ai_engine.gemini_client import GeminiClient, get_gemini_client
from ai_engine.prompts import RAG_SYSTEM_PROMPT
from rag.pdf_processor import extract_pdf_pages
from rag.text_chunker import chunk_pages
from rag.embedding_manager import EmbeddingManager
from rag.vector_store import VectorStore


class RetrievalPipeline:
    """Orchestrates PDF indexing and grounded RAG Q&A."""

    def __init__(
        self,
        embedding_manager: EmbeddingManager | None = None,
        vector_store: VectorStore | None = None,
        gemini_client: GeminiClient | None = None,
    ):
        self.embeddings = embedding_manager or EmbeddingManager()
        self.vector_store = vector_store or VectorStore()
        self.gemini = gemini_client or get_gemini_client()

    def index_pdf(
        self, file_path: str, document_id: int, user_id: int, filename: str
    ) -> tuple[int, int]:
        """Extract, chunk, embed, and store a PDF. Returns (page_count, chunk_count)."""
        pages = extract_pdf_pages(file_path)
        chunks = chunk_pages(
            pages=pages,
            document_id=document_id,
            user_id=user_id,
            filename=filename,
        )
        if not chunks:
            return len(pages), 0
        vectors = self.embeddings.embed_texts([c.text for c in chunks])
        self.vector_store.add_chunks(chunks, vectors)
        return len(pages), len(chunks)

    def retrieve_context(
        self,
        question: str,
        user_id: int,
        document_id: int | None = None,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve top-k relevant chunks owned by the user."""
        k = top_k or settings.TOP_K_RETRIEVAL
        q_vec = self.embeddings.embed_query(question)
        return self.vector_store.query(
            query_embedding=q_vec,
            user_id=user_id,
            top_k=k,
            document_id=document_id,
        )

    def answer_question(
        self,
        question: str,
        user_id: int,
        document_id: int | None = None,
    ) -> tuple[str, list[dict[str, Any]]]:
        """Retrieve relevant document chunks and generate a grounded Gemini answer."""
        hits = self.retrieve_context(question=question, user_id=user_id, document_id=document_id)
        if not hits:
            return (
                "I could not find any relevant content in your uploaded documents. "
                "Please upload and index a PDF document first.",
                [],
            )

        context_blocks = []
        for idx, hit in enumerate(hits, start=1):
            context_blocks.append(
                f"[Excerpt {idx} | File: {hit['filename']} | Page: {hit['page_number']}]\n{hit['text']}"
            )
        context_str = "\n\n---\n\n".join(context_blocks)

        prompt = (
            f"Use the following document excerpts to answer the student's question.\n\n"
            f"DOCUMENT EXCERPTS:\n{context_str}\n\n"
            f"STUDENT QUESTION:\n{question}\n\n"
            f"Provide a clear, accurate answer grounded in the excerpts above, and cite the filename and page number."
        )
        answer = self.gemini.generate_text(prompt=prompt, system_instruction=RAG_SYSTEM_PROMPT)
        return answer, hits
