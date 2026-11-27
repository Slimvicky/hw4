"""Customer accounts: registration, password hashing, login and sessions.

Passwords
- Hashed with PBKDF2-HMAC-SHA256, 120,000 iterations (the course database's settings),
  stored as  pbkdf2_sha256$<salt>$<hex hash>.
- Every new account gets its own random salt. Login re-uses the stored salt and compares
  hashes in constant time.
- Passwords and hashes are never returned by the API, logged, or given to the chatbot.

Sessions
- On login the server creates a long random token. The browser only gets that token, in an
  HttpOnly cookie (JavaScript can't read it). The server stores a SHA-256 fingerprint of the
  token, the user id and an expiry time in data/sessions.db (a separate file, so the course
  database's tables are unchanged). Logging out deletes the session.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass

from database import DATA_DIR, write_db, read_db

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 120_000
SESSION_COOKIE = "cc_session"
SESSION_DAYS = 7
SESSIONS_DB = DATA_DIR / "sessions.db"
MIN_PASSWORD_LENGTH = 8
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")

# Brute-force protection: after 5 wrong passwords for one email, wait 15 minutes.
MAX_FAILED = 5
LOCK_SECONDS = 15 * 60
_failed: dict[str, list[float]] = {}


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)  # new random salt for every new account
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), ITERATIONS).hex()
    return f"{ALGORITHM}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt, expected = stored.split("$", 2)
    except ValueError:
        return False
    if algorithm != ALGORITHM:
        return False
    candidate = hash_password(password, salt).split("$", 2)[2]  # same salt as when stored
    return hmac.compare_digest(candidate, expected)              # constant-time comparison


_DUMMY_HASH = hash_password("not-a-real-password")


# ---------------------------------------------------------------------------
# Registration and login
# ---------------------------------------------------------------------------

class AuthError(Exception):
    def __init__(self, message: str, field_errors: dict[str, str] | None = None, status: int = 400):
        super().__init__(message)
        self.message = message
        self.field_errors = field_errors or {}
        self.status = status


@dataclass
class PublicUser:
    """The only account details the website (and later the chatbot) may see."""
    id: int
    first_name: str


def validate_registration(first: str, last: str, email: str, password: str, confirm: str) -> dict[str, str]:
    errors = {}
    if not first.strip():
        errors["first_name"] = "Please enter your first name."
    if not last.strip():
        errors["last_name"] = "Please enter your last name."
    if not email.strip():
        errors["email"] = "Please enter your email address."
    elif not EMAIL_RE.match(email.strip()):
        errors["email"] = "Please enter a valid email address."
    if not password:
        errors["password"] = "Please choose a password."
    elif len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"Your password needs at least {MIN_PASSWORD_LENGTH} characters."
    if not confirm:
        errors["confirm_password"] = "Please confirm your password."
    elif password and confirm != password:
        errors["confirm_password"] = "Passwords don't match."
    for key, value, limit in (("first_name", first, 60), ("last_name", last, 60), ("email", email, 254)):
        if len(value.strip()) > limit and key not in errors:
            errors[key] = "That's too long."
    return errors


def register(first: str, last: str, email: str, password: str, confirm: str) -> None:
    errors = validate_registration(first, last, email, password, confirm)
    if errors:
        raise AuthError("Please fix the highlighted fields.", errors)
    first, last, email = first.strip(), last.strip(), email.strip().lower()
    with read_db() as db:
        exists = db.execute("SELECT 1 FROM users WHERE lower(email) = ?", (email,)).fetchone()
    if exists:
        raise AuthError("An account with this email already exists. Try logging in instead.",
                        {"email": "This email is already registered."}, status=409)
    try:
        with write_db() as db:
            db.execute(
                "INSERT INTO users (name, email, password_hash, first_name, last_name) VALUES (?, ?, ?, ?, ?)",
                (f"{first} {last}", email, hash_password(password), first, last),
            )
    except sqlite3.IntegrityError:  # e.g. two sign-ups with the same email at the same moment
        raise AuthError("An account with this email already exists. Try logging in instead.",
                        {"email": "This email is already registered."}, status=409)


def authenticate(email: str, password: str) -> PublicUser:
    email = email.strip().lower()
    generic = AuthError("Your email or password is incorrect.", status=401)
    if not email or not password:
        raise generic
    now = time.time()
    recent = [t for t in _failed.get(email, []) if now - t < LOCK_SECONDS]
    if len(recent) >= MAX_FAILED:
        raise AuthError("Too many attempts. Please wait a few minutes and try again.", status=429)
    with read_db() as db:
        row = db.execute("SELECT id, name, first_name, password_hash FROM users WHERE lower(email) = ?",
                         (email,)).fetchone()
    if row is None:
        verify_password(password, _DUMMY_HASH)  # same work either way, so timing doesn't reveal which was wrong
        _failed[email] = recent + [now]
        raise generic
    if not verify_password(password, row["password_hash"]):
        _failed[email] = recent + [now]
        raise generic
    _failed.pop(email, None)
    first = (row["first_name"] or row["name"].split(" ")[0] or "there").strip()
    return PublicUser(id=int(row["id"]), first_name=first)


# ---------------------------------------------------------------------------
# Sessions (stored in data/sessions.db, not in the course database)
# ---------------------------------------------------------------------------

def _sessions() -> sqlite3.Connection:
    conn = sqlite3.connect(SESSIONS_DB, timeout=5)
    conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
        created_at REAL NOT NULL, expires_at REAL NOT NULL)""")
    return conn


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with _sessions() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        conn.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)",
                     (_fingerprint(token), user_id, now, now + SESSION_DAYS * 86400))
    return token


def session_user(token: str | None) -> PublicUser | None:
    if not token:
        return None
    with _sessions() as conn:
        row = conn.execute("SELECT user_id, expires_at FROM sessions WHERE token_hash = ?",
                           (_fingerprint(token),)).fetchone()
    if row is None or row[1] < time.time():
        return None
    with read_db() as db:
        u = db.execute("SELECT id, name, first_name FROM users WHERE id = ?", (row[0],)).fetchone()
    if u is None:
        return None
    return PublicUser(id=int(u["id"]), first_name=(u["first_name"] or u["name"].split(" ")[0]).strip())


def end_session(token: str | None) -> None:
    if token:
        with _sessions() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_fingerprint(token),))


def account_for_agent(user_id: int) -> dict | None:
    """Name and email for the chatbot's dependencies. Deliberately never selects password_hash."""
    with read_db() as db:
        row = db.execute("SELECT id, name, first_name, email FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        return None
    return {"user_id": int(row["id"]), "full_name": row["name"],
            "first_name": (row["first_name"] or row["name"].split(" ")[0]).strip(), "email": row["email"]}
