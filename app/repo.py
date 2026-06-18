"""Persistence helpers (CRUD) built on the SQLite schema in db.py."""

from __future__ import annotations

import sqlite3

from app.db import get_connection, init_db
from app.models import (
    BookContext,
    Chapter,
    GlossaryEntry,
    GlossaryStatus,
    Project,
    Segment,
    SegmentStatus,
)


# --- Projects ----------------------------------------------------------------
def create_project(name: str, source_lang: str, target_lang: str, model: str) -> int:
    init_db()
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO project (name, source_lang, target_lang, model) VALUES (?,?,?,?)",
            (name, source_lang, target_lang, model),
        )
        project_id = cur.lastrowid
        conn.execute("INSERT INTO book_context (project_id) VALUES (?)", (project_id,))
        conn.commit()
        return project_id
    finally:
        conn.close()


def list_projects() -> list[Project]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM project ORDER BY created_at DESC").fetchall()
        return [_row_to_project(r) for r in rows]
    finally:
        conn.close()


def get_project(project_id: int) -> Project | None:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM project WHERE id = ?", (project_id,)).fetchone()
        return _row_to_project(row) if row else None
    finally:
        conn.close()


def update_project_model(project_id: int, model: str) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE project SET model = ? WHERE id = ?", (model, project_id))
        conn.commit()
    finally:
        conn.close()


def delete_project(project_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM project WHERE id = ?", (project_id,))
        conn.commit()
    finally:
        conn.close()


# --- Book context ------------------------------------------------------------
def get_book_context(project_id: int) -> BookContext:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM book_context WHERE project_id = ?", (project_id,)
        ).fetchone()
        if not row:
            return BookContext(project_id=project_id)
        return BookContext(
            project_id=project_id,
            domain=row["domain"],
            genre=row["genre"],
            tone=row["tone"],
            audience=row["audience"],
            summary=row["summary"],
            raw_outline=row["raw_outline"],
        )
    finally:
        conn.close()


def save_book_context(ctx: BookContext) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO book_context (project_id, domain, genre, tone, audience, summary, raw_outline)
            VALUES (:project_id, :domain, :genre, :tone, :audience, :summary, :raw_outline)
            ON CONFLICT(project_id) DO UPDATE SET
                domain=excluded.domain, genre=excluded.genre, tone=excluded.tone,
                audience=excluded.audience, summary=excluded.summary,
                raw_outline=excluded.raw_outline
            """,
            ctx.__dict__,
        )
        conn.commit()
    finally:
        conn.close()


# --- Chapters & segments -----------------------------------------------------
def replace_chapters(project_id: int, chapters: list[Chapter]) -> None:
    """Wipe existing chapters for a project and insert a fresh parsed set."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM chapter WHERE project_id = ?", (project_id,))
        for ch in chapters:
            cur = conn.execute(
                "INSERT INTO chapter (project_id, idx, heading, source_text, status) "
                "VALUES (?,?,?,?,?)",
                (project_id, ch.idx, ch.heading, ch.source_text, SegmentStatus.PENDING.value),
            )
            chapter_id = cur.lastrowid
            for seg in ch.segments:
                conn.execute(
                    "INSERT INTO segment (chapter_id, idx, source_text) VALUES (?,?,?)",
                    (chapter_id, seg.idx, seg.source_text),
                )
        conn.commit()
    finally:
        conn.close()


def list_chapters(project_id: int) -> list[Chapter]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM chapter WHERE project_id = ? ORDER BY idx", (project_id,)
        ).fetchall()
        return [_row_to_chapter(r) for r in rows]
    finally:
        conn.close()


def get_chapter(chapter_id: int) -> Chapter | None:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM chapter WHERE id = ?", (chapter_id,)).fetchone()
        if not row:
            return None
        chapter = _row_to_chapter(row)
        chapter.segments = list_segments(chapter_id)
        return chapter
    finally:
        conn.close()


def save_chapter_context(chapter_id: int, summary: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE chapter SET context_summary = ? WHERE id = ?", (summary, chapter_id)
        )
        conn.commit()
    finally:
        conn.close()


def set_chapter_status(chapter_id: int, status: str) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE chapter SET status = ? WHERE id = ?", (status, chapter_id))
        conn.commit()
    finally:
        conn.close()


def list_segments(chapter_id: int) -> list[Segment]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM segment WHERE chapter_id = ? ORDER BY idx", (chapter_id,)
        ).fetchall()
        return [_row_to_segment(r) for r in rows]
    finally:
        conn.close()


def save_segment_translation(segment_id: int, target_text: str, status: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE segment SET target_text = ?, status = ?, updated_at = datetime('now') "
            "WHERE id = ?",
            (target_text, status, segment_id),
        )
        conn.commit()
    finally:
        conn.close()


def refresh_chapter_status(chapter_id: int) -> str:
    """Recompute a chapter's rollup status from its segments and persist it."""
    segments = list_segments(chapter_id)
    if not segments:
        status = SegmentStatus.PENDING.value
    elif all(s.status != SegmentStatus.PENDING.value for s in segments):
        status = SegmentStatus.TRANSLATED.value
    elif any(s.status != SegmentStatus.PENDING.value for s in segments):
        status = SegmentStatus.EDITED.value  # partial
    else:
        status = SegmentStatus.PENDING.value
    set_chapter_status(chapter_id, status)
    return status


# --- Glossary ----------------------------------------------------------------
def list_glossary(project_id: int, only_approved: bool = False) -> list[GlossaryEntry]:
    conn = get_connection()
    try:
        query = "SELECT * FROM glossary_entry WHERE project_id = ?"
        params: tuple = (project_id,)
        if only_approved:
            query += " AND status = ?"
            params = (project_id, GlossaryStatus.APPROVED.value)
        query += " ORDER BY status, source_term COLLATE NOCASE"
        rows = conn.execute(query, params).fetchall()
        return [_row_to_glossary(r) for r in rows]
    finally:
        conn.close()


def upsert_glossary_candidate(
    project_id: int, source_term: str, target_term: str, category: str = "", notes: str = ""
) -> None:
    """Insert a candidate term. Never overwrite an existing (esp. approved) entry."""
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO glossary_entry (project_id, source_term, target_term, category, notes, status)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(project_id, source_term) DO NOTHING
            """,
            (project_id, source_term, target_term, category, notes, GlossaryStatus.CANDIDATE.value),
        )
        conn.commit()
    finally:
        conn.close()


def save_glossary_entry(entry: GlossaryEntry) -> None:
    conn = get_connection()
    try:
        if entry.id:
            conn.execute(
                "UPDATE glossary_entry SET source_term=?, target_term=?, category=?, "
                "notes=?, locked=?, status=? WHERE id=?",
                (
                    entry.source_term, entry.target_term, entry.category, entry.notes,
                    int(entry.locked), entry.status, entry.id,
                ),
            )
        else:
            conn.execute(
                "INSERT INTO glossary_entry (project_id, source_term, target_term, category, "
                "notes, locked, status) VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(project_id, source_term) DO UPDATE SET "
                "target_term=excluded.target_term, category=excluded.category, "
                "notes=excluded.notes, locked=excluded.locked, status=excluded.status",
                (
                    entry.project_id, entry.source_term, entry.target_term, entry.category,
                    entry.notes, int(entry.locked), entry.status,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def delete_glossary_entry(entry_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM glossary_entry WHERE id = ?", (entry_id,))
        conn.commit()
    finally:
        conn.close()


# --- Row mappers -------------------------------------------------------------
def _row_to_project(row: sqlite3.Row) -> Project:
    return Project(
        id=row["id"], name=row["name"], source_lang=row["source_lang"],
        target_lang=row["target_lang"], model=row["model"], created_at=row["created_at"],
    )


def _row_to_chapter(row: sqlite3.Row) -> Chapter:
    return Chapter(
        id=row["id"], project_id=row["project_id"], idx=row["idx"], heading=row["heading"],
        source_text=row["source_text"], context_summary=row["context_summary"],
        status=row["status"],
    )


def _row_to_segment(row: sqlite3.Row) -> Segment:
    return Segment(
        id=row["id"], chapter_id=row["chapter_id"], idx=row["idx"],
        source_text=row["source_text"], target_text=row["target_text"],
        status=row["status"], updated_at=row["updated_at"],
    )


def _row_to_glossary(row: sqlite3.Row) -> GlossaryEntry:
    return GlossaryEntry(
        id=row["id"], project_id=row["project_id"], source_term=row["source_term"],
        target_term=row["target_term"], category=row["category"], notes=row["notes"],
        locked=bool(row["locked"]), status=row["status"],
    )
