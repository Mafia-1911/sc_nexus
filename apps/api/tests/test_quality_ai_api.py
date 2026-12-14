"""A-160: the zero-shot inspector (teammate's WinCLIP engine) is optional; without it, 501."""

from __future__ import annotations

import importlib
import subprocess
import sys
from types import ModuleType

import pytest
from cportal_api.main import create_app
from cportal_api.routers import quality_ai
from fastapi.testclient import TestClient

PNG = b"\x89PNG\r\n\x1a\n"


def _calls(c: TestClient) -> list[tuple[int, str]]:
    info = c.get("/api/v1/quality/zero-shot/info")
    inspect = c.post(
        "/api/v1/quality/zero-shot/inspect",
        files={"file": ("x.png", PNG, "image/png")},
        data={"category": "zipper"},
    )
    return [(r.status_code, r.json()["detail"]) for r in (info, inspect)]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("API_TOKEN", raising=False)
    return TestClient(create_app())


def test_off_on_small_hosts(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CPORTAL_C5_LIVE", "0")
    for status, detail in _calls(client):
        assert status == 501 and "off on this host" in detail


def test_engine_not_installed(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CPORTAL_C5_LIVE", raising=False)
    real = importlib.import_module

    def fake(name: str, package: str | None = None) -> ModuleType:
        if name.startswith("cportal_c5q"):
            raise ModuleNotFoundError("No module named 'torch'", name="torch")
        return real(name, package)

    monkeypatch.setattr(quality_ai.importlib, "import_module", fake)
    for status, detail in _calls(client):
        assert status == 501
        assert "not installed (torch)" in detail and "make quality-ai-setup" in detail


def test_the_api_never_imports_the_engine() -> None:
    """Importing the API must not load torch, even with the extra installed (512 MB on Render)."""
    code = (
        "import sys, cportal_api.main;"
        "sys.exit('torch' in sys.modules or 'cportal_c5q' in sys.modules)"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
