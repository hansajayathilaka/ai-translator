"""Export page: download the translated book as DOCX or Markdown."""

from __future__ import annotations

import streamlit as st

from app.export import build_docx, build_markdown
from app.models import SegmentStatus
from app.repo import list_chapters, list_segments
from app.ui.state import render_sidebar, require_project


def render() -> None:
    render_sidebar()
    project = require_project()
    st.title("📤 Export")

    chapters = list_chapters(project.id)
    if not chapters:
        st.info("Nothing to export yet.")
        return

    _progress_summary(chapters)
    st.divider()

    title = st.text_input("Document title", project.name)
    fmt = st.radio("Format", ["DOCX", "Markdown"], horizontal=True)
    safe = title.strip().replace(" ", "_") or "translation"

    if fmt == "DOCX":
        data = build_docx(title, chapters)
        st.download_button(
            "⬇️ Download .docx",
            data=data,
            file_name=f"{safe}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
        )
    else:
        text = build_markdown(title, chapters)
        st.download_button(
            "⬇️ Download .md",
            data=text.encode("utf-8"),
            file_name=f"{safe}.md",
            mime="text/markdown",
            type="primary",
        )
        with st.expander("Preview"):
            st.code(text[:4000], language="markdown")


def _progress_summary(chapters) -> None:
    total = 0
    translated = 0
    for ch in chapters:
        for seg in list_segments(ch.id):
            total += 1
            if seg.status != SegmentStatus.PENDING.value:
                translated += 1
    pct = (translated / total) if total else 0.0
    st.progress(pct, text=f"{translated}/{total} paragraphs translated ({pct:.0%})")
    if translated < total:
        st.caption("Untranslated paragraphs export with their original source text.")
