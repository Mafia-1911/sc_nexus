"""Shipment carbon statement (F-5, A-153): CO2e per transport leg, in the shape ISO 14083 uses.

Each leg: distance × cargo mass × the DESNZ 2026 freight factor for its mode (DS-GEO-05,
tank-to-wheel). The distance comes from, in order: a stored lane for the same ports and mode
(DS-PORT-08 sea lanes, or the world's lanes), a searoute sea route between the two ports
(DS-PORT-08 method, Eurostat MARNET), or the straight line × a circuity estimate. Mass is the
TEU count × a cargo estimate. Port handling, yards and well-to-tank fuel emissions are not
included, and the statement says so: it is an estimate, not a verified ISO 14083 declaration.
"""

from __future__ import annotations

import math
import time
from functools import cache, lru_cache
from typing import Any
from uuid import UUID

import searoute
import yaml
from cportal_core.models import EmissionFactor, Lane, Location, Shipment, ShipmentLeg
from cportal_core.paths import repo_root
from geoalchemy2.shape import to_shape
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session


class CarbonFactorOut(BaseModel):
    id: str
    label: str
    value: float
    unit: str
    year: int
    scope: str
    source: str
    note: str | None = None


class CarbonLegOut(BaseModel):
    seq: int
    mode: str
    from_name: str
    to_name: str
    from_locode: str | None
    to_locode: str | None
    km: float
    distance_basis: str
    distance_estimate: bool
    tonnes: float
    tkm: float
    factor: CarbonFactorOut
    co2e_kg: float


class CarbonOut(BaseModel):
    shipment_id: UUID
    reference: str
    cargo_profile: str
    teu: float
    teu_basis: str
    tonnes: float
    legs: list[CarbonLegOut]
    co2e_kg: float
    tkm: float
    g_per_tkm: float
    kg_per_teu: float
    by_mode: dict[str, float]
    method: str
    excluded: list[str]
    sources: list[str]


@cache
def config() -> dict[str, Any]:
    raw: dict[str, Any] = yaml.safe_load((repo_root() / "config/priors/nexus.yaml").read_text())
    return dict(raw["carbon"])


_FACTORS: tuple[float, dict[str, CarbonFactorOut]] | None = None
FACTOR_TTL_S = 3600.0  # DESNZ rows change once a year; one read per process per hour


def factors(session: Session) -> dict[str, CarbonFactorOut]:
    """The DESNZ row each mode uses (latest year), cited by id: one query, cached for an hour
    (each round trip to the hosted database costs ~0.2 s)."""
    global _FACTORS
    if _FACTORS is not None and time.monotonic() - _FACTORS[0] < FACTOR_TTL_S:
        return _FACTORS[1]
    specs = config()["factors"]
    rows = session.scalars(
        select(EmissionFactor)
        .where(
            EmissionFactor.vehicle_class.in_({s["vehicle_class"] for s in specs.values()}),
            EmissionFactor.unit == "tonne.km",
        )
        .order_by(EmissionFactor.year.desc())
    ).all()
    out: dict[str, CarbonFactorOut] = {}
    for key, spec in specs.items():
        row = next(
            (
                r
                for r in rows
                if r.vehicle_class == spec["vehicle_class"]
                and (not spec.get("fuel") or r.fuel == spec["fuel"])
            ),
            None,
        )
        if row is None:
            continue
        out[key] = CarbonFactorOut(
            id=str(row.id),
            label=f"{row.vehicle_class}{' · ' + row.fuel if row.fuel else ''}",
            value=row.value,
            unit=f"{row.ghg_unit} per tonne-km",
            year=row.year,
            scope=row.scope,
            source=row.source_id,
            note=spec.get("note"),
        )
    if out:
        _FACTORS = (time.monotonic(), out)
    return out


def geodesic_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    (lon1, lat1), (lon2, lat2) = (map(math.radians, p) for p in (a, b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


@lru_cache(maxsize=1024)
def sea_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Sea-route length on Eurostat's MARNET network (searoute, offline; ≈ 0.1 s at first)."""
    route = searoute.searoute(list(a), list(b), units="km")
    return float(route.properties["length"])


def factor_key(mode: str, cargo_profile: str, countries: tuple[str | None, str | None]) -> str:
    if mode == "road" and cargo_profile.startswith("reefer"):
        return "reefer"
    if mode == "sea":
        feeder = set(config().get("feeder_countries", []))
        return "feeder" if any(c in feeder for c in countries) else "sea"
    return mode


def _distance(
    leg: ShipmentLeg, lane: Lane | None, a: Location, b: Location
) -> tuple[float, str, bool]:
    if lane is not None and lane.distance_km:
        basis = (
            "stored lane, synthetic world (estimate)"
            if lane.is_synthetic
            else f"stored sea lane ({lane.source_id})"
        )
        return float(lane.distance_km), basis, bool(lane.is_synthetic)
    pa, pb = to_shape(a.geom).coords[0], to_shape(b.geom).coords[0]
    xa, xb = (float(pa[0]), float(pa[1])), (float(pb[0]), float(pb[1]))
    if leg.mode == "sea":
        return sea_km(xa, xb), "sea route on Eurostat MARNET (searoute, DS-PORT-08)", False
    k = float(config()["circuity"].get(leg.mode, 1.3))
    return geodesic_km(xa, xb) * k, f"straight line × {k} (estimate)", True


def statement(session: Session, shipment: Shipment) -> CarbonOut | None:
    cfg = config()
    rows = session.scalars(
        select(ShipmentLeg).where(ShipmentLeg.shipment_id == shipment.id).order_by(ShipmentLeg.seq)
    ).all()
    if not rows:
        return None
    ids = {r.from_location_id for r in rows} | {r.to_location_id for r in rows}
    places = {p.id: p for p in session.scalars(select(Location).where(Location.id.in_(ids)))}
    lanes: dict[tuple[Any, Any, str], Lane] = {}
    for lane in session.scalars(
        select(Lane).where(Lane.origin_location_id.in_(ids), Lane.dest_location_id.in_(ids))
    ):
        lanes.setdefault((lane.origin_location_id, lane.dest_location_id, lane.mode), lane)
    fac = factors(session)
    containers = len(shipment.containers or [])
    teu = float(containers or cfg["teu_when_unknown"])
    teu_basis = (
        f"{containers} containers listed"
        if containers
        else f"no container list: {teu:g} TEU assumed (estimate)"
    )
    tonnes = teu * float(cfg["cargo_t_per_teu"])
    legs: list[CarbonLegOut] = []
    for r in rows:
        a, b = places.get(r.from_location_id), places.get(r.to_location_id)
        if a is None or b is None or a.geom is None or b.geom is None:
            continue
        key = factor_key(r.mode, str(shipment.cargo_profile), (a.country_iso2, b.country_iso2))
        f = fac.get(key)
        if f is None:
            continue
        stored = lanes.get((r.from_location_id, r.to_location_id, r.mode))
        km, basis, estimate = _distance(r, stored, a, b)
        tkm = km * tonnes
        legs.append(
            CarbonLegOut(
                seq=r.seq, mode=r.mode, from_name=a.name, to_name=b.name,
                from_locode=a.locode, to_locode=b.locode, km=round(km, 1),
                distance_basis=basis, distance_estimate=estimate, tonnes=tonnes,
                tkm=round(tkm, 1), factor=f, co2e_kg=round(tkm * f.value, 2),
            )
        )  # fmt: skip
    total = sum(x.co2e_kg for x in legs)
    tkm = sum(x.tkm for x in legs)
    by_mode: dict[str, float] = {}
    for x in legs:
        by_mode[x.mode] = round(by_mode.get(x.mode, 0.0) + x.co2e_kg, 2)
    return CarbonOut(
        shipment_id=shipment.id,
        reference=shipment.reference,
        cargo_profile=str(shipment.cargo_profile),
        teu=teu,
        teu_basis=teu_basis,
        tonnes=tonnes,
        legs=legs,
        co2e_kg=round(total, 1),
        tkm=round(tkm, 1),
        g_per_tkm=round(1000 * total / tkm, 2) if tkm else 0.0,
        kg_per_teu=round(total / teu, 1) if teu else 0.0,
        by_mode=by_mode,
        method=(
            "Per transport leg: distance × cargo mass × DESNZ 2026 freight factor (kg CO2e per "
            "tonne-km), summed over the chain, in the structure of ISO 14083. An estimate, not a "
            "verified ISO 14083 declaration."
        ),
        excluded=[
            "Port handling, container yards and warehouses (hub operations): no factor loaded.",
            "Well-to-tank fuel emissions: the DESNZ rows loaded are tank-to-wheel only.",
            "Empty running and repositioning of containers.",
        ],
        sources=sorted({x.factor.source for x in legs} | {"DS-PORT-08"}),
    )
