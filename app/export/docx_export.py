"""Export the translated book as a .docx file."""

from __future__ import annotations

import io

from docx import Document
from docx.shared import Pt

from app.models import Chapter
from app.repo import list_segments

# A Unicode font with good Sinhala coverage; Word falls back gracefully if the
# font isn't installed on the reader's machine.
_BODY_FONT = "Nirmala UI"


def build_docx(title: str, chapters: list[Chapter], use_source: bool = False) -> bytes:
    """Render chapters to a .docx and return the bytes."""
    document = Document()
    normal = document.styles["Normal"]
    normal.font.name = _BODY_FONT
    normal.font.size = Pt(12)

    document.add_heading(title, level=0)
    for ch in chapters:
        document.add_heading(ch.heading, level=1)
        for seg in list_segments(ch.id):
            text = seg.source_text if use_source else (seg.target_text or seg.source_text)
            document.add_paragraph(text)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
