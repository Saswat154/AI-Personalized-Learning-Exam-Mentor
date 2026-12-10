"""
PDF text extraction using pypdf with page-level tracking and hashing.
"""
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader


class PDFProcessingError(Exception):
    """Raised when a PDF cannot be read or contains no extractable text."""


@dataclass
class PageContent:
    page_number: int
    text: str


def compute_file_hash(file_bytes: bytes) -> str:
    """Compute SHA-256 hash of file bytes to prevent duplicate indexing."""
    return hashlib.sha256(file_bytes).hexdigest()


def clean_extracted_text(text: str) -> str:
    """Clean control characters and excessive whitespace from extracted PDF text."""
    if not text:
        return ""
    text = re.sub(r"\x00", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf_pages(file_path: str | Path) -> list[PageContent]:
    """Extract cleaned text page by page from a PDF file."""
    path = Path(file_path)
    if not path.exists():
        raise PDFProcessingError("PDF file not found.")

    try:
        reader = PdfReader(str(path))
    except Exception as exc:
        raise PDFProcessingError(f"Invalid or corrupted PDF file: {exc}") from exc

    if len(reader.pages) == 0:
        raise PDFProcessingError("The uploaded PDF has 0 pages.")

    pages: list[PageContent] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            raw_text = page.extract_text() or ""
        except Exception:
            raw_text = ""
        cleaned = clean_extracted_text(raw_text)
        if cleaned:
            pages.append(PageContent(page_number=idx, text=cleaned))

    if not pages:
        raise PDFProcessingError(
            "No extractable text found in this PDF. It may be a scanned image-only PDF."
        )
    return pages
