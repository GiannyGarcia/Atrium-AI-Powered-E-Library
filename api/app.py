from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db

AGENT_PLAN = {
    "status": "planned",
    "phase": 2,
    "embedded": True,
    "model": "Gemini",
    "host": "backend-only",
    "rule": "The agent searches the real catalog, then calls a second tool before it answers. It asks the reader to confirm before saving a book.",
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


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Atrium API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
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
        "status": "The shared catalog is ready. Phase 2 loads 200 public-domain books.",
    }


@app.get("/api/agent/plan")
def agent_plan(authorization: str | None = Header(default=None)):
    require_session(authorization)
    return AGENT_PLAN
