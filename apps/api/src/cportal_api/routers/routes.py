"""/routes (C3 §8): Pareto route plans with P50/P90, on-time probability, cost and CO2e.

Planning runs in the request (C3-AC02: < 5 s on CPU); the road graph is cached per process and
reloaded only when `road_edge` changes.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, time, timedelta
from typing import Any
from uuid import UUID

from cportal_c3 import MODEL_VERSION, service
from cportal_c3.priors import load_priors
from cportal_c3.schemas import RouteIn, RouteResult
from cportal_core.db import session_scope
from cportal_core.models import RouteOption, RouteRequest, Scenario
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from cportal_api.deps import Scope, ScopeDep, SessionDep, meta
from cportal_api.routers import traffic
from cportal_api.schemas import Envelope, Meta

router = APIRouter(tags=["routes"])
log = logging.getLogger(__name__)


def warm() -> None:
    """Load the road graph before the first plan: a cold load is ≈ 4 s of the 5 s budget."""
    try:
        with session_scope() as session:
            service.network(session)
    except Exception as exc:  # an empty or missing graph is reported by /routes/optimize
        log.warning("road graph not warmed: %s", exc)


def _meta(rows: list[Any], scope: Scope | None = None) -> Meta:
    m = meta(rows, scope, model_version=MODEL_VERSION, note="; ".join(service.NOTES))
    m.sources = ["DS-GEO-01", "DS-GEO-05", "c3"]
    return m


@router.get("/routes/places", response_model=Envelope[list[dict[str, Any]]])
def places() -> Envelope[list[dict[str, Any]]]:
    """Origins and destinations the planner knows (ports, ICDs, industrial clusters)."""
    data = [{"key": k, **v} for k, v in load_priors().places.items()]
    return Envelope(data=data, meta=meta([], None, note="config/priors/c3.yaml"))


@router.get("/network/services", response_model=Envelope[list[dict[str, Any]]])
def services(mode: str | None = None) -> Envelope[list[dict[str, Any]]]:
    """Rail and barge services (synthetic timetables calibrated to 2025 press facts)."""
    data = [
        {"key": k, **v}
        for k, v in load_priors()["services"].items()
        if mode is None or v["mode"] == mode
    ]
    return Envelope(data=data, meta=meta([], None, note="synthetic timetables (C3 §11)"))


@router.post("/routes/optimize", response_model=Envelope[RouteResult])
def optimize(body: RouteIn, session: SessionDep, scope: ScopeDep) -> Envelope[RouteResult]:
    """Plans in the scope's world (A-148): real events for real data, a scenario's own events
    (and its clock as the default departure) in a scenario."""
    clock = None
    if scope.scenario_id is not None:
        found = session.get(Scenario, scope.scenario_id)
        start = (found.definition or {}).get("start") if found else None
        if start:
            clock = datetime.combine(datetime.fromisoformat(str(start)).date(), time(0), UTC)
        if clock and body.depart is None and body.deadline is not None:
            # The form's deadline is relative to the viewer's now: keep the same time budget
            # from the scenario's clock.
            body = body.model_copy(update={"deadline": body.deadline + (clock - datetime.now(UTC))})
    try:
        # Live traffic only matters for real departures soon (A-123): no Mapbox call otherwise.
        soon = clock is None and (
            body.depart is None or body.depart <= datetime.now(UTC) + timedelta(hours=3)
        )
        result = service.optimize(
            session,
            body,
            live_factor=traffic.live_factor() if soon else None,
            scenario_id=scope.scenario_id,
            scenario=scope.key,
            now=clock,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(503, str(exc)) from exc
    session.commit()
    rows = session.scalars(
        select(RouteOption).where(RouteOption.request_id == UUID(str(result.request_id)))
    ).all()
    return Envelope(data=result, meta=_meta(list(rows), scope))


@router.get("/routes/{request_id}", response_model=Envelope[dict[str, Any]])
def get_route(request_id: UUID, session: SessionDep) -> Envelope[dict[str, Any]]:
    request = session.get(RouteRequest, request_id)
    if request is None:
        raise HTTPException(404, "route request not found")
    options = session.scalars(
        select(RouteOption)
        .where(RouteOption.request_id == request_id)
        .order_by(RouteOption.pareto_rank, RouteOption.time_p50_h)
    ).all()
    return Envelope(
        data={
            "request_id": str(request.id),
            "constraints": request.constraints,
            "deadline": request.deadline,
            "options": [
                {
                    "legs": o.legs,
                    "time_p50_h": o.time_p50_h,
                    "time_p90_h": o.time_p90_h,
                    "cost_bdt": o.cost_bdt,
                    "co2e_kg": o.co2e_kg,
                    "on_time_prob": o.on_time_prob,
                    "pareto_rank": o.pareto_rank,
                    "explanation": o.explanation,
                }
                for o in options
            ],
        },
        meta=_meta(list(options)),
    )
