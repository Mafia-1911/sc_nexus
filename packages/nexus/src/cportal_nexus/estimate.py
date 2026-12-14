"""Shipment estimate (feedback 2026-12-15, A-159): door ETA for an import the user describes.

Real data has no order book, so the Shipments page had nothing to show. A user names the ship
(one of Chattogram's ships now, with its berth estimate) or types its ETA, picks the destination,
the box count and the due date. Legs: the sea arrival at the gateway, then C3's fastest inland
plan from the gateway, leaving after the yard-and-customs dwell prior. `door_eta.simulate` runs
the same Monte Carlo as the tracker: the ship's berth window (or C4's recent port stays when only
an ETA is known), the dwell prior and lognormal leg noise. Open stoppages are counted once, by
C3's plan (A-148), and named in the notes. Nothing is stored: C3 runs with `save=False`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from cportal_c3 import service as c3
from cportal_c3.schemas import RouteIn
from sqlalchemy.orm import Session

from cportal_nexus import tracker
from cportal_nexus.door_eta import Leg, due_time, simulate


@dataclass(frozen=True)
class EstimateIn:
    dest: str
    qty_teu: int = 1
    reefer: bool = False
    due: date | None = None
    berth_p50: datetime | None = None  # the ship's berth estimate (P50), from the ships list
    berth_p90: datetime | None = None
    eta: datetime | None = None  # or only the ship's arrival at the outer anchorage
    ship: str | None = None


def _berth_window(p50: datetime, p90: datetime | None) -> list[dict[str, float]]:
    """One 'vessel stay' row whose deviation from its median has the ship's own P50→P90 spread
    (simulate subtracts the pool median, so only the spread matters)."""
    spread = max(((p90 or p50) - p50).total_seconds() / 3600.0, 0.0)
    m = max(spread, 1.0)
    return [{"p10": m * m / (m + spread), "p50": m, "p90": m + spread}]


def estimate(session: Session, body: EstimateIn, now: datetime | None = None) -> dict[str, Any]:
    now = (now or datetime.now(UTC)).astimezone(UTC)
    pri = tracker.priors()
    gateway = pri.gateway
    notes: list[str] = []
    if body.berth_p50 is not None:
        arrive = max(body.berth_p50, now)
        stay_q = _berth_window(body.berth_p50, body.berth_p90)
        basis = "the ship's berth estimate (P50–P90)"
    elif body.eta is not None:
        pool, _ = tracker.vessel_pool(session, gateway, int(tracker.config()["vessel_window_days"]))
        if not pool:
            raise LookupError(
                "no C4 port-stay predictions to estimate the wait; pick a listed ship"
            )
        ranked = sorted(q["p50"] for q in pool)
        median_stay = ranked[len(ranked) // 2]
        arrive = max(body.eta, now) + timedelta(hours=median_stay)
        stay_q = pool
        basis = (
            f"the ETA plus C4's median port stay ({median_stay:.0f} h, last 60 days of predictions)"
        )
    else:
        raise ValueError("give the ship's berth estimate or its ETA")
    cd50, cd90 = pri.container_dwell_h
    release = arrive + timedelta(hours=cd50)
    plans = c3.optimize(
        session,
        RouteIn(
            origin=gateway,
            dest=body.dest,
            depart=release,
            qty_teu=body.qty_teu,
            cargo_profile="REEFER_2_8C" if body.reefer else "DRY_CONTAINER",
        ),
        save=False,
    ).plans
    if not plans:
        raise LookupError(f"no inland plan from {gateway} to {body.dest}")
    plan = min(plans, key=lambda p: p.time_p50_h)
    mode = (
        plan.modes[0] if len(plan.modes) == 1 else "road" if "road" in plan.modes else plan.modes[0]
    )
    legs = [
        Leg(1, "sea", None, gateway, arrive - timedelta(hours=1), arrive),
        Leg(2, mode, gateway, body.dest, release, release + timedelta(hours=plan.time_p50_h)),
    ]
    due = due_time(body.due)
    out = simulate(legs, now, due, pri, stay_q, (), seed=7)  # stoppages: inside C3's plan time
    if body.berth_p50 is None:
        notes.append("Only the ETA is known: the port wait is C4's recent spread for Chattogram.")
    if plan.disruption_delay_p50_h:
        names = "; ".join(str(h.get("label")) for h in plan.holds[:3])
        notes.append(
            f"Open stoppage events add about {plan.disruption_delay_p50_h:.0f} h (P50) to the "
            f"inland leg: {names or 'see the Route Planner'}."
        )
    notes.append(
        f"Yard and customs dwell {cd50:.0f} h (P90 {cd90:.0f} h) is an estimate "
        "(config/priors/nexus.yaml), not a measured Chattogram figure."
    )
    return {
        "ship": body.ship,
        "dest": body.dest,
        "basis": basis,
        "berth_p50": arrive,
        "release_p50": release,
        "inland": {
            "plan": plan.name,
            "modes": plan.modes,
            "km": plan.km,
            "time_p50_h": plan.time_p50_h,
            "time_p90_h": plan.time_p90_h,
            "cost_usd": plan.cost_usd,
            "co2e_kg": plan.co2e_kg,
            "disruption_delay_p50_h": plan.disruption_delay_p50_h,
        },
        "door_p10": out.p10,
        "door_p50": out.p50,
        "door_p90": out.p90,
        "on_time_prob": out.on_time_prob,
        "due": body.due,
        "drivers": [{"label": k, "hours": v} for k, v in out.drivers],
        "samples": out.n,
        "notes": notes,
    }
