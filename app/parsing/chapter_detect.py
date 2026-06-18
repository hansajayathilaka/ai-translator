"""Shared helpers for turning a flat list of blocks into chapters + segments."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models import Chapter, Segment

# A "Chapter N", "CHAPTER ONE", "Part 2", roman numerals, or "1." style line.
_CHAPTER_RE = re.compile(
    r"^\s*(chapter|part|section|book)\b"
    r"|^\s*[IVXLCDM]+\.?\s*$"
    r"|^\s*\d+\s*[.)]\s+\S",
    re.IGNORECASE,
)


@dataclass
class Block:
    """One parsed unit of the source document."""
    text: str
    is_heading: bool


def looks_like_heading(text: str) -> bool:
    """Heuristic for plain-text lines that act as chapter headings."""
    stripped = text.strip()
    if not stripped:
        return False
    if _CHAPTER_RE.search(stripped):
        return True
    # Short, title-like lines with no terminal punctuation.
    if len(stripped) <= 60 and not stripped.endswith((".", "!", "?", ":", ";", ",")):
        words = stripped.split()
        if 1 <= len(words) <= 9:
            return True
    return False


def blocks_to_chapters(blocks: list[Block]) -> list[Chapter]:
    """Group blocks into chapters, splitting at headings.

    Body blocks before the first heading become an implicit opening chapter so
    no content is lost. If there are no headings at all, everything goes into a
    single "Full Document" chapter.
    """
    chapters: list[Chapter] = []
    current_heading = ""
    current_bodies: list[str] = []

    def flush() -> None:
        if not current_heading and not current_bodies:
            return
        heading = current_heading or "Untitled"
        idx = len(chapters)
        segments = [
            Segment(id=None, chapter_id=0, idx=i, source_text=t)
            for i, t in enumerate(current_bodies)
        ]
        chapters.append(
            Chapter(
                id=None,
                project_id=0,
                idx=idx,
                heading=heading,
                source_text="\n\n".join(current_bodies),
                segments=segments,
            )
        )

    for block in blocks:
        if block.is_heading:
            flush()
            current_heading = block.text.strip()
            current_bodies = []
        else:
            text = block.text.strip()
            if text:
                current_bodies.append(text)
    flush()

    if not chapters:
        chapters.append(Chapter(id=None, project_id=0, idx=0, heading="Full Document"))
    # Re-index sequentially in case the first chapter was implicit.
    for i, ch in enumerate(chapters):
        ch.idx = i
    return chapters
