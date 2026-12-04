import pytest
from fastapi.testclient import TestClient

import app as app_module
import db
from test_catalog import member


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ATRIUM_DB", str(tmp_path / "atrium.db"))
    db.init_db()
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_compare_uses_two_shelf_records(client):
    headers = member(client)
    books = client.get("/api/books", params={"q": "a"}, headers=headers).json()["books"][:2]
    compared = client.post(
        "/api/agent/compare",
        json={"book_ids": [books[0]["id"], books[1]["id"]]},
        headers=headers,
    )
    assert compared.status_code == 200
    titles = {book["title"] for book in compared.json()["books"]}
    assert titles == {books[0]["title"], books[1]["title"]}


def test_recommend_stays_on_the_shelf(client):
    headers = member(client)
    poetry = client.get("/api/books", params={"category": "Poetry"}, headers=headers).json()["books"][0]
    found = client.post("/api/agent/recommend", json={"book_id": poetry["id"]}, headers=headers)
    assert found.status_code == 200
    books = found.json()["books"]
    assert books
    assert all(book["category"] == "Poetry" and book["id"] != poetry["id"] for book in books)


def test_ask_needs_the_model_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    headers = member(client)
    answer = client.post("/api/agent/ask", json={"message": "Find Dracula"}, headers=headers)
    assert answer.status_code == 503


def test_ask_searches_then_opens(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    headers = member(client)
    shelf = client.get("/api/books", params={"q": "Dracula"}, headers=headers).json()["books"][0]
    steps = {"n": 0}

    def fake(_contents, _key):
        steps["n"] += 1
        if steps["n"] == 1:
            return {"text": "", "calls": [{"name": "search_books", "args": {"query": "Dracula"}}]}
        if steps["n"] == 2:
            return {"text": "", "calls": [{"name": "get_book", "args": {"book_id": shelf["id"]}}]}
        return {"text": f"{shelf['title']} is on this shelf.", "calls": []}

    monkeypatch.setattr(app_module.agent, "complete", fake)
    answer = client.post("/api/agent/ask", json={"message": "Tell me about Dracula"}, headers=headers)
    assert answer.status_code == 200
    body = answer.json()
    assert body["reply"] == f"{shelf['title']} is on this shelf."
    assert body["tools"][:2] == ["search_books", "get_book"]
    assert any(book["id"] == shelf["id"] for book in body["books"])


def test_ask_does_not_save_before_confirmation(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    headers = member(client)
    shelf = client.get("/api/books", params={"q": "Frankenstein"}, headers=headers).json()["books"][0]
    steps = {"n": 0}

    def fake(_contents, _key):
        steps["n"] += 1
        if steps["n"] == 1:
            return {"text": "", "calls": [{"name": "search_books", "args": {"query": "Frankenstein"}}]}
        if steps["n"] == 2:
            return {"text": "", "calls": [{"name": "save_to_library", "args": {"book_id": shelf["id"]}}]}
        return {"text": "Save this book to your library?", "calls": []}

    monkeypatch.setattr(app_module.agent, "complete", fake)
    answer = client.post("/api/agent/ask", json={"message": "Save Frankenstein"}, headers=headers)
    assert answer.status_code == 200
    assert answer.json()["pending_save"]["id"] == shelf["id"]
    library = client.get("/api/library", headers=headers).json()["books"]
    assert library == []


def test_librarian_sees_the_shelf_record(client):
    reader = member(client)
    assert client.get("/api/admin/stats", headers=reader).status_code == 403
    librarian = member(client, "librarian@atrium.library")
    record = client.get("/api/admin/stats", headers=librarian)
    assert record.status_code == 200
    assert record.json()["books"] == 200


def test_download_sends_the_cached_book(client, tmp_path, monkeypatch):
    monkeypatch.setattr(db, "ROOT", tmp_path)
    headers = member(client)
    book = client.get("/api/books", headers=headers).json()["books"][0]
    folder = tmp_path / "texts"
    folder.mkdir()
    (folder / f"{book['gutenberg_id']}.txt").write_text("ATRIUM-FULL-TEXT " + ("page " * 80), encoding="utf-8")
    saved = client.get(f"/api/books/{book['id']}/file", headers=headers)
    assert saved.status_code == 200
    assert b"public-domain" in saved.content
    assert b"ATRIUM-FULL-TEXT" in saved.content
