"""Extract candidate terminology from a chapter for the consistency glossary."""

from __future__ import annotations

from app.gemini.client import GeminiClient
from app.gemini.prompts import glossary_extraction_prompt

_GLOSSARY_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "source_term": {"type": "string"},
            "target_term": {"type": "string"},
            "category": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": ["source_term", "target_term"],
    },
}


def extract_glossary_candidates(
    client: GeminiClient, src: str, tgt: str, chapter_text: str
) -> list[dict]:
    """Return a list of candidate term dicts for a chapter (may be empty)."""
    if not chapter_text.strip():
        return []
    data = client.generate_json(
        glossary_extraction_prompt(src, tgt, chapter_text),
        schema=_GLOSSARY_SCHEMA,
        temperature=0.2,
    )
    if not isinstance(data, list):
        return []
    candidates = []
    for item in data:
        term = (item.get("source_term") or "").strip()
        if not term:
            continue
        candidates.append(
            {
                "source_term": term,
                "target_term": (item.get("target_term") or "").strip(),
                "category": (item.get("category") or "").strip(),
                "notes": (item.get("notes") or "").strip(),
            }
        )
    return candidates
