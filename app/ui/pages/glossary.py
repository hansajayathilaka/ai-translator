"""Glossary page: review/edit/approve the terminology table for consistency."""

from __future__ import annotations

import streamlit as st

from app.models import GlossaryEntry, GlossaryStatus
from app.repo import (
    delete_glossary_entry,
    list_glossary,
    save_glossary_entry,
)
from app.ui.state import render_sidebar, require_project


def render() -> None:
    render_sidebar()
    project = require_project()
    st.title("📖 Glossary")
    st.caption(
        "Approved terms are injected into every translation so special names and "
        "jargon stay consistent across the whole book. Candidates come from the AI "
        "after each chapter — review, edit, then approve."
    )

    _add_term_form(project)
    st.divider()
    _glossary_table(project)


def _add_term_form(project) -> None:
    with st.expander("➕ Add a term manually"):
        with st.form("add_term"):
            cols = st.columns(2)
            source_term = cols[0].text_input(f"{project.source_lang} term")
            target_term = cols[1].text_input(f"{project.target_lang} translation")
            category = st.text_input("Category", placeholder="person / place / jargon …")
            notes = st.text_input("Notes")
            if st.form_submit_button("Add (approved)", type="primary"):
                if source_term.strip():
                    save_glossary_entry(
                        GlossaryEntry(
                            id=None,
                            project_id=project.id,
                            source_term=source_term.strip(),
                            target_term=target_term.strip(),
                            category=category.strip(),
                            notes=notes.strip(),
                            locked=True,
                            status=GlossaryStatus.APPROVED.value,
                        )
                    )
                    st.success("Added.")
                    st.rerun()
                else:
                    st.error("Source term is required.")


def _glossary_table(project) -> None:
    entries = list_glossary(project.id)
    if not entries:
        st.info("No terms yet. They'll appear here as you translate chapters.")
        return

    approved = sum(1 for e in entries if e.status == GlossaryStatus.APPROVED.value)
    st.markdown(f"**{len(entries)} terms** · {approved} approved, {len(entries) - approved} candidates")

    for e in entries:
        is_approved = e.status == GlossaryStatus.APPROVED.value
        badge = "✅" if is_approved else "🕓"
        with st.expander(f"{badge} {e.source_term} → {e.target_term or '—'}"):
            cols = st.columns(2)
            target = cols[0].text_input("Translation", e.target_term, key=f"t_{e.id}")
            category = cols[1].text_input("Category", e.category, key=f"c_{e.id}")
            notes = st.text_input("Notes", e.notes, key=f"n_{e.id}")

            btns = st.columns([1, 1, 1, 3])
            if btns[0].button("💾 Save", key=f"s_{e.id}"):
                _save(e, target, category, notes, e.status)
            if not is_approved and btns[1].button("✅ Approve", key=f"a_{e.id}"):
                _save(e, target, category, notes, GlossaryStatus.APPROVED.value)
            if is_approved and btns[1].button("↩ Unapprove", key=f"u_{e.id}"):
                _save(e, target, category, notes, GlossaryStatus.CANDIDATE.value)
            if btns[2].button("🗑 Delete", key=f"d_{e.id}"):
                delete_glossary_entry(e.id)
                st.rerun()


def _save(entry: GlossaryEntry, target, category, notes, status) -> None:
    entry.target_term = target.strip()
    entry.category = category.strip()
    entry.notes = notes.strip()
    entry.status = status
    entry.locked = status == GlossaryStatus.APPROVED.value
    save_glossary_entry(entry)
    st.rerun()
