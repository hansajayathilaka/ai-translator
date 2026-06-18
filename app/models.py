"""Domain dataclasses mirroring the SQLite schema."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SegmentStatus(str, Enum):
    PENDING = "pending"
    TRANSLATED = "translated"
    EDITED = "edited"
    REVIEWED = "reviewed"


class GlossaryStatus(str, Enum):
    CANDIDATE = "candidate"
    APPROVED = "approved"


@dataclass
class Project:
    id: int | None
    name: str
    source_lang: str
    target_lang: str
    model: str
    created_at: str | None = None


@dataclass
class BookContext:
    project_id: int
    domain: str = ""
    genre: str = ""
    tone: str = ""
    audience: str = ""
    summary: str = ""
    raw_outline: str = ""

    def to_prompt_block(self) -> str:
        """Render as a compact context block for translation prompts."""
        parts = []
        if self.domain:
            parts.append(f"Subject/domain: {self.domain}")
        if self.genre:
            parts.append(f"Genre: {self.genre}")
        if self.tone:
            parts.append(f"Tone/register: {self.tone}")
        if self.audience:
            parts.append(f"Audience: {self.audience}")
        if self.summary:
            parts.append(f"Summary: {self.summary}")
        return "\n".join(parts)


@dataclass
class Segment:
    id: int | None
    chapter_id: int
    idx: int
    source_text: str
    target_text: str = ""
    status: str = SegmentStatus.PENDING.value
    updated_at: str | None = None


@dataclass
class Chapter:
    id: int | None
    project_id: int
    idx: int
    heading: str
    source_text: str = ""
    context_summary: str = ""
    status: str = SegmentStatus.PENDING.value
    segments: list[Segment] = field(default_factory=list)


@dataclass
class GlossaryEntry:
    id: int | None
    project_id: int
    source_term: str
    target_term: str
    category: str = ""
    notes: str = ""
    locked: bool = False
    status: str = GlossaryStatus.CANDIDATE.value
