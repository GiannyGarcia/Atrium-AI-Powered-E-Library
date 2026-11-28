import pytest
from fastapi.testclient import TestClient

import app as app_module
import db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ATRIUM_DB", str(tmp_path / "atrium.db"))
    db.init_db()
    with TestClient(app_module.app) as test_client:
        yield test_client


def member(client, email="reader@atrium.library"):
    response = client.post("/api/auth/login", json={"email": email, "password": "Atrium2026"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_search_and_open_a_book(client):
    headers = member(client)
    found = client.get("/api/books", params={"q": "Alice"}, headers=headers)
    assert found.status_code == 200
    books = found.json()["books"]
    assert books
    assert any("Alice" in book["title"] for book in books)
    detail = client.get(f"/api/books/{books[0]['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["author"]


def test_category_filter_keeps_one_kind(client):
    headers = member(client)
    found = client.get("/api/books", params={"category": "Poetry"}, headers=headers)
    assert found.status_code == 200
    books = found.json()["books"]
    assert books
    assert {book["category"] for book in books} == {"Poetry"}


def test_guest_download_stops_at_five(client):
    opened = client.post("/api/auth/guest")
    headers = {"Authorization": f"Bearer {opened.json()['token']}"}
    book_id = client.get("/api/books", headers=headers).json()["books"][0]["id"]
    for _ in range(5):
        saved = client.get(f"/api/books/{book_id}/file", headers=headers)
        assert saved.status_code == 200
        assert saved.content.startswith(b"")
        assert b"public-domain" in saved.content
    blocked = client.get(f"/api/books/{book_id}/file", headers=headers)
    assert blocked.status_code == 403
    me = client.get("/api/me", headers=headers)
    assert me.json()["downloads_remaining"] == 0


def test_guest_cannot_save_a_book(client):
    opened = client.post("/api/auth/guest")
    headers = {"Authorization": f"Bearer {opened.json()['token']}"}
    book_id = client.get("/api/books", headers=headers).json()["books"][0]["id"]
    saved = client.post("/api/library", json={"book_id": book_id}, headers=headers)
    assert saved.status_code == 403


def test_member_can_save_and_favorite(client):
    headers = member(client)
    book_id = client.get("/api/books", params={"q": "Frankenstein"}, headers=headers).json()["books"][0]["id"]
    assert client.post("/api/library", json={"book_id": book_id}, headers=headers).status_code == 200
    assert client.post("/api/favorites", json={"book_id": book_id}, headers=headers).status_code == 200
    library = client.get("/api/library", headers=headers).json()["books"]
    favorites = client.get("/api/favorites", headers=headers).json()["books"]
    assert library[0]["id"] == book_id
    assert favorites[0]["id"] == book_id


def test_assistant_asks_before_saving(client):
    headers = member(client)
    book_id = client.get("/api/books", params={"q": "Dracula"}, headers=headers).json()["books"][0]["id"]
    refused = client.post("/api/agent/save", json={"book_id": book_id, "confirmed": False}, headers=headers)
    assert refused.status_code == 409
    opened = client.post("/api/agent/book", json={"book_id": book_id}, headers=headers)
    assert opened.status_code == 200
    saved = client.post("/api/agent/save", json={"book_id": book_id, "confirmed": True}, headers=headers)
    assert saved.status_code == 200


def test_only_the_librarian_can_add_a_book(client):
    reader = member(client)
    refused = client.post(
        "/api/admin/books",
        json={"title": "A New Story", "author": "A Reader", "category": "Novel"},
        headers=reader,
    )
    assert refused.status_code == 403
    librarian = member(client, "librarian@atrium.library")
    created = client.post(
        "/api/admin/books",
        json={"title": "A New Story", "author": "A Reader", "category": "Essay", "description": "Added from the desk."},
        headers=librarian,
    )
    assert created.status_code == 201
    assert created.json()["title"] == "A New Story"
