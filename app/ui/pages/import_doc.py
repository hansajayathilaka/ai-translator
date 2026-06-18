"""Import page: upload a document, parse chapters, build the book context."""

from __future__ import annotations

from app.config import UPLOAD_DIR
from app.gemini.client import GeminiError
from app.gemini.context_builder import build_book_context
from app.models import BookContext
from app.parsing import parse_document
from app.repo import (
    get_book_context,
    list_chapters,
    replace_chapters,
    save_book_context,
)
from app.ui.state import get_client, render_sidebar, require_project

import streamlit as st


def render() -> None:
    render_sidebar()
    project = require_project()
    st.title("📥 Import & Context")
    st.caption(f"Project: **{project.name}** ({project.source_lang} → {project.target_lang})")

    _upload_section(project)
    st.divider()
    _chapter_preview(project)
    st.divider()
    _book_context_section(project)


def _upload_section(project) -> None:
    st.subheader("1. Upload document")
    uploaded = st.file_uploader(
        "Book file", type=["docx", "md", "markdown", "txt"], accept_multiple_files=False
    )
    if uploaded and st.button("Parse document", type="primary"):
        dest = UPLOAD_DIR / f"project_{project.id}_{uploaded.name}"
        dest.write_bytes(uploaded.getbuffer())
        try:
            chapters = parse_document(dest)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not parse file: {exc}")
            return
        replace_chapters(project.id, chapters)
        total_segments = sum(len(c.segments) for c in chapters)
        st.success(
            f"Parsed **{len(chapters)} chapters** / **{total_segments} paragraphs**. "
            "Review below, then generate the book context."
        )
        st.rerun()


def _chapter_preview(project) -> None:
    chapters = list_chapters(project.id)
    if not chapters:
        st.info("No chapters yet — upload and parse a document above.")
        return
    st.subheader(f"2. Parsed chapters ({len(chapters)})")
    for ch in chapters:
        from app.repo import list_segments

        n = len(list_segments(ch.id))
        with st.expander(f"{ch.idx + 1}. {ch.heading}  —  {n} paragraphs"):
            st.write(ch.source_text[:600] + ("…" if len(ch.source_text) > 600 else ""))


def _book_context_section(project) -> None:
    chapters = list_chapters(project.id)
    if not chapters:
        return
    st.subheader("3. Book context")
    st.caption(
        "This profile is fed into every translation so wording, tone, and vibe stay "
        "consistent. Generate it with AI, then edit freely."
    )

    if st.button("🪄 Generate book context with AI"):
        client = get_client()
        with st.spinner("Analyzing chapters…"):
            try:
                ctx = build_book_context(
                    client, project.id, project.source_lang, project.target_lang, chapters
                )
                save_book_context(ctx)
                st.success("Book context generated.")
            except GeminiError as exc:
                st.error(str(exc))

    ctx = get_book_context(project.id)
    with st.form("book_context_form"):
        domain = st.text_input("Subject / domain", ctx.domain)
        genre = st.text_input("Genre", ctx.genre)
        tone = st.text_input("Tone / register", ctx.tone)
        audience = st.text_input("Audience", ctx.audience)
        summary = st.text_area("Summary", ctx.summary, height=120)
        if st.form_submit_button("Save book context", type="primary"):
            save_book_context(
                BookContext(
                    project_id=project.id,
                    domain=domain,
                    genre=genre,
                    tone=tone,
                    audience=audience,
                    summary=summary,
                    raw_outline=ctx.raw_outline,
                )
            )
            st.success("Saved.")
