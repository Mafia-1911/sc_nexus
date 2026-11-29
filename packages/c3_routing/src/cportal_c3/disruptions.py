"""Disruption-aware planning (G-1, C3-AC05, A-148): open C2 events that stop cargo at a place.

An event whose type stops cargo (capacity <= 20 % in `config/priors/disruptions.yaml`, the same
rule the Nexus door ETA uses) holds the legs that start at one of its LOCODEs while it lasts:
a gate or ICD stay that overlaps it is extended by the overlap, and a road, rail or barge leg
that would leave during it waits for the end. Which modes an event type stops is set in
`config/priors/c3.yaml` (`disruptions.modes`): a strike stops trucks, not trains. Each Monte
Carlo sample draws whether the event happens (its fused confidence, else the news confidence)
and when it ends (the event's end, else its duration P50/P90, else the type's prior).

Scope (A-111): real plans read only real events; a scenario's plans only that scenario's events.
"""

from __future__ import annotations

import math
import random
import zlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cache
from typing import Any
from uuid import UUID

import yaml
from cportal_core.models import DisruptionEvent, Prediction
from cportal_core.paths import config_dir
from sqlalchemy import false, select
from sqlalchemy.orm import Session

ALL_MODES = ("transfer", "road", "rail", "barge")
Z90 = 1.2816


@dataclass(frozen=True)
class Block:
    label: str
    place: str  # C3 place key (a LOCODE such as BDCGP)
    type: str
    start: datetime
    p50_h: float
    p90_h: float
    prob: float
    modes: tuple[str, ...] = ALL_MODES
    event_id: str | None = None
    end: datetime | None = None  # a stated end replaces the duration draw

    def draws(self, n: int, seed: int) -> tuple[list[bool], list[datetime]]:
        """Per-sample (happens, end). Own random stream per event, so plans with and without it
        share every other draw (common random numbers)."""
        rng = random.Random(zlib.crc32(f"{seed}|{self.label}|{self.place}".encode()))
        sigma = max(1e-6, math.log(max(self.p90_h, self.p50_h * 1.0001) / self.p50_h) / Z90)
        on, ends = [], []
        for _ in range(n):
            on.append(rng.random() < self.prob)
            if self.end is not None:
                ends.append(self.end)
            else:
                ends.append(
                    self.start + timedelta(hours=self.p50_h * math.exp(rng.gauss(0, sigma)))
                )
        return on, ends

    def out(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "place": self.place,
            "type": self.type,
            "start": self.start.isoformat(),
            "end": self.end.isoformat() if self.end else None,
            "p50_h": self.p50_h,
            "p90_h": self.p90_h,
            "prob": round(self.prob, 3),
            "modes": list(self.modes),
            "event_id": self.event_id,
        }


@cache
def _types() -> dict[str, dict[str, Any]]:
    raw: dict[str, Any] = yaml.safe_load((config_dir() / "priors/disruptions.yaml").read_text())
    return dict(raw["types"])


def stoppage_types(max_capacity_pct: int = 20) -> frozenset[str]:
    return frozenset(k for k, v in _types().items() if int(v["capacity_pct"]) <= max_capacity_pct)


def modes_for(event_type: str, cfg: dict[str, Any]) -> tuple[str, ...]:
    table = cfg.get("modes", {})
    return tuple(table.get(event_type, table.get("default", ALL_MODES)))


def load(
    session: Session,
    scenario_id: UUID | None,
    places: dict[str, Any],
    cfg: dict[str, Any],
    window: tuple[datetime, datetime],
) -> list[Block]:
    """Blocks at the planner's places from open stoppage events that overlap `window`."""
    q = select(DisruptionEvent).where(
        DisruptionEvent.type.in_(stoppage_types(int(cfg.get("max_capacity_pct", 20)))),
        DisruptionEvent.status.notin_(("resolved", "retracted")),
        DisruptionEvent.start_est.is_not(None),
        DisruptionEvent.start_est < window[1],
        DisruptionEvent.is_synthetic == false()
        if scenario_id is None
        else DisruptionEvent.scenario_id == scenario_id,
    )
    fused = dict(
        session.execute(
            select(Prediction.target_id, Prediction.value).where(
                Prediction.capability == "nexus",
                Prediction.target_type == "event_confidence",
                Prediction.scenario_id.is_(None)
                if scenario_id is None
                else Prediction.scenario_id == scenario_id,
            )
        ).all()
    )
    out: list[Block] = []
    for e in session.scalars(q):
        if e.start_est is None:
            continue
        prior = _types()[e.type]
        p50 = float(e.duration_p50_h or prior["p50_h"])
        p90 = float(e.duration_p90_h or prior["p90_h"])
        end = e.end_est
        latest = end or e.start_est + timedelta(hours=p90 * 2)
        if latest <= window[0]:
            continue  # over before the cargo leaves
        conf = fused.get(e.id)
        prob = float(conf if conf is not None else (e.confidence or 1.0))
        for code in e.locodes or []:
            if code in places:
                out.append(Block(e.title, code, e.type, e.start_est, p50, p90, prob,
                                 modes_for(e.type, cfg), str(e.id), end))  # fmt: skip
    return out


def alternative_origin(origin: str, blocks: list[Block], cfg: dict[str, Any]) -> str | None:
    """The other gateway to compare when the origin port itself is stopped (vessel diversion is
    not modelled: the planner only starts the comparison plan at that port's gate)."""
    alt = cfg.get("alternative_ports", {}).get(origin)
    if alt and any(b.place == origin for b in blocks) and not any(b.place == alt for b in blocks):
        return str(alt)
    return None
