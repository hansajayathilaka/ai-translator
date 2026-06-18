"""Prompt templates. Kept in one place so quality can be tuned centrally."""

from __future__ import annotations

from app.models import BookContext, GlossaryEntry

# --- System / role instruction ----------------------------------------------
TRANSLATOR_ROLE = (
    "You are an expert literary translator translating from {src} to {tgt}. "
    "Your goal is HIGH-QUALITY translation: preserve the full meaning, the tone, "
    "the register, idioms, cultural nuance, and the author's voice and emotional "
    "vibe. Produce natural, fluent {tgt} as a skilled human translator would — "
    "not a literal word-for-word rendering. Never summarize, omit, censor, or add "
    "content. Keep names and proper nouns consistent."
)


def book_profile_prompt(src: str, tgt: str, outline: str, samples: str) -> str:
    return (
        f"You are preparing to translate a book from {src} to {tgt}.\n"
        "Analyze the chapter outline and text samples below and produce a concise "
        "profile that a translator can use for context.\n\n"
        f"CHAPTER OUTLINE:\n{outline}\n\n"
        f"TEXT SAMPLES:\n{samples}\n\n"
        "Return the profile as the requested JSON object. Keep each field short "
        "(1-2 sentences). Write the profile in English."
    )


def chapter_summary_prompt(src: str, heading: str, chapter_text: str) -> str:
    return (
        f"Summarize the following {src} book chapter titled \"{heading}\" so a "
        "translator understands its content, characters, and tone before "
        "translating. 3-5 sentences, in English.\n\n"
        f"CHAPTER TEXT:\n{chapter_text}"
    )


def glossary_extraction_prompt(src: str, tgt: str, chapter_text: str) -> str:
    return (
        f"From the following {src} text, extract special terms that must be "
        f"translated CONSISTENTLY throughout a book into {tgt}: proper nouns "
        "(people, places, organizations), domain-specific jargon, invented words, "
        "and recurring key phrases. Ignore ordinary common words.\n"
        f"For each, propose the best {tgt} translation and a short note on why.\n\n"
        f"TEXT:\n{chapter_text}\n\n"
        "Return the requested JSON list. If there are no special terms, return an "
        "empty list."
    )


def _glossary_block(entries: list[GlossaryEntry]) -> str:
    if not entries:
        return ""
    lines = [
        f"- {e.source_term} → {e.target_term}" + (f"  ({e.notes})" if e.notes else "")
        for e in entries
        if e.target_term
    ]
    if not lines:
        return ""
    return (
        "GLOSSARY — use these exact translations consistently for these terms:\n"
        + "\n".join(lines)
    )


def translate_batch_prompt(
    src: str,
    tgt: str,
    book_ctx: BookContext,
    chapter_summary: str,
    glossary: list[GlossaryEntry],
    previous_translation: str,
    segments: list[tuple[int, str]],
) -> str:
    """Assemble the layered translation prompt for a batch of segments.

    ``segments`` is a list of (id, source_text). The model is asked to return a
    JSON object keyed by the same ids so alignment is preserved.
    """
    parts: list[str] = [TRANSLATOR_ROLE.format(src=src, tgt=tgt), ""]

    book_block = book_ctx.to_prompt_block()
    if book_block:
        parts.append("BOOK CONTEXT:\n" + book_block + "\n")
    if chapter_summary:
        parts.append("CHAPTER CONTEXT:\n" + chapter_summary + "\n")

    gloss = _glossary_block(glossary)
    if gloss:
        parts.append(gloss + "\n")

    if previous_translation:
        parts.append(
            "PREVIOUS PARAGRAPH (already translated, for flow — do NOT re-translate):\n"
            + previous_translation
            + "\n"
        )

    parts.append(
        "Translate each numbered paragraph below into "
        f"{tgt}. Return a JSON object mapping each id (as a string) to its "
        "translation. Translate only; do not add commentary.\n"
    )
    for seg_id, text in segments:
        parts.append(f"[{seg_id}] {text}")

    return "\n".join(parts)


def refine_prompt(src: str, tgt: str, source_text: str, draft: str) -> str:
    return (
        f"You are revising a {src}→{tgt} translation for maximum fidelity and "
        f"natural {tgt} fluency. Compare the source and the draft. Fix mistakes, "
        "awkward phrasing, and tone mismatches while preserving meaning and the "
        "author's voice. Return ONLY the improved translation.\n\n"
        f"SOURCE:\n{source_text}\n\n"
        f"DRAFT TRANSLATION:\n{draft}"
    )
