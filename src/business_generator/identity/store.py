"""SQLite identity store — singleton connection, CRUD, versioning, pruning, diff, revert."""

import datetime
import difflib
import json
import sqlite3
from pathlib import Path
from typing import Optional

from business_generator.config import IDENTITY_DB_PATH
from business_generator.identity.models import CompanyIdentity

# Module-level singleton connection — tests monkeypatch this to None for isolation
_conn: sqlite3.Connection | None = None

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS identity_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_num INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    pinned_at TEXT,
    data_json TEXT NOT NULL,
    source_chunks_json TEXT NOT NULL DEFAULT '[]'
);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return the module-level singleton SQLite connection.

    If *db_path* is provided, always open a fresh connection to that path
    (used by tests via the tmp_identity_db fixture).  When *db_path* is None,
    use the module-level singleton backed by IDENTITY_DB_PATH.
    """
    global _conn

    if db_path is not None:
        # Tests pass an explicit path — always create a fresh connection so
        # that test isolation is guaranteed regardless of the singleton state.
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        _migrate(conn)
        return conn

    # Production path — use singleton
    if _conn is not None:
        return _conn

    resolved = IDENTITY_DB_PATH
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _migrate(conn)
    _conn = conn
    return _conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Create the identity_versions table if it does not exist."""
    conn.executescript(_SCHEMA_SQL)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def save_draft(
    identity: CompanyIdentity,
    source_chunks: list[str],
    db_path: Path | None = None,
) -> int:
    """Persist *identity* as a draft row and return the new version_num."""
    conn = get_connection(db_path)
    cursor = conn.execute(
        "SELECT COALESCE(MAX(version_num), 0) + 1 FROM identity_versions"
    )
    version_num: int = cursor.fetchone()[0]
    conn.execute(
        """
        INSERT INTO identity_versions (version_num, status, pinned_at, data_json, source_chunks_json)
        VALUES (?, 'draft', NULL, ?, ?)
        """,
        (version_num, identity.model_dump_json(), json.dumps(source_chunks)),
    )
    conn.commit()
    return version_num


def approve_identity(
    identity: CompanyIdentity,
    source_chunks: list[str] | None = None,
    db_path: Path | None = None,
) -> int:
    """Persist *identity* as an approved row, prune old versions, return version_num."""
    conn = get_connection(db_path)
    if source_chunks is None:
        source_chunks = []
    cursor = conn.execute(
        "SELECT COALESCE(MAX(version_num), 0) + 1 FROM identity_versions"
    )
    version_num: int = cursor.fetchone()[0]
    pinned_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO identity_versions (version_num, status, pinned_at, data_json, source_chunks_json)
        VALUES (?, 'approved', ?, ?, ?)
        """,
        (
            version_num,
            pinned_at,
            identity.model_dump_json(),
            json.dumps(source_chunks),
        ),
    )
    conn.commit()
    _prune_old_versions(conn)
    return version_num


def _prune_old_versions(conn: sqlite3.Connection) -> None:
    """Delete oldest approved rows, keeping only the 3 most recent."""
    conn.execute(
        """
        DELETE FROM identity_versions
        WHERE status = 'approved'
          AND id NOT IN (
              SELECT id FROM identity_versions
              WHERE status = 'approved'
              ORDER BY version_num DESC
              LIMIT 3
          )
        """
    )
    conn.commit()


def get_active(db_path: Path | None = None) -> Optional[CompanyIdentity]:
    """Return the most-recently approved CompanyIdentity, or None if none exists."""
    conn = get_connection(db_path)
    row = conn.execute(
        """
        SELECT data_json FROM identity_versions
        WHERE status = 'approved'
        ORDER BY version_num DESC
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        return None
    return CompanyIdentity.model_validate_json(row["data_json"])


def list_versions(db_path: Path | None = None) -> list[dict]:
    """Return all version rows ordered by version_num DESC."""
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT id, version_num, status, pinned_at, source_chunks_json
        FROM identity_versions
        ORDER BY version_num DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def revert_to_version(
    version_num: int,
    db_path: Path | None = None,
) -> Optional[CompanyIdentity]:
    """Re-approve an earlier version by inserting a new row with its data.

    Returns the CompanyIdentity that was reverted to, or None if not found.
    """
    conn = get_connection(db_path)
    row = conn.execute(
        """
        SELECT data_json, source_chunks_json FROM identity_versions
        WHERE version_num = ? AND status = 'approved'
        """,
        (version_num,),
    ).fetchone()
    if row is None:
        return None

    data_json = row["data_json"]
    source_chunks_json = row["source_chunks_json"]

    cursor = conn.execute(
        "SELECT COALESCE(MAX(version_num), 0) + 1 FROM identity_versions"
    )
    new_version_num: int = cursor.fetchone()[0]
    pinned_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    conn.execute(
        """
        INSERT INTO identity_versions (version_num, status, pinned_at, data_json, source_chunks_json)
        VALUES (?, 'approved', ?, ?, ?)
        """,
        (new_version_num, pinned_at, data_json, source_chunks_json),
    )
    conn.commit()
    _prune_old_versions(conn)
    return CompanyIdentity.model_validate_json(data_json)


def compute_diff(old: CompanyIdentity, new: CompanyIdentity) -> str:
    """Return a unified diff string between two CompanyIdentity instances.

    Returns an empty string when there are no differences.
    """
    old_lines = json.dumps(old.model_dump(), indent=2).splitlines(keepends=True)
    new_lines = json.dumps(new.model_dump(), indent=2).splitlines(keepends=True)
    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile="current (approved)",
        tofile="proposed (new)",
    )
    return "".join(diff)
