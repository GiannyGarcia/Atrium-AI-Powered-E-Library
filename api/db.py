import hashlib
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "schema.sql"

GUEST_LIMIT = 5
MEMBER_LIMIT = 10


def db_path() -> str:
    return os.environ.get("ATRIUM_DB", str(ROOT / "atrium.db"))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime) -> str:
    return value.isoformat()


def connect() -> sqlite3.Connection:
    path = Path(db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, _, digest = stored.partition("$")
    if not salt or not digest:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return secrets.compare_digest(check.hex(), digest)


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        ensure_user(conn, "Demo Reader", "reader@atrium.library", "Atrium2026", "member")
        ensure_user(conn, "Demo Librarian", "librarian@atrium.library", "Atrium2026", "admin")


def ensure_user(conn: sqlite3.Connection, name: str, email: str, password: str, role: str) -> None:
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        return
    conn.execute(
        "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, email, hash_password(password), role, iso(utcnow())),
    )


def create_session(kind: str, user_id: int | None = None, guest_session_id: int | None = None, hours: int = 12) -> str:
    token = secrets.token_urlsafe(32)
    now = utcnow()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO sessions (token, kind, user_id, guest_session_id, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (token, kind, user_id, guest_session_id, iso(now), iso(now + timedelta(hours=hours))),
        )
    return token


def delete_session(token: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def download_count(conn: sqlite3.Connection, user_id: int | None = None, guest_session_id: int | None = None) -> int:
    if user_id is not None:
        row = conn.execute("SELECT COUNT(*) AS total FROM downloads WHERE user_id = ?", (user_id,)).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM downloads WHERE guest_session_id = ?",
            (guest_session_id,),
        ).fetchone()
    return int(row["total"])


def public_session(row: sqlite3.Row) -> dict | None:
    expires = datetime.fromisoformat(row["expires_at"])
    if expires < utcnow():
        delete_session(row["token"])
        return None

    with connect() as conn:
        if row["kind"] == "guest":
            used = download_count(conn, guest_session_id=row["guest_session_id"])
            limit = GUEST_LIMIT
            return {
                "kind": "guest",
                "name": "Guest",
                "email": None,
                "role": "guest",
                "download_limit": limit,
                "download_count": used,
                "downloads_remaining": max(limit - used, 0),
                "limit_scope": "session",
            }

        user = conn.execute("SELECT * FROM users WHERE id = ?", (row["user_id"],)).fetchone()
        if user is None:
            return None
        used = download_count(conn, user_id=user["id"])
        limit = MEMBER_LIMIT
        return {
            "kind": "member",
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "download_limit": limit,
            "download_count": used,
            "downloads_remaining": max(limit - used, 0),
            "limit_scope": "account",
        }


def session_from_token(token: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
    if row is None:
        return None
    return public_session(row)


def book_count() -> int:
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM books").fetchone()
    return int(row["total"])
