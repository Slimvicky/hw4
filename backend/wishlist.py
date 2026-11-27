"""Wishlist / favorites for signed-in customers (Problem 9).

Stored in a small new table in the course database, keyed by the user id from the verified
session (never from the browser). Only product ids are stored.
"""

from __future__ import annotations

from database import read_db, write_db

_ready = False


def _ensure_table() -> None:
    global _ready
    if _ready:
        return
    with write_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS wishlist (
            user_id INTEGER NOT NULL REFERENCES users(id),
            product_id TEXT NOT NULL REFERENCES catalogue(product_id),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (user_id, product_id))""")
    _ready = True


def list_ids(user_id: int) -> list[str]:
    _ensure_table()
    with read_db() as db:
        rows = db.execute("SELECT product_id FROM wishlist WHERE user_id = ? ORDER BY created_at DESC, rowid DESC",
                          (user_id,)).fetchall()
    return [r["product_id"] for r in rows]


def add(user_id: int, product_ids: list[str]) -> None:
    _ensure_table()
    with write_db() as db:
        for pid in product_ids:
            exists = db.execute("SELECT 1 FROM catalogue WHERE product_id = ?", (pid,)).fetchone()
            if exists:
                db.execute("INSERT OR IGNORE INTO wishlist (user_id, product_id) VALUES (?, ?)", (user_id, pid))


def remove(user_id: int, product_id: str) -> None:
    _ensure_table()
    with write_db() as db:
        db.execute("DELETE FROM wishlist WHERE user_id = ? AND product_id = ?", (user_id, product_id))
