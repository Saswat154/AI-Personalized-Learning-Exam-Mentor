"""
AI Notes Generator service with TXT and PDF export.
"""
from fpdf import FPDF
from ai_engine.gemini_client import GeminiClient, get_gemini_client
from ai_engine.prompts import NOTES_SYSTEM_PROMPT


class NotesGeneratorService:
    """Generates structured study notes from topics or uploaded documents."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini = gemini_client or get_gemini_client()

    def generate_notes(
        self,
        topic: str,
        note_type: str,
        style: str,
        document_excerpts: list[dict] | None = None,
    ) -> tuple[str, str]:
        """Generate notes and return (notes_markdown, sources_summary)."""
        sources_summary = ""
        context_block = ""
        if document_excerpts:
            lines = []
            refs = set()
            for ex in document_excerpts:
                lines.append(f"[File: {ex['filename']} | Page: {ex['page_number']}]\n{ex['text']}")
                refs.add(f"{ex['filename']} (Page {ex['page_number']})")
            context_block = "\n\nDOCUMENT EXCERPTS:\n" + "\n---\n".join(lines)
            sources_summary = ", ".join(sorted(refs))

        prompt = (
            f"TOPIC / SUBJECT: {topic}\n"
            f"NOTE TYPE: {note_type}\n"
            f"STYLE: {style}\n"
            f"{context_block}\n\n"
            f"Generate well-structured, comprehensive {note_type} in {style} format."
        )
        content = self.gemini.generate_text(prompt=prompt, system_instruction=NOTES_SYSTEM_PROMPT)
        return content, sources_summary


def export_notes_to_pdf_bytes(title: str, content: str) -> bytes:
    """Convert generated notes text into downloadable PDF bytes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    safe_title = title.encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 10, safe_title)
    pdf.ln(4)

    pdf.set_font("Helvetica", "", 11)
    safe_content = content.encode("latin-1", "replace").decode("latin-1")
    for line in safe_content.split("\n"):
        pdf.multi_cell(0, 6, line)
    return bytes(pdf.output())
