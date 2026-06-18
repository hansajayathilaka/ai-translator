"""Translate chapter segments in batches with full layered context."""

from __future__ import annotations

from collections.abc import Iterator

from app.config import SEGMENT_BATCH_SIZE
from app.gemini.client import GeminiClient
from app.gemini.prompts import TRANSLATOR_ROLE, refine_prompt, translate_batch_prompt
from app.models import BookContext, GlossaryEntry, Segment


def _relevant_glossary(
    glossary: list[GlossaryEntry], text: str
) -> list[GlossaryEntry]:
    """Keep only approved terms that actually appear in the batch text.

    This keeps prompts small for large books while still enforcing consistency
    where it matters.
    """
    lowered = text.lower()
    return [e for e in glossary if e.target_term and e.source_term.lower() in lowered]


def _batched(items: list, size: int) -> Iterator[list]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def translate_chapter(
    client: GeminiClient,
    src: str,
    tgt: str,
    book_ctx: BookContext,
    chapter_summary: str,
    glossary: list[GlossaryEntry],
    segments: list[Segment],
    previous_translation: str = "",
    only_pending: bool = True,
) -> Iterator[tuple[int, str]]:
    """Yield (segment_id, translation) as each batch completes.

    Yielding incrementally lets the caller persist progress immediately, so a
    long chapter is resumable even if interrupted mid-way.
    """
    system = TRANSLATOR_ROLE.format(src=src, tgt=tgt)
    targets = [s for s in segments if not (only_pending and s.target_text.strip())]
    prev = previous_translation

    for batch in _batched(targets, SEGMENT_BATCH_SIZE):
        batch_text = "\n".join(s.source_text for s in batch)
        relevant = _relevant_glossary(glossary, batch_text)
        prompt = translate_batch_prompt(
            src=src,
            tgt=tgt,
            book_ctx=book_ctx,
            chapter_summary=chapter_summary,
            glossary=relevant,
            previous_translation=prev,
            segments=[(s.id, s.source_text) for s in batch],
        )
        result = client.generate_json(prompt, system_instruction=system)
        if not isinstance(result, dict):
            result = {}
        for seg in batch:
            translation = (result.get(str(seg.id)) or "").strip()
            if translation:
                prev = translation
                yield seg.id, translation


def refine_segment(
    client: GeminiClient, src: str, tgt: str, source_text: str, draft: str
) -> str:
    """Second-pass review of one segment for top quality."""
    return client.generate_text(refine_prompt(src, tgt, source_text, draft), temperature=0.4)
