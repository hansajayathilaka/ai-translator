"""Parse .docx into chapters/segments using Word heading styles."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from app.models import Chapter
from app.parsing.chapter_detect import Block, blocks_to_chapters, looks_like_heading


def parse_docx(path: str | Path) -> list[Chapter]:
    document = Document(str(path))
    blocks: list[Block] = []
    for para in document.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = (para.style.name or "").lower() if para.style else ""
        # Word "Heading 1/2/.." and "Title" styles mark chapter boundaries.
        is_heading = style.startswith("heading") or style == "title"
        # Fall back to text heuristics for docs that don't use heading styles.
        if not is_heading and looks_like_heading(text):
            is_heading = True
        blocks.append(Block(text=text, is_heading=is_heading))
    return blocks_to_chapters(blocks)
