import hashlib
import json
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


def postgres_enabled() -> bool:
    return bool(os.environ.get("DB_HOST"))


class PgResult:
    def __init__(self, rows, lastrowid=None):
        self._rows = list(rows or [])
        self.lastrowid = lastrowid

    def fetchone(self):
        if not self._rows:
            return None
        return self._rows.pop(0)

    def fetchall(self):
        rows = self._rows
        self._rows = []
        return rows


class PgConn:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.raw.commit()
        else:
            self.raw.rollback()
        self.raw.close()

    def _sql(self, sql: str, with_id: bool) -> str:
        text = " ".join(sql.split())
        text = text.replace("?", "%s")
        while " COLLATE NOCASE" in text.upper():
            start = text.upper().find(" COLLATE NOCASE")
            text = text[:start] + text[start + len(" COLLATE NOCASE"):]
        upper = text.upper()
        if upper.startswith("INSERT OR IGNORE"):
            text = "INSERT" + text[len("INSERT OR IGNORE"):]
            text = text.rstrip(";") + " ON CONFLICT DO NOTHING"
            upper = text.upper()
        if with_id and upper.startswith("INSERT") and "RETURNING" not in upper:
            if any(name in upper for name in ("INTO USERS", "INTO GUEST_SESSIONS", "INTO BOOKS", "INTO DOWNLOADS")):
                text = text.rstrip(";") + " RETURNING id"
        return text

    def execute(self, sql: str, args=()):
        statement = self._sql(sql, with_id=True)
        cur = self.raw.cursor()
        cur.execute(statement, args)
        rows = cur.fetchall() if cur.description else []
        lastrowid = rows[0]["id"] if rows and "id" in rows[0] and "RETURNING" in statement.upper() else None
        cur.close()
        return PgResult(rows, lastrowid)

    def executemany(self, sql: str, seq):
        statement = self._sql(sql, with_id=False)
        cur = self.raw.cursor()
        cur.executemany(statement, list(seq))
        cur.close()
        return PgResult([])

    def executescript(self, script: str):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)


def connect():
    if postgres_enabled():
        import psycopg
        from psycopg.rows import dict_row

        raw = psycopg.connect(
            host=os.environ["DB_HOST"],
            port=os.environ.get("DB_PORT", "5432"),
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USERNAME"],
            password=os.environ["DB_PASSWORD"],
            sslmode="require",
            row_factory=dict_row,
        )
        return PgConn(raw)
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
        schema = ROOT / "schema_pg.sql" if postgres_enabled() else SCHEMA
        conn.executescript(schema.read_text(encoding="utf-8"))
        ensure_user(conn, "Demo Reader", "reader@atrium.library", "Atrium2026", "member")
        ensure_user(conn, "Demo Librarian", "librarian@atrium.library", "Atrium2026", "admin")
        seed_books(conn)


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
                "user_id": None,
                "guest_session_id": row["guest_session_id"],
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
            "user_id": user["id"],
            "guest_session_id": None,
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


def seed_books(conn) -> None:
    if not postgres_enabled():
        columns = {row[1] for row in conn.execute("PRAGMA table_info(books)")}
        if "gutenberg_id" not in columns:
            conn.execute("ALTER TABLE books ADD COLUMN gutenberg_id INTEGER")
    existing = conn.execute("SELECT COUNT(*) AS total FROM books").fetchone()
    if int(existing["total"]):
        return
    payload = json.loads((ROOT / "books_seed.json").read_text(encoding="utf-8"))
    conn.executemany(
        """
        INSERT INTO books (title, author, category, language, description, source_url, file_format, gutenberg_id)
        VALUES (?, ?, ?, 'English', ?, ?, ?, ?)
        """,
        [
            (book["title"], book["author"], book["category"], book["description"], book["source_url"], book["file_format"], book["gutenberg_id"])
            for book in payload
        ],
    )


def book_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "category": row["category"],
        "published_year": row["published_year"],
        "language": row["language"],
        "description": row["description"],
        "source_url": row["source_url"],
        "file_format": row["file_format"],
        "gutenberg_id": row["gutenberg_id"],
    }


def categories() -> list[str]:
    with connect() as conn:
        rows = conn.execute("SELECT DISTINCT category FROM books ORDER BY category COLLATE NOCASE").fetchall()
    return [row["category"] for row in rows]


def search_books(query: str = "", category: str = "", limit: int = 200) -> list[dict]:
    clauses = []
    args: list = []
    query = query.strip()
    category = category.strip()
    if query:
        clauses.append("(title LIKE ? OR author LIKE ?)")
        needle = f"%{query}%"
        args.extend([needle, needle])
    if category:
        clauses.append("category = ?")
        args.append(category)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM books {where} ORDER BY title COLLATE NOCASE LIMIT ?",
            (*args, limit),
        ).fetchall()
    return [book_row(row) for row in rows]


def get_book(book_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return book_row(row) if row else None


def book_card(book: dict) -> str:
    year = f" ({book['published_year']})" if book.get("published_year") else ""
    source = book.get("source_url") or ""
    return (
        f"{book['title']}\n"
        f"{book['author']}{year}\n"
        f"{book['category']}\n\n"
        f"{book['description']}\n\n"
        "This is a public-domain book in the Atrium catalog.\n"
        f"{source}\n"
    )


def text_path(book: dict) -> Path | None:
    gutenberg_id = book.get("gutenberg_id")
    if not gutenberg_id:
        return None
    return ROOT / "texts" / f"{int(gutenberg_id)}.txt"


def book_excerpt(book: dict, limit: int = 900) -> str:
    path = text_path(book)
    if path is None or not path.is_file() or path.stat().st_size < 400:
        return ""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return raw.decode("utf-8", errors="replace")[:limit]


def book_file(book: dict) -> bytes:
    card = book_card(book).encode("utf-8")
    path = text_path(book)
    if path is not None and not os.environ.get("PYTEST_CURRENT_TEST"):
        if not path.is_file() or path.stat().st_size < 400:
            import fetch_texts
            fetch_texts.fetch_one(int(book["gutenberg_id"]))
    if path is None or not path.is_file() or path.stat().st_size < 400:
        return card
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return card + b"\n" + raw


def shelf_record() -> dict:
    with connect() as conn:
        books = conn.execute("SELECT COUNT(*) AS n FROM books").fetchone()["n"]
        members = conn.execute("SELECT COUNT(*) AS n FROM users WHERE role = 'member'").fetchone()["n"]
        guests = conn.execute("SELECT COUNT(*) AS n FROM guest_sessions").fetchone()["n"]
        downloads = conn.execute("SELECT COUNT(*) AS n FROM downloads").fetchone()["n"]
        rows = conn.execute(
            """
            SELECT books.title, books.author, COUNT(downloads.id) AS taken
            FROM downloads
            JOIN books ON books.id = downloads.book_id
            GROUP BY books.id, books.title, books.author
            ORDER BY taken DESC, books.title COLLATE NOCASE
            LIMIT 5
            """
        ).fetchall()
    return {
        "books": books,
        "members": members,
        "guest_visits": guests,
        "downloads": downloads,
        "top_books": [
            {"title": row["title"], "author": row["author"], "downloads": row["taken"]}
            for row in rows
        ],
    }


def record_download(session: dict, book_id: int) -> tuple[dict | None, str]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            return None, "missing"
        if session["kind"] == "guest":
            used = download_count(conn, guest_session_id=session["guest_session_id"])
            limit = GUEST_LIMIT
            owner = {"guest_session_id": session["guest_session_id"], "user_id": None}
        else:
            used = download_count(conn, user_id=session["user_id"])
            limit = MEMBER_LIMIT
            owner = {"guest_session_id": None, "user_id": session["user_id"]}
        if used >= limit:
            return None, "limit"
        conn.execute(
            """
            INSERT INTO downloads (user_id, guest_session_id, book_id, downloaded_at)
            VALUES (?, ?, ?, ?)
            """,
            (owner["user_id"], owner["guest_session_id"], book_id, iso(utcnow())),
        )
    return book_row(row), "ok"


def list_saved(session: dict, table: str) -> list[dict]:
    if session["kind"] != "member":
        return []
    with connect() as conn:
        rows = conn.execute(
            f"""
            SELECT books.* FROM {table}
            JOIN books ON books.id = {table}.book_id
            WHERE {table}.user_id = ?
            ORDER BY books.title COLLATE NOCASE
            """,
            (session["user_id"],),
        ).fetchall()
    return [book_row(row) for row in rows]


def save_item(session: dict, table: str, book_id: int, source: str = "reader") -> str:
    if session["kind"] != "member":
        return "guest"
    with connect() as conn:
        book = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
        if book is None:
            return "missing"
        if table == "library_items":
            conn.execute(
                """
                INSERT OR IGNORE INTO library_items (user_id, book_id, saved_at, source)
                VALUES (?, ?, ?, ?)
                """,
                (session["user_id"], book_id, iso(utcnow()), source),
            )
        else:
            conn.execute(
                "INSERT OR IGNORE INTO favorites (user_id, book_id, created_at) VALUES (?, ?, ?)",
                (session["user_id"], book_id, iso(utcnow())),
            )
    return "ok"


def remove_item(session: dict, table: str, book_id: int) -> None:
    if session["kind"] != "member":
        return
    with connect() as conn:
        conn.execute(f"DELETE FROM {table} WHERE user_id = ? AND book_id = ?", (session["user_id"], book_id))


def add_book(title: str, author: str, category: str, description: str, year: int | None) -> dict:
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO books (title, author, category, published_year, language, description, source_url, file_format)
            VALUES (?, ?, ?, ?, 'English', ?, '', 'txt')
            """,
            (title, author, category, year, description),
        )
        row = conn.execute("SELECT * FROM books WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return book_row(row)


def update_book(book_id: int, title: str, author: str, category: str, description: str, year: int | None) -> dict | None:
    with connect() as conn:
        existing = conn.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
        if existing is None:
            return None
        conn.execute(
            """
            UPDATE books
            SET title = ?, author = ?, category = ?, description = ?, published_year = ?
            WHERE id = ?
            """,
            (title, author, category, description, year, book_id),
        )
        row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return book_row(row)
