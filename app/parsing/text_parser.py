"""Parse plain text / Markdown into chapters and paragraph segments."""

from __future__ import annotations

import re

from app.models import Chapter
from app.parsing.chapter_detect import Block, blocks_to_chapters, looks_like_heading

_MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def parse_text(content: str, is_markdown: bool = True) -> list[Chapter]:
    """Split on blank lines into paragraphs; detect headings.

    Markdown ``#`` headings are authoritative when present. Otherwise we fall
    back to text heuristics so a plain .txt with title-like lines still splits.
    """
    # Normalize line endings, then split into blank-line-separated paragraphs.
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    raw_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", normalized)]
    blocks: list[Block] = []

    for para in raw_paragraphs:
        if not para:
            continue
        md_match = _MD_HEADING_RE.match(para) if is_markdown else None
        if md_match:
            blocks.append(Block(text=md_match.group(2).strip(), is_heading=True))
            continue
        # A single short line on its own paragraph may be a heading.
        if "\n" not in para and looks_like_heading(para):
            blocks.append(Block(text=para, is_heading=True))
            continue
        blocks.append(Block(text=para, is_heading=False))

    return blocks_to_chapters(blocks)
