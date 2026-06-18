"""AI Translator — Streamlit entry point.

Run with:  streamlit run streamlit_app.py
"""

from __future__ import annotations

import streamlit as st

from app.db import init_db
from app.ui.pages import export_doc, glossary, import_doc, projects, translate

st.set_page_config(page_title="AI Book Translator", page_icon="🌐", layout="wide")

init_db()

navigation = st.navigation(
    [
        st.Page(projects.render, title="Projects", icon="📚", default=True),
        st.Page(import_doc.render, title="Import & Context", icon="📥"),
        st.Page(translate.render, title="Translate", icon="🌐"),
        st.Page(glossary.render, title="Glossary", icon="📖"),
        st.Page(export_doc.render, title="Export", icon="📤"),
    ]
)
navigation.run()
