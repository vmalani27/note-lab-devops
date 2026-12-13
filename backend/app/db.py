from typing import Any

import psycopg
from psycopg.rows import dict_row

from .config import MAX_NOTES_LIST, get_db_settings


def get_connection() -> psycopg.Connection[dict[str, Any]]:
    """Open a short-lived psycopg 3 connection using PG* environment variables."""
    settings = get_db_settings()
    return psycopg.connect(**settings, row_factory=dict_row, connect_timeout=3)


def check_health() -> None:
    """Verify database connectivity with a minimal query."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()


def list_notes(limit: int = MAX_NOTES_LIST) -> list[dict[str, Any]]:
    """Return the most recent notes, capped at MAX_NOTES_LIST."""
    capped_limit = max(1, min(limit, MAX_NOTES_LIST))
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, content, created_at FROM notes ORDER BY created_at DESC, id DESC LIMIT %s",
                (capped_limit,),
            )
            return cur.fetchall()


def create_note(content: str) -> dict[str, Any]:
    """Insert a single note using a parameterized query."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (content) VALUES (%s) RETURNING id, content, created_at",
                (content,),
            )
            row = cur.fetchone()
        conn.commit()
    assert row is not None
    return row


def delete_note(note_id: int) -> bool:
    """Delete a note by id. Returns True if a row was deleted."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM notes WHERE id = %s RETURNING id",
                (note_id,),
            )
            row = cur.fetchone()
        conn.commit()
    return row is not None
