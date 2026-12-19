"""A-120: with API_TOKEN set, every route but `/` and /health needs the bearer token."""

from __future__ import annotations

import pytest
from cportal_api.main import create_app
from fastapi.testclient import TestClient


def test_api_token_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_TOKEN", "s3cret-token")
    c = TestClient(create_app())
    assert c.get("/health").status_code == 200
    assert c.get("/api/v1/meta").status_code == 401
    bad = c.get("/api/v1/meta", headers={"Authorization": "Bearer nope"})
    assert bad.status_code == 401 and bad.json()["title"] == "Unauthorized"
    ok = c.get("/api/v1/meta", headers={"Authorization": "Bearer s3cret-token"})
    assert ok.status_code == 200


def test_public_root_only_exact_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """`/` (landing JSON) is public too, but only as an exact path: docs and data stay gated."""
    monkeypatch.setenv("API_TOKEN", "s3cret-token")
    c = TestClient(create_app())
    root = c.get("/")
    assert root.status_code == 200
    assert set(root.json()) == {"name", "status", "version", "health", "docs", "api"}
    assert "s3cret-token" not in root.text
    for path in ("/docs", "/openapi.json", "/api/v1/meta", "/healthz"):
        assert c.get(path).status_code == 401, path


def test_read_only_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """A-163: API_READ_TOKEN opens GET and HEAD, and is refused (403) on any write."""
    monkeypatch.setenv("API_TOKEN", "s3cret-token")
    monkeypatch.setenv("API_READ_TOKEN", "read-only-token")
    c = TestClient(create_app())
    read = {"Authorization": "Bearer read-only-token"}
    assert c.get("/api/v1/meta", headers=read).status_code == 200
    assert c.head("/api/v1/meta", headers=read).status_code != 401
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        write = c.request(method, "/api/v1/meta", headers=read)
        assert write.status_code == 403 and write.json()["title"] == "Forbidden", method
    # the full token passes the gate, so routing answers (405: /meta takes no POST)
    full = c.post("/api/v1/meta", headers={"Authorization": "Bearer s3cret-token"})
    assert full.status_code == 405
    assert c.get("/api/v1/meta", headers={"Authorization": "Bearer read-only"}).status_code == 401


def test_read_token_alone_opens_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without API_TOKEN the API is open locally; API_READ_TOKEN alone never turns the gate on."""
    monkeypatch.delenv("API_TOKEN", raising=False)
    monkeypatch.setenv("API_READ_TOKEN", "read-only-token")
    c = TestClient(create_app())
    assert c.get("/api/v1/meta").status_code == 200
