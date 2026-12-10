"""
Text chunking with page number and document metadata preservation.
"""
from dataclasses import dataclass
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config.settings import settings
from rag.pdf_processor import PageContent


@dataclass
class TextChunk:
    chunk_id: str
    text: str
    document_id: int
    user_id: int
    filename: str
    page_number: int


def chunk_pages(
    pages: list[PageContent],
    document_id: int,
    user_id: int,
    filename: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[TextChunk]:
    """Split extracted PDF pages into overlapping chunks with metadata."""
    size = chunk_size or settings.CHUNK_SIZE
    overlap = chunk_overlap or settings.CHUNK_OVERLAP

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[TextChunk] = []
    counter = 0
    for page in pages:
        splits = splitter.split_text(page.text)
        for split_text in splits:
            cleaned = split_text.strip()
            if not cleaned:
                continue
            counter += 1
            chunks.append(
                TextChunk(
                    chunk_id=f"user_{user_id}_doc_{document_id}_p{page.page_number}_c{counter}",
                    text=cleaned,
                    document_id=document_id,
                    user_id=user_id,
                    filename=filename,
                    page_number=page.page_number,
                )
            )
    return chunks
