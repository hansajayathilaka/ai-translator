"""Shared Streamlit session helpers: API key, model, active project, client."""

from __future__ import annotations

import streamlit as st

from app.config import get_api_key
from app.gemini.client import GeminiClient, GeminiError
from app.models import Project
from app.repo import get_project


def current_api_key() -> str | None:
    """Session override (sidebar) takes precedence over the .env key."""
    return st.session_state.get("api_key") or get_api_key()


def active_project() -> Project | None:
    project_id = st.session_state.get("project_id")
    if not project_id:
        return None
    return get_project(project_id)


def require_project() -> Project:
    """Return the active project or stop the page with a friendly message."""
    project = active_project()
    if project is None:
        st.warning("Select or create a project on the **Projects** page first.")
        st.stop()
    return project


def get_client() -> GeminiClient:
    """Build a Gemini client for the active project's model, or stop the page."""
    api_key = current_api_key()
    if not api_key:
        st.error("No Gemini API key. Add one in the sidebar (or set GEMINI_API_KEY).")
        st.stop()
    project = require_project()
    try:
        return GeminiClient(api_key=api_key, model=project.model)
    except GeminiError as exc:
        st.error(str(exc))
        st.stop()


def render_sidebar() -> None:
    """Sidebar shown on every page: API key field + active project banner."""
    with st.sidebar:
        st.text_input(
            "Gemini API key",
            type="password",
            key="api_key",
            help="Stored only in this session, never written to disk. "
            "Falls back to GEMINI_API_KEY from your .env.",
            placeholder="paste key to override .env",
        )
        if current_api_key():
            st.caption("🔑 API key set")
        else:
            st.caption("⚠️ No API key yet")

        project = active_project()
        st.divider()
        if project:
            st.markdown(f"**Project:** {project.name}")
            st.caption(f"{project.source_lang} → {project.target_lang} · `{project.model}`")
        else:
            st.caption("No project selected")
