import os

import httpx

import db

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

TOOLS = [
    {
        "name": "search_books",
        "description": "Find books on the Atrium shelf by title, author, or category.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Title or author words. Empty lists a few books."},
                "category": {"type": "string", "description": "Exact category, or empty."},
            },
        },
    },
    {
        "name": "get_book",
        "description": "Open one catalog record by its id, including a short passage when the text is on disk.",
        "parameters": {
            "type": "object",
            "properties": {"book_id": {"type": "integer"}},
            "required": ["book_id"],
        },
    },
    {
        "name": "compare_books",
        "description": "Place two or three shelf records side by side.",
        "parameters": {
            "type": "object",
            "properties": {"book_ids": {"type": "array", "items": {"type": "integer"}}},
            "required": ["book_ids"],
        },
    },
    {
        "name": "recommend_books",
        "description": "Suggest other books that are already on the shelf.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "book_id": {"type": "integer", "description": "Start from this book and stay near it."},
            },
        },
    },
    {
        "name": "save_to_library",
        "description": "Ask to save one book. This does not save it. The reader must confirm first.",
        "parameters": {
            "type": "object",
            "properties": {"book_id": {"type": "integer"}},
            "required": ["book_id"],
        },
    },
]

SYSTEM = (
    "You are the assistant inside Atrium. Atrium is one shelf of public-domain books. "
    "Answer only from tool results. Do not name a book the tools did not return. "
    "For a question about books, call search_books first, then get_book, compare_books, or recommend_books, "
    "so the answer rests on at least two shelf calls. "
    "If the reader wants a book kept, call save_to_library and ask them to confirm. Do not say it was saved. "
    "Keep the reply to a short paragraph."
)


class ModelMissing(Exception):
    pass


class ModelFailed(Exception):
    pass


def brief(book: dict | None) -> dict | None:
    if not book:
        return None
    return {
        "id": book["id"],
        "title": book["title"],
        "author": book["author"],
        "category": book["category"],
        "published_year": book.get("published_year"),
        "description": book.get("description") or "",
    }


def whole(value) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value).strip()
    return int(text) if text.isdigit() else None


def run_tool(name: str, args: dict) -> tuple[dict, list[dict]]:
    if name == "search_books":
        found = db.search_books(str(args.get("query") or ""), str(args.get("category") or ""), limit=6)
        books = [item for item in (brief(book) for book in found) if item]
        return {"books": books}, books
    if name == "get_book":
        book = db.get_book(whole(args.get("book_id")) or 0)
        item = brief(book)
        if item is None:
            return {"error": "That book is not on the shelf."}, []
        excerpt = db.book_excerpt(book)
        if excerpt:
            item = {**item, "excerpt": excerpt}
        return {"book": item}, [item]
    if name == "compare_books":
        raw_ids = args.get("book_ids") or []
        if not isinstance(raw_ids, list):
            raw_ids = [raw_ids]
        books = []
        for raw in raw_ids[:3]:
            item = brief(db.get_book(whole(raw) or 0))
            if item:
                books.append(item)
        if len(books) < 2:
            return {"error": "Two books on the shelf are required."}, books
        return {"books": books}, books
    if name == "recommend_books":
        source = db.get_book(whole(args.get("book_id")) or 0)
        query = str(args.get("query") or "")
        category = source["category"] if source and not query else ""
        found = db.search_books(query, category, limit=6)
        books = []
        for book in found:
            item = brief(book)
            if item and (source is None or item["id"] != source["id"]):
                books.append(item)
        return {"books": books[:4]}, books[:4]
    return {"error": "Unknown tool."}, []


def complete(contents: list[dict], key: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM}]},
        "contents": contents,
        "tools": [{"function_declarations": TOOLS}],
    }
    try:
        response = httpx.post(url, params={"key": key}, json=payload, timeout=30)
    except httpx.HTTPError as exc:
        raise ModelFailed("The assistant could not reach Gemini.") from exc
    if response.status_code >= 400:
        raise ModelFailed("Gemini did not answer.")
    data = response.json()
    parts = (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    text = " ".join(part.get("text", "") for part in parts if part.get("text")).strip()
    calls = []
    for part in parts:
        call = part.get("functionCall")
        if call and call.get("name"):
            calls.append({"name": call["name"], "args": call.get("args") or {}})
    return {"text": text, "calls": calls}


def ask(message: str, history: list[dict], member: bool) -> dict:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise ModelMissing()
    message = message.strip()[:800]
    if not message:
        raise ValueError("empty")

    contents = []
    for turn in history[-8:]:
        text = str(turn.get("text") or "").strip()[:800]
        if not text:
            continue
        role = "model" if turn.get("role") == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    tools_used = []
    books = []
    pending = None
    nudged = False
    reply = ""

    for _ in range(5):
        result = complete(contents, key)
        if not result["calls"]:
            reply = result["text"]
            if len([name for name in tools_used if name != "save_to_library"]) < 2 and not nudged:
                nudged = True
                contents.append({"role": "model", "parts": [{"text": reply or "I should check the shelf."}]})
                contents.append({
                    "role": "user",
                    "parts": [{
                        "text": "Check the shelf before you answer. Search, then open, compare, or recommend. Use only those records.",
                    }],
                })
                continue
            break

        call_parts = []
        response_parts = []
        for call in result["calls"]:
            name = call["name"]
            args = call["args"] if isinstance(call["args"], dict) else {}
            tools_used.append(name)
            if name == "save_to_library":
                book = brief(db.get_book(whole(args.get("book_id")) or 0))
                if not member:
                    payload = {"status": "refused", "detail": "A guest cannot save a book."}
                elif book is None:
                    payload = {"status": "missing", "detail": "That book is not on the shelf."}
                else:
                    pending = book
                    payload = {"status": "waiting", "detail": "The reader has not confirmed. Ask before saving."}
            else:
                payload, found = run_tool(name, args)
                books.extend(found)
            call_parts.append({"functionCall": {"name": name, "args": args}})
            response_parts.append({"functionResponse": {"name": name, "response": payload}})

        contents.append({"role": "model", "parts": call_parts})
        contents.append({"role": "user", "parts": response_parts})
        if pending:
            follow = complete(contents, key)
            reply = follow["text"] or f"Save {pending['title']} to your library?"
            break

    seen = set()
    unique = []
    for book in books:
        if book["id"] in seen:
            continue
        seen.add(book["id"])
        unique.append({field: book.get(field, "") for field in ("id", "title", "author", "category", "description")})

    if not reply:
        if unique:
            reply = "I checked the shelf. " + "; ".join(f"{book['title']} by {book['author']}" for book in unique[:4]) + "."
        else:
            reply = "I could not find a matching book on this shelf."
    return {"reply": reply, "books": unique, "tools": tools_used, "pending_save": pending}
