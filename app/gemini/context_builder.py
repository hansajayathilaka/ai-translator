"""Build the book profile and per-chapter summaries via Gemini."""

from __future__ import annotations

from app.config import BOOK_SAMPLE_CHARS
from app.gemini.client import GeminiClient
from app.gemini.prompts import book_profile_prompt, chapter_summary_prompt
from app.models import BookContext, Chapter

_BOOK_PROFILE_SCHEMA = {
    "type": "object",
    "properties": {
        "domain": {"type": "string"},
        "genre": {"type": "string"},
        "tone": {"type": "string"},
        "audience": {"type": "string"},
        "summary": {"type": "string"},
    },
    "required": ["domain", "genre", "tone", "audience", "summary"],
}


def build_outline(chapters: list[Chapter]) -> str:
    """Plain-text list of chapter headings for context prompts."""
    return "\n".join(f"{i + 1}. {ch.heading}" for i, ch in enumerate(chapters))


def build_book_context(
    client: GeminiClient, project_id: int, src: str, tgt: str, chapters: list[Chapter]
) -> BookContext:
    """Generate a book profile from headings + a sample of each chapter's text."""
    outline = build_outline(chapters)
    samples = "\n\n".join(
        f"## {ch.heading}\n{ch.source_text[:BOOK_SAMPLE_CHARS]}"
        for ch in chapters
        if ch.source_text
    )
    data = client.generate_json(
        book_profile_prompt(src, tgt, outline, samples),
        schema=_BOOK_PROFILE_SCHEMA,
    )
    return BookContext(
        project_id=project_id,
        domain=data.get("domain", ""),
        genre=data.get("genre", ""),
        tone=data.get("tone", ""),
        audience=data.get("audience", ""),
        summary=data.get("summary", ""),
        raw_outline=outline,
    )


def build_chapter_summary(client: GeminiClient, src: str, chapter: Chapter) -> str:
    """Generate a short summary for a single chapter."""
    if not chapter.source_text.strip():
        return ""
    return client.generate_text(
        chapter_summary_prompt(src, chapter.heading, chapter.source_text),
        temperature=0.3,
    )
