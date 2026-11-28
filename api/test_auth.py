import os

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


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["phase"] == 1


def test_register_login_and_logout(client):
    created = client.post(
        "/api/auth/register",
        json={"name": "New Reader", "email": "new@atrium.library", "password": "Atrium2026"},
    )
    assert created.status_code == 201
    token = created.json()["token"]
    assert created.json()["session"]["download_limit"] == 10

    me = client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "new@atrium.library"

    denied = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert denied.json()["ok"] is True
    assert client.get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401

    signed_in = client.post(
        "/api/auth/login",
        json={"email": "new@atrium.library", "password": "Atrium2026"},
    )
    assert signed_in.status_code == 200
    assert signed_in.json()["session"]["name"] == "New Reader"


def test_register_rejects_short_password_and_duplicate_email(client):
    short = client.post(
        "/api/auth/register",
        json={"name": "New Reader", "email": "short@atrium.library", "password": "tiny"},
    )
    assert short.status_code == 422

    client.post(
        "/api/auth/register",
        json={"name": "Demo Reader", "email": "reader@atrium.library", "password": "Atrium2026"},
    )
    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Other Reader", "email": "reader@atrium.library", "password": "Atrium2026"},
    )
    assert duplicate.status_code == 409


def test_login_rejects_unknown_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "reader@atrium.library", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_guest_session_has_its_own_limit(client):
    opened = client.post("/api/auth/guest")
    assert opened.status_code == 200
    body = opened.json()
    assert body["session"]["kind"] == "guest"
    assert body["session"]["download_limit"] == 5
    assert body["session"]["limit_scope"] == "session"

    token = body["token"]
    summary = client.get("/api/catalog/summary", headers={"Authorization": f"Bearer {token}"})
    assert summary.status_code == 200
    assert summary.json()["target"] == 200
    assert summary.json()["book_count"] == 200

    plan = client.get("/api/agent/plan", headers={"Authorization": f"Bearer {token}"})
    assert plan.status_code == 200
    names = [tool["name"] for tool in plan.json()["tools"]]
    assert names == ["search_books", "get_book", "compare_books", "recommend_books", "save_to_library"]


def test_catalog_requires_a_session(client):
    assert client.get("/api/catalog/summary").status_code == 401
    assert os.environ["ATRIUM_DB"]
