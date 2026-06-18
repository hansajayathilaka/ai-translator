"""SQLite connection and schema initialization."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS project (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    source_lang  TEXT NOT NULL,
    target_lang  TEXT NOT NULL,
    model        TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS book_context (
    project_id   INTEGER PRIMARY KEY REFERENCES project(id) ON DELETE CASCADE,
    domain       TEXT DEFAULT '',
    genre        TEXT DEFAULT '',
    tone         TEXT DEFAULT '',
    audience     TEXT DEFAULT '',
    summary      TEXT DEFAULT '',
    raw_outline  TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS chapter (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    idx             INTEGER NOT NULL,
    heading         TEXT NOT NULL,
    source_text     TEXT DEFAULT '',
    context_summary TEXT DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS segment (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id   INTEGER NOT NULL REFERENCES chapter(id) ON DELETE CASCADE,
    idx          INTEGER NOT NULL,
    source_text  TEXT NOT NULL,
    target_text  TEXT DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'pending',
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS glossary_entry (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER NOT NULL REFERENCES project(id) ON DELETE CASCADE,
    source_term  TEXT NOT NULL,
    target_term  TEXT DEFAULT '',
    category     TEXT DEFAULT '',
    notes        TEXT DEFAULT '',
    locked       INTEGER NOT NULL DEFAULT 0,
    status       TEXT NOT NULL DEFAULT 'candidate',
    UNIQUE(project_id, source_term)
);

CREATE INDEX IF NOT EXISTS idx_chapter_project ON chapter(project_id, idx);
CREATE INDEX IF NOT EXISTS idx_segment_chapter ON segment(chapter_id, idx);
CREATE INDEX IF NOT EXISTS idx_glossary_project ON glossary_entry(project_id);
"""


def get_connection(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    """Return a configured connection. Rows behave like dicts."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | str = DB_PATH) -> None:
    """Create tables if they do not exist."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
