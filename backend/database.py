"""Database access for the Campus Customs backend.

All queries use parameters (?) — never string formatting — to prevent SQL injection.
Product reads open the database read-only; only account creation writes to it.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

HW4_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW4_DIR / "data"
DB_PATH = DATA_DIR / "campus_customs.db"
IMAGES_DIR = DATA_DIR / "products"


class DatabaseUnavailable(Exception):
    """The database file is missing or can't be opened."""


def _connect(read_only: bool) -> sqlite3.Connection:
    if not DB_PATH.is_file():
        raise DatabaseUnavailable("database file not found")
    mode = "ro" if read_only else "rw"
    try:
        conn = sqlite3.connect(f"file:{DB_PATH}?mode={mode}", uri=True, timeout=5)
    except sqlite3.Error as exc:
        raise DatabaseUnavailable(str(exc)) from exc
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def read_db():
    """Read-only connection (products, inventory)."""
    conn = _connect(read_only=True)
    try:
        yield conn
    except sqlite3.Error as exc:
        raise DatabaseUnavailable(str(exc)) from exc
    finally:
        conn.close()


@contextmanager
def write_db():
    """Read-write connection; commits on success, rolls back on error."""
    conn = _connect(read_only=False)
    try:
        yield conn
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise
    except sqlite3.Error as exc:
        conn.rollback()
        raise DatabaseUnavailable(str(exc)) from exc
    finally:
        conn.close()
