"""/quality/zero-shot: the teammate's Universal Quality AI (WinCLIP zero-shot, origin/main
c9d3bfb), merged as an optional engine (A-160).

The engine (`packages/c5_quality`, module `cportal_c5q`) needs torch, open-clip and anomalib
(~2 GB) and ~1.5 GB of memory, so it is not a dependency of the API: install it with
`make quality-ai-setup`. Without it, or on a small host (`CPORTAL_C5_LIVE=0`), both endpoints
answer 501 and the Quality Lab shows the sample images only. MVTec AD samples: CC BY-NC-SA 4.0.
"""

from __future__ import annotations

import importlib
import io
import os
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from cportal_api.schemas import Envelope, Meta

router = APIRouter(tags=["quality"])
MODEL = "winclip-vit-b-16-plus-240"
SOURCES = ["DS-VIS-01"]


def _engine() -> Any:
    """The service module, or 501 when the optional engine is off or not installed."""
    if os.environ.get("CPORTAL_C5_LIVE", "1") == "0":
        raise HTTPException(
            501, "Zero-shot inspection is off on this host (512 MB); run it locally."
        )
    try:
        return importlib.import_module("cportal_c5q.service")
    except ImportError as exc:
        raise HTTPException(
            501, f"Zero-shot engine not installed ({exc.name}): run `make quality-ai-setup`."
        ) from exc


def _meta(note: str) -> Meta:
    return Meta(
        mode="replay",
        modes={"replay": 1},
        sources=SOURCES,
        as_of=datetime.now(UTC),
        model_version=MODEL,
        note=note,
    )


@router.get("/quality/zero-shot/info", response_model=Envelope[dict[str, Any]])
def info() -> Envelope[dict[str, Any]]:
    """Model, device and categories of the zero-shot engine (501 when it is not available)."""
    service = _engine()
    schemas = importlib.import_module("cportal_c5q.schemas")
    engine = service.QualityInspectionService.get_engine()
    # Keys as in the teammate's /quality/info (origin/main c9d3bfb): their tests read them.
    data = {
        "capability": "C5 Manufacturing Defect Intelligence",
        "model": "WinCLIP (OpenAI ViT-B/16+ / Intel Anomalib)",
        "mode": "Zero-Shot (k_shot=0)",
        "device": str(engine.device),
        "supported_categories": [c.value for c in schemas.SupportedCategory],
        "category_domains": schemas.CATEGORY_DOMAINS,
        "default_thresholds": schemas.DEFAULT_THRESHOLDS,
        "source_dataset": "DS-VIS-01 (MVTec AD, CC BY-NC-SA 4.0: non-commercial)",
    }
    return Envelope(data=data, meta=_meta("zero-shot defect detection metadata"))


@router.post("/quality/zero-shot/inspect", response_model=Envelope[dict[str, Any]])
async def inspect(
    file: UploadFile = File(..., description="Product image (PNG or JPEG)"),  # noqa: B008
    category: str = Form("zipper", description="zipper (garments) or capsule (pharma)"),
    threshold: float | None = Form(None, description="Optional anomaly threshold override"),
) -> Envelope[dict[str, Any]]:
    """Zero-shot anomaly score, verdict and heatmap for one image. Assistive: a person decides."""
    service = _engine()
    schemas = importlib.import_module("cportal_c5q.schemas")
    cat = category.lower().strip()
    if cat not in schemas.DEFAULT_THRESHOLDS:
        supported = list(schemas.DEFAULT_THRESHOLDS)
        raise HTTPException(400, f"Unsupported category {category!r}; supported: {supported}")
    from PIL import Image

    try:
        img = Image.open(io.BytesIO(await file.read())).convert("RGB")
    except Exception as exc:  # PIL raises many types for a bad upload
        raise HTTPException(400, f"Invalid image file: {exc}") from exc
    response, _, _ = await run_in_threadpool(
        service.QualityInspectionService.inspect, img, cat, threshold, True
    )
    data = response.model_dump(mode="json")
    return Envelope(data=data, meta=_meta(f"zero-shot inspection: {cat}"))
