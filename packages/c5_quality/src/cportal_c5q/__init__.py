"""Universal Quality AI (teammate's C5 extension, origin/main c9d3bfb): zero-shot defect
detection with WinCLIP. Optional engine (A-160): torch, open-clip and anomalib load only when the
engine or service is used, so `cportal_c5q.schemas` stays light."""

from __future__ import annotations

from typing import Any

__all__ = [
    "InspectionRequest",
    "InspectionResponse",
    "QualityInspectionEngine",
    "QualityInspectionService",
]


def __getattr__(name: str) -> Any:
    if name == "QualityInspectionEngine":
        from cportal_c5q.engine import QualityInspectionEngine

        return QualityInspectionEngine
    if name == "QualityInspectionService":
        from cportal_c5q.service import QualityInspectionService

        return QualityInspectionService
    if name in ("InspectionRequest", "InspectionResponse"):
        from cportal_c5q import schemas

        return getattr(schemas, name)
    raise AttributeError(name)
