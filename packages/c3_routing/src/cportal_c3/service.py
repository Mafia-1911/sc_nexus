"""C3 public API (02 §6): Pareto route plans for an origin, destination and deadline."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from cportal_c3 import MODEL_VERSION, disruptions, store
from cportal_c3.network import RoadNet
from cportal_c3.plan import Plan, Planner, Request
from cportal_c3.priors import Priors, load_priors
from cportal_c3.schemas import LegOut, PlanOut, RouteIn, RouteResult

NOTES = [
    "Road speeds and congestion are modelled by road class and hour; live traffic (Mapbox) "
    "adjusts only legs that start in the next few hours.",
    "Rail and barge timetables are synthetic, calibrated to 2025 press reports.",
    "Tariffs cite press sources of mixed dates; dwell times are estimates until C4.",
    "Truck speed level is uncertain (G-2): OpenRouteService drives the same roads 1.64x faster "
    "(Chattogram-Gazipur 3.7 h free flow vs 6.2 h here); not applied until a dated Bangladesh "
    "truck time confirms it (A-075).",
]
_lock = threading.Lock()
_cache: dict[str, Any] = {}


def network(session: Session, priors: Priors | None = None) -> RoadNet:
    """The road graph, rebuilt only when `road_edge` changes (one per process)."""
    stamp = store.network_stamp(session)
    with _lock:
        if _cache.get("stamp") != stamp:
            _cache["net"] = store.load_net(session, priors)
            _cache["stamp"] = stamp
        net: RoadNet = _cache["net"]
        return net


LIVE_WINDOW = timedelta(hours=3)


def optimize(
    session: Session,
    body: RouteIn,
    save: bool = True,
    live_factor: float | None = None,
    scenario_id: UUID | None = None,
    scenario: str | None = None,
    now: datetime | None = None,
) -> RouteResult:
    """Pareto route plans. `live_factor` (Mapbox live / typical time on the corridor, A-123)
    scales road legs that start within the next `LIVE_WINDOW`; later legs use the hour model.
    Open stoppage events in the scope (real, or `scenario_id`'s world) hold legs (A-148);
    `now` is the scope's clock (a scenario's start), the default departure."""
    priors = load_priors()
    fx = store.fx_rate(session)
    if fx is not None:  # the World Bank's latest annual average replaces the 122 estimate (G-3)
        priors = Priors({**priors.raw, "fx_bdt_per_usd": round(fx[0], 2)})
    for key in (body.origin, body.dest):
        if key not in priors.places:
            raise KeyError(f"unknown place {key!r}; known: {', '.join(priors.places)}")
    if body.origin == body.dest:
        raise ValueError("origin and destination are the same place")
    net = network(session, priors)
    if net.graph.number_of_nodes() == 0:
        raise LookupError("the road network is empty: run `uv run c3 build-graph`")
    depart = (body.depart or now or datetime.now(UTC)).astimezone(UTC)
    depart = depart.replace(second=0, microsecond=0)
    cfg = dict(priors.raw.get("disruptions", {}))
    horizon = timedelta(days=int(cfg.get("horizon_days", 10)))
    blocks = disruptions.load(session, scenario_id, priors.places, cfg, (depart, depart + horizon))
    req = Request(
        origin=body.origin,
        dest=body.dest,
        depart=depart,
        deadline=body.deadline,
        qty_teu=body.qty_teu,
        reefer=body.cargo_profile == "REEFER_2_8C",
        max_transit_h=body.max_transit_h,
        live_factor=live_factor,
        live_until=datetime.now(UTC) + LIVE_WINDOW if live_factor else None,
        blocks=tuple(blocks),
    )
    planner = Planner(net, priors, store.factors(session, priors))
    plans = planner.evaluate(req)[:6]
    sweeps = {p.name: planner.sweep(p, req) for p in plans[:3]}
    result = RouteResult(
        origin=req.origin,
        dest=req.dest,
        depart=req.depart,
        deadline=req.deadline,
        qty_teu=req.qty_teu,
        cargo_profile=body.cargo_profile,
        plans=[_out(p, req, priors, sweeps.get(p.name, [])) for p in plans],
        model_version=MODEL_VERSION,
        scenario=scenario,
        disruptions=[b.out() for b in blocks],
        alternative_origin=disruptions.alternative_origin(req.origin, blocks, cfg),
        notes=[
            *NOTES,
            *([note] if (note := priors.ban_note()) else []),
            f"Exchange rate {float(priors['fx_bdt_per_usd']):.2f} BDT per USD: "
            + (fx[1] if fx else "estimate (no World Bank value loaded)"),
            *(
                [
                    f"Live traffic: road legs in the next {LIVE_WINDOW.seconds // 3600} h take "
                    f"{live_factor:.2f}x the modelled time (Mapbox, live vs typical on the "
                    "Chattogram-Dhaka corridor)"
                ]
                if live_factor
                else []
            ),
        ],
    )
    if save:
        result.request_id = str(store.save(session, req, plans, sweeps, priors, scenario_id))
    return result


def _out(p: Plan, req: Request, priors: Priors, sweep: list[dict[str, Any]]) -> PlanOut:
    p50, p90 = p.quantile(0.5), p.quantile(0.9)
    return PlanOut(
        name=p.name,
        modes=p.modes,
        km=round(p.km, 1),
        time_p50_h=round(p50, 1),
        time_p90_h=round(p90, 1),
        arrival_p50=req.depart + timedelta(hours=p50),
        arrival_p90=req.depart + timedelta(hours=p90),
        on_time_prob=p.on_time_prob,
        cost_bdt=round(p.cost_bdt),
        cost_usd=round(p.cost_bdt / float(priors["fx_bdt_per_usd"])),
        co2e_kg=round(p.co2e_kg, 1),
        co2e_kg_per_teu=round(p.co2e_kg / req.qty_teu, 1),
        pareto_rank=p.pareto_rank,
        explanation=p.explanation,
        legs=[
            LegOut(
                **{k: v for k, v in leg.summary().items() if k not in ("from", "to")},
                origin=leg.origin,
                dest=leg.dest,
                coords=[
                    [round(x, 5), round(y, 5)]
                    for x, y in leg.coords[:: max(1, len(leg.coords) // 400)]
                ],
            )
            for leg in p.legs
        ],
        departures=sweep,
        disruption_delay_p50_h=round(p50 - p.clear_p50, 1) if p.clear_p50 is not None else None,
        holds=p.hold_summary(),
    )
