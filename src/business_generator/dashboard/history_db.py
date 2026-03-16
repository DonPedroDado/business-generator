"""SQLite CRUD for analysis history.

Schema: analysis_history(id AUTOINCREMENT, question TEXT, blend_ratio REAL, result_json TEXT, created_at TEXT ISO-8601 UTC)
"""

import datetime
import json
import sqlite3
from pathlib import Path
from typing import Optional

HISTORY_DB_PATH = Path(__file__).resolve().parents[3] / "data" / "analysis_history.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    question    TEXT NOT NULL,
    blend_ratio REAL NOT NULL,
    result_json TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""


def _resolve_path(db_path: Optional[Path]) -> Path:
    return db_path if db_path is not None else HISTORY_DB_PATH


def init_db(db_path: Optional[Path] = None) -> None:
    """Create the analysis_history table if it does not exist.

    Creates parent directories as needed.
    """
    path = _resolve_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute(_SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


def save_analysis(
    question: str,
    blend_ratio: float,
    result_dict: dict,
    db_path: Optional[Path] = None,
) -> int:
    """Insert a new analysis record and return its integer id."""
    path = _resolve_path(db_path)
    created_at = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    result_json = json.dumps(result_dict)
    conn = sqlite3.connect(path)
    try:
        cur = conn.execute(
            "INSERT INTO analysis_history (question, blend_ratio, result_json, created_at) VALUES (?, ?, ?, ?)",
            (question, blend_ratio, result_json, created_at),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_analyses(limit: int = 50, db_path: Optional[Path] = None) -> list[dict]:
    """Return analyses ordered by id DESC, excluding result_json (summary only).

    Each dict contains: id, question, blend_ratio, created_at.
    """
    path = _resolve_path(db_path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "SELECT id, question, blend_ratio, created_at FROM analysis_history ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def get_analysis(id: int, db_path: Optional[Path] = None) -> Optional[dict]:
    """Return the full row including result_json for a given id, or None if not found."""
    path = _resolve_path(db_path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "SELECT id, question, blend_ratio, result_json, created_at FROM analysis_history WHERE id = ?",
            (id,),
        )
        row = cur.fetchone()
        return dict(row) if row is not None else None
    finally:
        conn.close()


def delete_analysis(id: int, db_path: Optional[Path] = None) -> None:
    """Delete the analysis record with the given id."""
    path = _resolve_path(db_path)
    conn = sqlite3.connect(path)
    try:
        conn.execute("DELETE FROM analysis_history WHERE id = ?", (id,))
        conn.commit()
    finally:
        conn.close()
