"""Projects page: create, open, and delete translation projects."""

from __future__ import annotations

import streamlit as st

from app.config import (
    DEFAULT_MODEL,
    DEFAULT_SOURCE_LANG,
    DEFAULT_TARGET_LANG,
    LANGUAGES,
)
from app.gemini.client import list_models
from app.repo import create_project, delete_project, list_projects
from app.ui.state import current_api_key, render_sidebar


def render() -> None:
    render_sidebar()
    st.title("📚 Projects")
    st.caption("A project is one book: its language pair, model, chapters, and glossary.")

    _new_project_form()
    st.divider()
    _project_list()


def _model_options() -> list[str]:
    api_key = current_api_key()
    if not api_key:
        return [DEFAULT_MODEL]
    if "model_options" not in st.session_state:
        st.session_state["model_options"] = list_models(api_key)
    return st.session_state["model_options"]


def _new_project_form() -> None:
    st.subheader("New project")
    models = _model_options()
    default_model_idx = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0

    with st.form("new_project"):
        name = st.text_input("Project name", placeholder="My Book")
        col1, col2 = st.columns(2)
        src = col1.selectbox(
            "From language", LANGUAGES, index=LANGUAGES.index(DEFAULT_SOURCE_LANG)
        )
        tgt = col2.selectbox(
            "To language", LANGUAGES, index=LANGUAGES.index(DEFAULT_TARGET_LANG)
        )
        model = st.selectbox("Gemini model", models, index=default_model_idx)
        submitted = st.form_submit_button("Create project", type="primary")

    if submitted:
        if not name.strip():
            st.error("Please enter a project name.")
            return
        if src == tgt:
            st.error("Source and target languages must differ.")
            return
        project_id = create_project(name.strip(), src, tgt, model)
        st.session_state["project_id"] = project_id
        st.success(f"Created '{name}'. Head to **Import** to add your document.")
        st.rerun()


def _project_list() -> None:
    st.subheader("Your projects")
    projects = list_projects()
    if not projects:
        st.info("No projects yet. Create one above.")
        return

    active_id = st.session_state.get("project_id")
    for project in projects:
        is_active = project.id == active_id
        cols = st.columns([4, 2, 1, 1])
        label = f"**{project.name}**" + ("  ✅" if is_active else "")
        cols[0].markdown(label)
        cols[0].caption(f"{project.source_lang} → {project.target_lang} · `{project.model}`")
        cols[1].caption(f"created {project.created_at}")
        if cols[2].button("Open", key=f"open_{project.id}", disabled=is_active):
            st.session_state["project_id"] = project.id
            st.rerun()
        if cols[3].button("🗑", key=f"del_{project.id}", help="Delete project"):
            delete_project(project.id)
            if is_active:
                st.session_state.pop("project_id", None)
            st.rerun()
