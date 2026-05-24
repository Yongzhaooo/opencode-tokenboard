"""Read-only SQLite access to opencode session data."""
import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any


def _connect_ro(db_path: Path) -> sqlite3.Connection:
    """Open opencode.db in read-only mode via URI."""
    uri = db_path.resolve().as_uri()
    conn = sqlite3.connect(f"{uri}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def query_sessions(db_path: Path, since_ts: Optional[float] = None) -> List[Dict[str, Any]]:
    """Return all sessions from opencode.db, optionally filtered by time_created >= since_ts.
    
    Returns list of dicts with keys matching session table columns.
    """
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = _connect_ro(db_path)
    try:
        cur = conn.cursor()
        if since_ts is not None:
            cur.execute(
                "SELECT * FROM session WHERE time_created >= ? ORDER BY time_created DESC",
                (since_ts,)
            )
        else:
            cur.execute("SELECT * FROM session ORDER BY time_created DESC")
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


def query_session_count(db_path: Path) -> int:
    """Quick count of all sessions."""
    if not db_path.is_file():
        return 0
    conn = _connect_ro(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM session").fetchone()[0]
    finally:
        conn.close()
