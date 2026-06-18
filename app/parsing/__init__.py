"""Document parsing: DOCX and plain text / Markdown into chapters and segments."""

from __future__ import annotations

from pathlib import Path

from app.models import Chapter
from app.parsing.docx_parser import parse_docx
from app.parsing.text_parser import parse_text

__all__ = ["parse_document", "parse_docx", "parse_text"]


def parse_document(path: str | Path) -> list[Chapter]:
    """Dispatch to the right parser based on file extension."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return parse_docx(path)
    if suffix in (".md", ".markdown", ".txt", ".text"):
        return parse_text(path.read_text(encoding="utf-8"), is_markdown=suffix != ".txt")
    raise ValueError(f"Unsupported file type: {suffix} (supported: .docx, .md, .txt)")
