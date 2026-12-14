"""Unit and integration tests for Universal Quality AI (C5)."""

from __future__ import annotations

import io
import math
from pathlib import Path

import pytest

# The WinCLIP engine is an optional extra (A-160): skip unless `make quality-ai-setup` ran.
pytest.importorskip("torch")
pytest.importorskip("anomalib")
pytest.importorskip("open_clip")

from cportal_c5q.engine import QualityInspectionEngine
from cportal_c5q.schemas import (
    DEFAULT_THRESHOLDS,
    InspectionResponse,
    InspectionVerdict,
    SupportedCategory,
)
from cportal_c5q.service import QualityInspectionService
from PIL import Image
from starlette.testclient import TestClient

repo_root = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def sample_image() -> Image.Image:
    """Load or generate a real test sample image."""
    img_path = repo_root / "data" / "samples" / "quality" / "zipper_good.png"
    if img_path.exists():
        return Image.open(img_path).convert("RGB")
    # Fallback synthetic texture if sample path is absent
    return Image.new("RGB", (240, 240), color=(128, 128, 128))


def test_quality_schemas() -> None:
    """Verify that schemas and default thresholds are properly structured."""
    assert "zipper" in DEFAULT_THRESHOLDS
    assert "capsule" in DEFAULT_THRESHOLDS
    assert 0.2 < DEFAULT_THRESHOLDS["zipper"] < 0.6
    assert 0.2 < DEFAULT_THRESHOLDS["capsule"] < 0.6
    assert SupportedCategory.ZIPPER.value == "zipper"
    assert SupportedCategory.CAPSULE.value == "capsule"


def test_quality_engine_initialization() -> None:
    """Verify that the QualityInspectionEngine initializes on a valid device."""
    engine = QualityInspectionEngine()
    assert str(engine.device) in ("cpu", "cuda")
    assert engine.input_size == (240, 240)


def test_quality_service_inference(sample_image: Image.Image) -> None:
    """Verify that the service executes zero-shot inference and returns valid metrics."""
    resp, anomaly_map, overlay = QualityInspectionService.inspect(
        image=sample_image,
        category="zipper",
        threshold=0.415,
        include_base64_heatmap=True,
    )

    assert isinstance(resp, InspectionResponse)
    assert resp.category == "zipper"
    assert math.isfinite(resp.anomaly_score)
    assert resp.verdict in (InspectionVerdict.NOMINAL, InspectionVerdict.POSSIBLE_ANOMALY)
    assert anomaly_map.ndim == 2
    assert overlay.ndim == 3 and overlay.shape[2] == 3
    assert resp.heatmap_base64 is not None
    assert len(resp.heatmap_base64) > 100


def test_quality_api_info_endpoint() -> None:
    """Verify that GET /api/v1/quality/zero-shot/info returns metadata and categories."""
    from cportal_api.main import app

    client = TestClient(app)
    res = client.get("/api/v1/quality/zero-shot/info")
    assert res.status_code == 200
    body = res.json()
    assert "data" in body
    assert "meta" in body
    assert body["data"]["model"] == "WinCLIP (OpenAI ViT-B/16+ / Intel Anomalib)"
    assert "zipper" in body["data"]["supported_categories"]
    assert "capsule" in body["data"]["supported_categories"]


def test_quality_api_inspect_endpoint(sample_image: Image.Image) -> None:
    """POST /api/v1/quality/zero-shot/inspect accepts a multipart image and returns a verdict."""
    from cportal_api.main import app

    client = TestClient(app)

    buf = io.BytesIO()
    sample_image.save(buf, format="PNG")
    buf.seek(0)

    res = client.post(
        "/api/v1/quality/zero-shot/inspect",
        files={"file": ("test.png", buf, "image/png")},
        data={"category": "zipper", "threshold": "0.415"},
    )

    assert res.status_code == 200
    body = res.json()
    assert "data" in body
    data = body["data"]
    assert data["category"] == "zipper"
    assert "anomaly_score" in data
    assert math.isfinite(data["anomaly_score"])
    assert "verdict" in data
    assert "heatmap_base64" in data
    assert data["heatmap_base64"] is not None
