"""
Tests for PDF text cleaning, chunking, and hash computation.
"""
from rag.pdf_processor import PageContent, clean_extracted_text, compute_file_hash
from rag.text_chunker import chunk_pages


def test_clean_extracted_text():
    raw = "Hello   world\x00\n\n\n\nNext paragraph"
    cleaned = clean_extracted_text(raw)
    assert "\x00" not in cleaned
    assert "   " not in cleaned
    assert cleaned == "Hello world\n\nNext paragraph"


def test_compute_file_hash():
    h1 = compute_file_hash(b"sample pdf bytes")
    h2 = compute_file_hash(b"sample pdf bytes")
    h3 = compute_file_hash(b"different bytes")
    assert h1 == h2
    assert h1 != h3


def test_chunk_pages_preserves_metadata():
    pages = [
        PageContent(page_number=1, text="A" * 500 + " " + "B" * 500),
        PageContent(page_number=2, text="Second page content here."),
    ]
    chunks = chunk_pages(pages, document_id=10, user_id=7, filename="notes.pdf", chunk_size=600, chunk_overlap=50)
    assert len(chunks) >= 2
    assert all(c.user_id == 7 and c.document_id == 10 and c.filename == "notes.pdf" for c in chunks)
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
