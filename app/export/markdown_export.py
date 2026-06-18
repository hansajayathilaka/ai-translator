"""Export the translated book as Markdown."""

from __future__ import annotations

from app.models import Chapter
from app.repo import list_segments


def build_markdown(title: str, chapters: list[Chapter], use_source: bool = False) -> str:
    """Render chapters to a Markdown string.

    ``use_source`` emits the original text instead of the translation (handy for
    side-by-side review or exporting an un-translated section).
    """
    lines: list[str] = [f"# {title}", ""]
    for ch in chapters:
        lines.append(f"## {ch.heading}")
        lines.append("")
        for seg in list_segments(ch.id):
            text = seg.source_text if use_source else (seg.target_text or seg.source_text)
            lines.append(text)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"
