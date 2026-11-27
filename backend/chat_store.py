"""Conversation memory.

Signed-in customers: messages are saved in the existing chat_messages table
(user_id, role, content, products_json, created_at) and can be reloaded later.
Every query filters by the user id from the verified session, so a customer can
only ever read their own messages.

Guests: a short history is kept in server memory only (lost on restart, expires
after 2 hours) so follow-up questions work. Nothing is written to the database.
"""

from __future__ import annotations

import json
import secrets
import time

from database import read_db, write_db

GUEST_COOKIE = "cc_guest_chat"
GUEST_TTL_SECONDS = 2 * 3600
GUEST_MAX_MESSAGES = 20
_guest: dict[str, tuple[float, list[tuple[str, str]]]] = {}


# ---- Signed-in customers (database) ----

def save_exchange(user_id: int, user_text: str, assistant_text: str, product_ids: list[str],
                  page_ids: list[str] | None = None) -> None:
    """product_ids = cards shown in the chat; page_ids = products shown on the page (up to 30 are recorded)."""
    shown = [{"product_id": p, "shown_as": "chat"} for p in product_ids]
    shown += [{"product_id": p, "shown_as": "page"} for p in (page_ids or [])[:30] if p not in product_ids]
    products_json = json.dumps(shown) if shown else None
    with write_db() as db:
        db.execute("INSERT INTO chat_messages (user_id, role, content, products_json) VALUES (?, 'user', ?, NULL)",
                   (user_id, user_text))
        db.execute("INSERT INTO chat_messages (user_id, role, content, products_json) VALUES (?, 'assistant', ?, ?)",
                   (user_id, assistant_text, products_json))


def load_history(user_id: int, limit: int = 50) -> list[dict]:
    """The customer's own most recent messages, oldest first."""
    with read_db() as db:
        rows = db.execute(
            "SELECT role, content, products_json, created_at FROM chat_messages "
            "WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
    out = []
    for r in reversed(rows):
        ids, page_ids = [], []
        if r["products_json"]:
            try:
                items = [p for p in json.loads(r["products_json"]) if isinstance(p, dict)]
                ids = [p.get("product_id") for p in items if p.get("shown_as", "chat") == "chat"]
                page_ids = [p.get("product_id") for p in items if p.get("shown_as") == "page"]
            except (ValueError, TypeError):
                ids, page_ids = [], []
        out.append({"role": r["role"], "content": r["content"], "product_ids": [i for i in ids if i],
                    "page_ids": [i for i in page_ids if i], "created_at": r["created_at"]})
    return out


def history_for_agent(user_id: int, n: int) -> list[tuple[str, str]]:
    msgs = load_history(user_id, limit=n)
    return [(m["role"], _with_products_note(m["content"], m["product_ids"] + m["page_ids"])) for m in msgs]


# ---- Guests (memory only) ----

def guest_id(existing: str | None) -> str:
    return existing if existing and existing in _guest else secrets.token_urlsafe(16)


def guest_history(gid: str) -> list[tuple[str, str]]:
    _expire()
    return list(_guest.get(gid, (0, []))[1])


def guest_add(gid: str, user_text: str, assistant_text: str, product_ids: list[str]) -> None:
    _expire()
    msgs = _guest.get(gid, (0, []))[1]
    msgs += [("user", user_text), ("assistant", _with_products_note(assistant_text, product_ids))]
    _guest[gid] = (time.time(), msgs[-GUEST_MAX_MESSAGES:])


def guest_clear(gid: str | None) -> None:
    if gid:
        _guest.pop(gid, None)


def _expire() -> None:
    now = time.time()
    for k in [k for k, (t, _) in _guest.items() if now - t > GUEST_TTL_SECONDS]:
        _guest.pop(k, None)


def _with_products_note(text: str, product_ids: list[str]) -> str:
    # Lets the AI know which products were shown earlier ("the second one"), without old prices or stock.
    return f"{text}\n[Products shown: {', '.join(product_ids[:8])}]" if product_ids else text
