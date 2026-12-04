from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

import agent
import db

AGENT_PLAN = {
    "status": "embedded",
    "phase": 3,
    "embedded": True,
    "model": "Gemini",
    "host": "backend-only",
    "rule": "It searches this shelf, opens the book, and asks before it saves.",
    "tools": [
        {"name": "search_books", "purpose": "Find books by title, author, or category."},
        {"name": "get_book", "purpose": "Open one catalog record."},
        {"name": "compare_books", "purpose": "Compare two or more real records."},
        {"name": "recommend_books", "purpose": "Suggest books that are actually on the shelf."},
        {"name": "save_to_library", "purpose": "Save a book only after the reader confirms."},
    ],
}


class RegisterBody(BaseModel):
    name: str
    email: str
    password: str


class LoginBody(BaseModel):
    email: str
    password: str


class BookBody(BaseModel):
    title: str
    author: str
    category: str
    description: str = ""
    published_year: int | None = None


class BookIdBody(BaseModel):
    book_id: int


class AgentSearchBody(BaseModel):
    query: str = ""


class AgentSaveBody(BaseModel):
    book_id: int
    confirmed: bool = False


class CompareBody(BaseModel):
    book_ids: list[int]


class RecommendBody(BaseModel):
    query: str = ""
    book_id: int | None = None


class AskBody(BaseModel):
    message: str
    history: list[dict] = []


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Atrium API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def clean_email(value: str) -> str:
    return value.strip().lower()


def valid_email(value: str) -> bool:
    if " " in value or "@" not in value or len(value) > 120:
        return False
    local, _, domain = value.partition("@")
    return bool(local) and "." in domain and "@" not in domain


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in required.")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Sign in required.")
    return token


def require_session(authorization: str | None = Header(default=None)) -> tuple[str, dict]:
    token = bearer_token(authorization)
    session = db.session_from_token(token)
    if session is None:
        raise HTTPException(status_code=401, detail="Sign in required.")
    return token, session


@app.get("/api/health")
def health():
    return {"ok": True, "service": "atrium-api", "phase": 1}


@app.post("/api/auth/register", status_code=201)
def register(body: RegisterBody):
    name = body.name.strip()
    email = clean_email(body.email)
    if len(name) < 2:
        raise HTTPException(status_code=422, detail="Enter your name.")
    if not valid_email(email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    if len(body.password) < 8:
        raise HTTPException(status_code=422, detail="Use at least 8 characters for the password.")

    with db.connect() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with that email already exists.")
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, 'member', ?)",
            (name, email, db.hash_password(body.password), db.iso(db.utcnow())),
        )
        user_id = cursor.lastrowid

    token = db.create_session("member", user_id=user_id)
    session = db.session_from_token(token)
    return {"token": token, "session": session}


@app.post("/api/auth/login")
def login(body: LoginBody):
    email = clean_email(body.email)
    with db.connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None or not db.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Email or password does not match.")
    token = db.create_session("member", user_id=user["id"])
    return {"token": token, "session": db.session_from_token(token)}


@app.post("/api/auth/guest")
def guest():
    with db.connect() as conn:
        cursor = conn.execute(
            "INSERT INTO guest_sessions (created_at) VALUES (?)",
            (db.iso(db.utcnow()),),
        )
        guest_id = cursor.lastrowid
    token = db.create_session("guest", guest_session_id=guest_id, hours=8)
    return {"token": token, "session": db.session_from_token(token)}


@app.post("/api/auth/logout")
def logout(authorization: str | None = Header(default=None)):
    token, _session = require_session(authorization)
    db.delete_session(token)
    return {"ok": True}


@app.get("/api/me")
def me(authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    return session


@app.get("/api/catalog/summary")
def catalog_summary(authorization: str | None = Header(default=None)):
    require_session(authorization)
    return {
        "book_count": db.book_count(),
        "target": 200,
        "status": "The shelf is loaded.",
    }


@app.get("/api/books")
def books(q: str = "", category: str = "", authorization: str | None = Header(default=None)):
    require_session(authorization)
    return {"books": db.search_books(q, category), "categories": db.categories()}


@app.get("/api/books/{book_id}")
def book_detail(book_id: int, authorization: str | None = Header(default=None)):
    require_session(authorization)
    book = db.get_book(book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return book


@app.get("/api/books/{book_id}/file")
def book_file(book_id: int, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    book, result = db.record_download(session, book_id)
    if result == "missing":
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    if result == "limit":
        scope = "visit" if session["kind"] == "guest" else "account"
        raise HTTPException(status_code=403, detail=f"The download limit for this {scope} has been reached.")
    name = "".join(ch if ch.isalnum() else "-" for ch in book["title"]).strip("-") or "book"
    return Response(
        content=db.book_file(book),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name[:80]}.txt"'},
    )


def require_member(session: dict) -> None:
    if session["kind"] != "member":
        raise HTTPException(status_code=403, detail="Create an account to keep books.")


def require_admin(session: dict) -> None:
    if session.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Librarian access only.")


def clean_book(body: BookBody) -> tuple[str, str, str, str, int | None]:
    title = body.title.strip()
    author = body.author.strip()
    category = body.category.strip()
    description = body.description.strip()
    if len(title) < 2 or len(author) < 2 or len(category) < 2:
        raise HTTPException(status_code=422, detail="Enter a title, author, and category.")
    return title, author, category, description, body.published_year


@app.get("/api/library")
def library(authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    return {"books": db.list_saved(session, "library_items")}


@app.post("/api/library")
def save_library(body: BookIdBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_member(session)
    result = db.save_item(session, "library_items", body.book_id)
    if result == "missing":
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return {"ok": True}


@app.delete("/api/library/{book_id}")
def remove_library(book_id: int, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_member(session)
    db.remove_item(session, "library_items", book_id)
    return {"ok": True}


@app.get("/api/favorites")
def favorites(authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    return {"books": db.list_saved(session, "favorites")}


@app.post("/api/favorites")
def save_favorite(body: BookIdBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_member(session)
    result = db.save_item(session, "favorites", body.book_id)
    if result == "missing":
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return {"ok": True}


@app.delete("/api/favorites/{book_id}")
def remove_favorite(book_id: int, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_member(session)
    db.remove_item(session, "favorites", book_id)
    return {"ok": True}


@app.post("/api/admin/books", status_code=201)
def create_book(body: BookBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_admin(session)
    title, author, category, description, year = clean_book(body)
    return db.add_book(title, author, category, description, year)


@app.put("/api/admin/books/{book_id}")
def edit_book(book_id: int, body: BookBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_admin(session)
    title, author, category, description, year = clean_book(body)
    book = db.update_book(book_id, title, author, category, description, year)
    if book is None:
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return book


@app.get("/api/agent/plan")
def agent_plan(authorization: str | None = Header(default=None)):
    require_session(authorization)
    return AGENT_PLAN


@app.post("/api/agent/search")
def agent_search(body: AgentSearchBody, authorization: str | None = Header(default=None)):
    require_session(authorization)
    found = db.search_books(body.query, limit=8)
    return {"books": found}


@app.post("/api/agent/book")
def agent_book(body: BookIdBody, authorization: str | None = Header(default=None)):
    require_session(authorization)
    book = db.get_book(body.book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return book


@app.post("/api/agent/compare")
def agent_compare(body: CompareBody, authorization: str | None = Header(default=None)):
    require_session(authorization)
    payload, books = agent.run_tool("compare_books", {"book_ids": body.book_ids})
    if len(books) < 2:
        raise HTTPException(status_code=422, detail="Choose two books that are on the shelf.")
    return payload


@app.post("/api/agent/recommend")
def agent_recommend(body: RecommendBody, authorization: str | None = Header(default=None)):
    require_session(authorization)
    payload, _books = agent.run_tool("recommend_books", {"query": body.query, "book_id": body.book_id})
    return payload


@app.post("/api/agent/ask")
def agent_ask(body: AskBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    try:
        return agent.ask(body.message, body.history, member=session["kind"] == "member")
    except agent.ModelMissing:
        raise HTTPException(status_code=503, detail="Gemini is not configured on this server.")
    except agent.ModelFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except ValueError:
        raise HTTPException(status_code=422, detail="Ask a question about the shelf.")


@app.get("/api/admin/stats")
def admin_stats(authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_admin(session)
    return db.shelf_record()


@app.post("/api/agent/save")
def agent_save(body: AgentSaveBody, authorization: str | None = Header(default=None)):
    _token, session = require_session(authorization)
    require_member(session)
    if not body.confirmed:
        raise HTTPException(status_code=409, detail="Confirm before saving this book.")
    result = db.save_item(session, "library_items", body.book_id, source="agent")
    if result == "missing":
        raise HTTPException(status_code=404, detail="That book is not on the shelf.")
    return {"ok": True}


SITE = db.ROOT.parent / "web" / "dist"


def mount_site() -> None:
    index = SITE / "index.html"
    if not index.is_file():
        return

    @app.get("/", include_in_schema=False)
    def site_home():
        return FileResponse(index)

    @app.get("/{full_path:path}", include_in_schema=False)
    def site_page(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="That page is not on the shelf.")
        root = SITE.resolve()
        target = (SITE / full_path).resolve()
        if root == target or root in target.parents:
            if target.is_file():
                return FileResponse(target)
        return FileResponse(index)


mount_site()
