"""/ports and /vessels: port reference, state, calls, daily activity, zones; latest positions.

One data source per view (A-111): real rows with real data, a scenario's own rows in a scenario.
C4 forecasts and predictions live in `dwell.py`.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any
from uuid import UUID

from cportal_core.models import (
    AisPositionLatest,
    GateFlowDaily,
    Location,
    Port,
    PortActivityDaily,
    PortCall,
    PortStateSnapshot,
    PortZone,
    SatelliteObservation,
    Vessel,
)
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from cportal_api.deps import ScopeDep, SessionDep, meta
from cportal_api.geo import feature, geojson
from cportal_api.schemas import (
    ActivityOut,
    Envelope,
    FeatureCollection,
    Page,
    PortCallOut,
    PortOut,
    PortStateOut,
    SarFlagOut,
    SarOut,
    SarPassOut,
    decode_cursor,
    encode_cursor,
)

router = APIRouter(tags=["ports"])
Limit = Annotated[int, Query(ge=1, le=500)]


def _port(session: SessionDep, locode: str) -> Port:
    port = session.scalar(select(Port).where(Port.locode == locode.upper()))
    if port is None:
        raise HTTPException(404, f"unknown port {locode}")
    return port


@router.get("/ports", response_model=Envelope[list[PortOut]])
def list_ports(session: SessionDep) -> Envelope[list[PortOut]]:
    rows = session.execute(
        select(Port, Location.geom)
        .join(Location, Location.id == Port.location_id)
        .order_by(Port.locode)
    ).all()
    out = [
        PortOut(
            id=p.id, locode=p.locode, name=p.name, port_type=p.port_type, tidal=p.tidal,
            max_draught_m=p.max_draught_m, geometry=geojson(geom),
        )
        for p, geom in rows
    ]  # fmt: skip
    return Envelope(data=out, meta=meta([p for p, _ in rows]))


@router.get("/ports/{locode}/state", response_model=Envelope[PortStateOut | None])
def port_state(locode: str, session: SessionDep, scope: ScopeDep) -> Envelope[PortStateOut | None]:
    """The latest snapshot at or before now (queues, berth occupancy, flows, tide)."""
    port = _port(session, locode)
    row = session.scalar(
        select(PortStateSnapshot)
        .where(PortStateSnapshot.port_id == port.id, scope.rows(PortStateSnapshot))
        .order_by(PortStateSnapshot.is_synthetic.desc(), PortStateSnapshot.ts.desc())
        .limit(1)
    )
    data = (
        PortStateOut(
            ts=row.ts, queue_by_type=row.queue_by_type, berth_occupancy=row.berth_occupancy,
            arrivals_24h=row.arrivals_24h, departures_24h=row.departures_24h,
            mean_wait_h_24h=row.mean_wait_h_24h, tide=row.tide,
        )
        if row
        else None
    )  # fmt: skip
    return Envelope(data=data, meta=meta([row] if row else [], scope))


@router.get("/ports/{locode}/calls", response_model=Envelope[Page[PortCallOut]])
def port_calls(
    locode: str,
    session: SessionDep,
    scope: ScopeDep,
    method: Annotated[str | None, Query(description="gfw | cpa_report | sim | …")] = None,
    status: Annotated[str | None, Query(description="active | completed")] = None,
    cursor: str | None = None,
    limit: Limit = 50,
) -> Envelope[Page[PortCallOut]]:
    port = _port(session, locode)
    q = (
        select(PortCall, Vessel.name)
        .join(Vessel, Vessel.id == PortCall.vessel_id)
        .where(PortCall.port_id == port.id, scope.rows(PortCall))
    )
    if method:
        q = q.where(PortCall.method == method)
    if status:
        q = q.where(PortCall.status == status)
    if cursor:
        ts, last_id = decode_cursor(cursor)
        q = q.where(
            (PortCall.arrival_ts < datetime.fromisoformat(ts))
            | ((PortCall.arrival_ts == datetime.fromisoformat(ts)) & (PortCall.id < UUID(last_id)))
        )
    rows = session.execute(
        q.order_by(PortCall.arrival_ts.desc().nulls_last(), PortCall.id.desc()).limit(limit + 1)
    ).all()
    page = rows[:limit]
    items = [
        PortCallOut(
            id=c.id, vessel_id=c.vessel_id, vessel_name=name, status=c.status,
            visit_kind=c.visit_kind, method=c.method, arrival_ts=c.arrival_ts,
            berth_start_ts=c.berth_start_ts, departure_ts=c.departure_ts, waiting_h=c.waiting_h,
            berth_h=c.berth_h, dwell_h=c.dwell_h, quality_flags=c.quality_flags,
            data_mode=c.data_mode, source_id=c.source_id,
        )
        for c, name in page
    ]  # fmt: skip
    nxt = None
    if len(rows) > limit and page[-1][0].arrival_ts is not None:
        nxt = encode_cursor(page[-1][0].arrival_ts, page[-1][0].id)
    return Envelope(
        data=Page(items=items, next_cursor=nxt, limit=limit), meta=meta([c for c, _ in page], scope)
    )


@router.get("/ports/{locode}/activity", response_model=Envelope[list[ActivityOut]])
def port_activity(
    locode: str,
    session: SessionDep,
    scope: ScopeDep,
    days: Annotated[int, Query(ge=1, le=3000)] = 120,
) -> Envelope[list[ActivityOut]]:
    port = _port(session, locode)
    rows = session.scalars(
        select(PortActivityDaily)
        .where(PortActivityDaily.port_id == port.id, scope.rows(PortActivityDaily))
        .order_by(PortActivityDaily.date.desc())
        .limit(days * 2)
    ).all()
    out = [
        ActivityOut(
            date=r.date.isoformat(), calls_total=r.calls_total, calls_by_type=r.calls_by_type,
            import_t=r.import_t, export_t=r.export_t,
        )
        for r in rows
    ]  # fmt: skip
    return Envelope(data=out, meta=meta(rows, scope))


@router.get("/ports/{locode}/gates", response_model=Envelope[list[dict[str, Any]]])
def port_gates(
    locode: str,
    session: SessionDep,
    scope: ScopeDep,
    days: Annotated[int, Query(ge=1, le=1500)] = 60,
) -> Envelope[list[dict[str, Any]]]:
    """Containers (boxes) through the port's gates per day, in and out, newest first (CPA gate
    in/out report, DS-PORT-10, A-115). Each box is roughly one truck. Real data only: scenarios
    have no gate flows."""
    port = _port(session, locode)
    mine = (GateFlowDaily.port_id == port.id, scope.rows(GateFlowDaily))
    latest = session.scalar(select(func.max(GateFlowDaily.date)).where(*mine))
    rows = (
        session.scalars(
            select(GateFlowDaily)
            .where(*mine, GateFlowDaily.date > latest - timedelta(days=days))
            .order_by(GateFlowDaily.date.desc())
        ).all()
        if latest
        else []
    )
    by_day: dict[str, dict[str, Any]] = {}
    for r in rows:
        d = by_day.setdefault(r.date.isoformat(), {"date": r.date.isoformat(), "in": 0, "out": 0,
                                                   "gates": {}})  # fmt: skip
        d["in"] += r.in_box
        d["out"] += r.out_box
        d["gates"][r.gate] = {"in": r.in_box, "out": r.out_box}
    return Envelope(
        data=list(by_day.values()), meta=meta(rows, scope, note="CPA gate in/out report (boxes)")
    )


SAR_AREAS = {"BDCGP": "ctg_outer_anchorage"}  # config/areas.yaml
SAR_LICENCE = "Global Fishing Watch SAR presence (DS-SAT-04), CC BY-NC 4.0: non-commercial"


def _sar_pass(acq: datetime, total: int | None, rows: list[Any]) -> SarPassOut:
    """GFW groups each pass by flag: a flag means the detection matched an AIS vessel; an empty
    flag means no AIS match ("dark"). Rows with flag None (synthetic) carry no matching."""
    flags = [r for r in rows if isinstance(r, dict)]
    known = any(r.get("flag") is not None for r in flags)
    n = int(total or 0)
    matched = sum(int(r.get("detections") or 0) for r in flags if r.get("flag"))
    top = sorted(
        (SarFlagOut(flag=str(r["flag"]), detections=int(r.get("detections") or 0))
         for r in flags if r.get("flag")),
        key=lambda f: -f.detections,
    )[:5]  # fmt: skip
    return SarPassOut(
        date=acq.date(),
        total=n,
        matched=matched if known else None,
        dark=max(n - matched, 0) if known else None,
        top_flags=top,
    )


@router.get("/ports/{locode}/sar", response_model=Envelope[SarOut])
def port_sar(
    locode: str,
    session: SessionDep,
    scope: ScopeDep,
    days: Annotated[int, Query(ge=7, le=366)] = 120,
) -> Envelope[SarOut]:
    """F-2: radar (Sentinel-1) ship detections over the anchorage per pass, split into ships GFW
    matched to an AIS broadcast and ships it could not match ("dark"), from stored rows only."""
    area = SAR_AREAS.get(locode.upper())
    if area is None:
        raise HTTPException(404, f"no SAR area for {locode}")
    rows = session.scalars(
        select(SatelliteObservation)
        .where(
            SatelliteObservation.area_name == area,
            SatelliteObservation.sensor == "gfw_sar",
            scope.rows(SatelliteObservation),
        )
        .order_by(SatelliteObservation.acq_ts)
    ).all()
    if rows:
        newest = rows[-1].acq_ts
        rows = [r for r in rows if r.acq_ts >= newest - timedelta(days=days)]
    passes = [_sar_pass(r.acq_ts, r.detections_count, list(r.detections or [])) for r in rows]
    split = [p for p in passes if p.dark is not None]
    seen = sum(p.total for p in split)
    out = SarOut(
        area=area,
        passes=passes,
        latest=passes[-1] if passes else None,
        dark_share=round(sum(p.dark or 0 for p in split) / seen, 3) if seen else None,
        has_matching=bool(split),
        licence=SAR_LICENCE,
        notes=[
            "Sentinel-1 radar sees ships through cloud and at night; GFW detects vessels "
            "(roughly over 15 m) and matches them to AIS broadcasts.",
            "No AIS match does not prove a ship was hiding: it may have had AIS off, been "
            "too close to others to match, or been a false detection.",
            "GFW publishes detections about 5 days after the pass.",
        ],
    )
    as_of = rows[-1].acq_ts if rows else None  # the newest pass, not the time of the request
    return Envelope(data=out, meta=meta(rows, scope, as_of=as_of))


@router.get("/ports/{locode}/zones", response_model=Envelope[FeatureCollection])
def port_zones(locode: str, session: SessionDep) -> Envelope[FeatureCollection]:
    port = _port(session, locode)
    rows = session.scalars(select(PortZone).where(PortZone.port_id == port.id)).all()
    features = [
        feature(z.geom, {"id": str(z.id), "zone_type": z.zone_type, "name": z.name, **z.attrs})
        for z in rows
        if z.geom is not None or z.zone_type == "berth"
    ]
    return Envelope(data=FeatureCollection(features=features), meta=meta(rows))


@router.get("/vessels/positions", response_model=Envelope[FeatureCollection])
def vessel_positions(session: SessionDep, scope: ScopeDep) -> Envelope[FeatureCollection]:
    """Latest position per vessel as GeoJSON points (the Control Tower map)."""
    rows = session.execute(
        select(AisPositionLatest, Vessel.name, Vessel.ship_type_group)
        .outerjoin(Vessel, Vessel.id == AisPositionLatest.vessel_id)
        .where(scope.rows(AisPositionLatest))
    ).all()
    features = [
        feature(
            p.geom,
            {
                "mmsi": p.mmsi, "name": name, "type": group, "ts": p.ts.isoformat(),
                "sog_kn": p.sog_kn, "cog_deg": p.cog_deg, "nav_status": p.nav_status,
                "data_mode": p.data_mode,
            },
        )
        for p, name, group in rows
    ]  # fmt: skip
    return Envelope(
        data=FeatureCollection(features=features), meta=meta([p for p, *_ in rows], scope)
    )
