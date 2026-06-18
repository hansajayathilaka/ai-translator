"""Translate page: per-chapter context, batched translation, side-by-side edit."""

from __future__ import annotations

import streamlit as st

from app.gemini.client import GeminiError
from app.gemini.context_builder import build_chapter_summary
from app.gemini.glossary import extract_glossary_candidates
from app.gemini.translator import refine_segment, translate_chapter
from app.models import SegmentStatus
from app.repo import (
    get_book_context,
    get_chapter,
    list_chapters,
    list_glossary,
    refresh_chapter_status,
    save_chapter_context,
    save_segment_translation,
    upsert_glossary_candidate,
)
from app.ui.state import get_client, render_sidebar, require_project

_STATUS_ICON = {
    SegmentStatus.PENDING.value: "⬜",
    SegmentStatus.TRANSLATED.value: "✅",
    SegmentStatus.EDITED.value: "🟦",
    SegmentStatus.REVIEWED.value: "⭐",
}


def render() -> None:
    render_sidebar()
    project = require_project()
    st.title("🌐 Translate")

    chapters = list_chapters(project.id)
    if not chapters:
        st.info("No chapters. Import a document first.")
        return

    labels = [
        f"{_STATUS_ICON.get(c.status, '⬜')} {c.idx + 1}. {c.heading}" for c in chapters
    ]
    choice = st.selectbox("Chapter", range(len(chapters)), format_func=lambda i: labels[i])
    chapter = get_chapter(chapters[choice].id)

    _chapter_context_section(project, chapter)
    st.divider()
    _translate_controls(project, chapter)
    st.divider()
    _segment_editor(project, chapter)


def _chapter_context_section(project, chapter) -> None:
    st.subheader(f"Chapter context — {chapter.heading}")
    if st.button("🪄 Generate chapter context"):
        client = get_client()
        with st.spinner("Summarizing chapter…"):
            try:
                summary = build_chapter_summary(client, project.source_lang, chapter)
                save_chapter_context(chapter.id, summary)
                st.rerun()
            except GeminiError as exc:
                st.error(str(exc))
    summary = st.text_area(
        "Summary used as context for this chapter's translation",
        chapter.context_summary,
        height=100,
        key=f"ctx_{chapter.id}",
    )
    if st.button("Save chapter context", key=f"savectx_{chapter.id}"):
        save_chapter_context(chapter.id, summary)
        st.success("Saved.")


def _translate_controls(project, chapter) -> None:
    st.subheader("Translate")
    pending = [s for s in chapter.segments if not s.target_text.strip()]
    st.caption(
        f"{len(chapter.segments)} paragraphs · {len(pending)} not yet translated"
    )

    col1, col2 = st.columns(2)
    retranslate_all = col1.checkbox(
        "Re-translate everything (overwrite)", value=False, key=f"reall_{chapter.id}"
    )
    do_refine = col2.checkbox(
        "Refine pass (slower, higher quality)", value=False, key=f"refine_{chapter.id}"
    )

    if st.button("▶️ Translate chapter", type="primary", key=f"tr_{chapter.id}"):
        _run_translation(project, chapter, retranslate_all, do_refine)


def _run_translation(project, chapter, retranslate_all, do_refine) -> None:
    client = get_client()
    book_ctx = get_book_context(project.id)
    glossary = list_glossary(project.id, only_approved=True)
    segments = chapter.segments
    targets = segments if retranslate_all else [s for s in segments if not s.target_text.strip()]
    if not targets:
        st.info("Nothing to translate — all paragraphs already done.")
        return

    progress = st.progress(0.0, text="Translating…")
    done = 0
    try:
        for seg_id, translation in translate_chapter(
            client=client,
            src=project.source_lang,
            tgt=project.target_lang,
            book_ctx=book_ctx,
            chapter_summary=chapter.context_summary,
            glossary=glossary,
            segments=segments,
            only_pending=not retranslate_all,
        ):
            if do_refine:
                source = next(s.source_text for s in segments if s.id == seg_id)
                translation = refine_segment(
                    client, project.source_lang, project.target_lang, source, translation
                )
            save_segment_translation(seg_id, translation, SegmentStatus.TRANSLATED.value)
            done += 1
            progress.progress(min(done / len(targets), 1.0), text=f"Translated {done}/{len(targets)}")
    except GeminiError as exc:
        st.error(f"Translation stopped: {exc}")

    refresh_chapter_status(chapter.id)
    progress.empty()
    st.success(f"Translated {done} paragraph(s).")
    _extract_glossary_button(project, chapter)
    st.rerun()


def _extract_glossary_button(project, chapter) -> None:
    """Offer to mine this chapter for consistency terms after translating."""
    client = get_client()
    with st.spinner("Scanning chapter for key terms…"):
        try:
            candidates = extract_glossary_candidates(
                client, project.source_lang, project.target_lang, chapter.source_text
            )
            for c in candidates:
                upsert_glossary_candidate(
                    project.id, c["source_term"], c["target_term"], c["category"], c["notes"]
                )
            if candidates:
                st.info(
                    f"Found {len(candidates)} candidate term(s). Review them on the "
                    "**Glossary** page to keep the whole book consistent."
                )
        except GeminiError:
            pass  # Glossary mining is best-effort; don't block the workflow.


def _segment_editor(project, chapter) -> None:
    st.subheader("Review & edit")
    st.caption("Edit any translation; saved edits are marked and never overwritten by re-runs unless you choose to.")
    chapter = get_chapter(chapter.id)  # reload latest
    for seg in chapter.segments:
        icon = _STATUS_ICON.get(seg.status, "⬜")
        with st.expander(f"{icon} Paragraph {seg.idx + 1}", expanded=False):
            st.markdown(f"**{project.source_lang}:**")
            st.write(seg.source_text)
            edited = st.text_area(
                f"{project.target_lang}:",
                seg.target_text,
                key=f"seg_{seg.id}",
                height=120,
            )
            cols = st.columns([1, 1, 4])
            if cols[0].button("💾 Save", key=f"save_{seg.id}"):
                save_segment_translation(seg.id, edited, SegmentStatus.EDITED.value)
                refresh_chapter_status(chapter.id)
                st.rerun()
            if cols[1].button("⭐ Mark reviewed", key=f"rev_{seg.id}"):
                save_segment_translation(seg.id, edited, SegmentStatus.REVIEWED.value)
                refresh_chapter_status(chapter.id)
                st.rerun()
