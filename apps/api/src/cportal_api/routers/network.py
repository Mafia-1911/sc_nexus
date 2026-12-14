"""/routes (C3), /shipments (Nexus), /quality/datasets (C5; the rest is in `quality.py`),
/models, /jobs. (/graph is C1's router.)

Read shapes are fixed now; planning and inspection are jobs that arrive with their capability
(M5–M7). Organization names go through the active name pack; views that attach adverse
attributes (quality) ask for the guarded, fictional name (Q-05).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID

from cportal_core.enums import ShipmentStatus
from cportal_core.models import (
    ImageDataset,
    Job,
    Location,
    ModelVersion,
    Prediction,
    Shipment,
    ShipmentLeg,
)
from cportal_nexus import carbon, estimate
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from cportal_api.deps import ScopeDep, SessionDep, meta
from cportal_api.schemas import (
    DatasetOut,
    DoorEtaOut,
    Envelope,
    Meta,
    ModelOut,
    ShipmentEstimateIn,
    ShipmentEstimateOut,
    ShipmentOut,
)

router = APIRouter()


@router.get("/shipments", response_model=Envelope[list[ShipmentOut]], tags=["shipments"])
def list_shipments(
    session: SessionDep,
    scope: ScopeDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    active: Annotated[
        bool, Query(description="Only shipments not yet delivered or cancelled")
    ] = False,
) -> Envelope[list[ShipmentOut]]:
    q = select(Shipment).where(scope.rows(Shipment))
    if active:
        q = q.where(Shipment.status.not_in([ShipmentStatus.DELIVERED, ShipmentStatus.CANCELLED]))
    rows = session.scalars(q.order_by(Shipment.planned_eta).limit(limit)).all()
    etas = _door_etas(session, [s.id for s in rows])
    return Envelope(data=[_shipment(s, etas.get(s.id)) for s in rows], meta=meta(rows, scope))


@router.post(
    "/shipments/estimate", response_model=Envelope[ShipmentEstimateOut], tags=["shipments"]
)
def estimate_shipment(
    body: ShipmentEstimateIn, session: SessionDep
) -> Envelope[ShipmentEstimateOut]:
    """Door ETA for an import the user describes (A-159): the ship's berth estimate (or its
    ETA), the yard and customs dwell prior, C3's fastest inland plan, the tracker's Monte Carlo.
    Real data only; nothing is stored."""
    try:
        out = estimate.estimate(session, estimate.EstimateIn(**body.model_dump()))
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(503, str(exc)) from exc
    session.rollback()  # C3 ran with save=False; make sure nothing lingers
    return Envelope(
        data=ShipmentEstimateOut(**out),
        meta=Meta(
            mode="live" if body.berth_p50 else "replay",
            modes={"live" if body.berth_p50 else "replay": 1},
            sources=["DS-PORT-10", "c4", "c3", "nexus"],
            as_of=datetime.now(UTC),
            model_version="nexus-door-eta",
            note="Estimate: berth from the ship's C4/CPA estimate, yard and customs dwell from a "
            "prior (not measured), inland from C3. Nothing is stored.",
        ),
    )


@router.get(
    "/shipments/{shipment_id}/carbon",
    response_model=Envelope[carbon.CarbonOut],
    tags=["shipments"],
)
def get_shipment_carbon(
    shipment_id: UUID, session: SessionDep, scope: ScopeDep
) -> Envelope[carbon.CarbonOut]:
    """F-5 carbon statement: CO2e per leg (distance × cargo mass × DESNZ factor), with what is
    left out. The shipment is fictional; the distances and factors are real sources."""
    row = session.scalar(select(Shipment).where(Shipment.id == shipment_id, scope.rows(Shipment)))
    if row is None:
        raise HTTPException(404, "shipment not found")
    out = carbon.statement(session, row)
    if out is None:
        raise HTTPException(404, "shipment has no legs")
    note = "Fictional shipment; distances (DS-PORT-08) and factors (DS-GEO-05) are real"
    m = meta([row], scope, note=note)
    m.sources = sorted(set(m.sources) | set(out.sources))
    return Envelope(data=out, meta=m)


@router.get("/shipments/{shipment_id}", response_model=Envelope[ShipmentOut], tags=["shipments"])
def get_shipment(shipment_id: UUID, session: SessionDep, scope: ScopeDep) -> Envelope[ShipmentOut]:
    row = session.scalar(select(Shipment).where(Shipment.id == shipment_id, scope.rows(Shipment)))
    if row is None:
        raise HTTPException(404, "shipment not found")
    legs = session.scalars(
        select(ShipmentLeg).where(ShipmentLeg.shipment_id == row.id).order_by(ShipmentLeg.seq)
    ).all()
    out = _shipment(row, _door_etas(session, [row.id]).get(row.id))
    ids = {leg.from_location_id for leg in legs} | {leg.to_location_id for leg in legs}
    names = {
        i: (n, c)
        for i, n, c in session.execute(
            select(Location.id, Location.name, Location.locode).where(Location.id.in_(ids))
        )
    }
    out.legs = [
        {
            "seq": leg.seq,
            "mode": leg.mode,
            "from_location_id": str(leg.from_location_id),
            "to_location_id": str(leg.to_location_id),
            # Place names for the buyer tracking page (A-151).
            "from_name": names.get(leg.from_location_id, (None, None))[0],
            "from_locode": names.get(leg.from_location_id, (None, None))[1],
            "to_name": names.get(leg.to_location_id, (None, None))[0],
            "to_locode": names.get(leg.to_location_id, (None, None))[1],
            "vessel_id": str(leg.vessel_id) if leg.vessel_id else None,
            "planned_dep": leg.planned_dep,
            "planned_arr": leg.planned_arr,
            "actual_dep": leg.actual_dep,
            "actual_arr": leg.actual_arr,
        }
        for leg in legs
    ]
    return Envelope(data=out, meta=meta([row], scope))


def _door_etas(session: SessionDep, ids: list[UUID]) -> dict[UUID, DoorEtaOut]:
    """Latest Nexus door ETA per shipment, one query for the whole page."""
    if not ids:
        return {}
    rows = session.scalars(
        select(Prediction)
        .where(
            Prediction.capability == "nexus",
            Prediction.target_type == "shipment_door_eta",
            Prediction.target_id.in_(ids),
        )
        .order_by(Prediction.as_of)
    ).all()
    out: dict[UUID, DoorEtaOut] = {}
    for p in rows:
        q, d, x = p.quantiles, p.dist_params, p.explanation
        out[p.target_id] = DoorEtaOut(
            as_of=p.as_of,
            p10=p.as_of + timedelta(hours=q["p10"]),
            p50=p.as_of + timedelta(hours=q["p50"]),
            p90=p.as_of + timedelta(hours=q["p90"]),
            on_time_prob=p.value,
            due=d.get("due"),
            drivers=x.get("drivers", []),
            holds=x.get("holds", []),
        )
    return out


def _shipment(s: Shipment, eta: DoorEtaOut | None = None) -> ShipmentOut:
    return ShipmentOut(
        id=s.id,
        reference=s.reference,
        status=s.status,
        mode_chain=s.mode_chain,
        cargo_profile=s.cargo_profile,
        planned_eta=s.planned_eta,
        predicted_eta_p50=s.predicted_eta_p50,
        predicted_eta_p90=s.predicted_eta_p90,
        door_eta=eta,
    )


@router.get("/quality/datasets", response_model=Envelope[list[DatasetOut]], tags=["quality"])
def list_datasets(session: SessionDep) -> Envelope[list[DatasetOut]]:
    rows = session.scalars(select(ImageDataset).order_by(ImageDataset.dataset_ref)).all()
    out = [
        DatasetOut(
            dataset_ref=d.dataset_ref, title=d.title, licence=d.licence, nc=d.nc, task=d.task,
            n_images=d.n_images, classes=d.classes,
        )
        for d in rows
    ]  # fmt: skip
    return Envelope(data=out, meta=meta(rows))


@router.get("/models", response_model=Envelope[list[ModelOut]], tags=["models"])
def list_models(session: SessionDep) -> Envelope[list[ModelOut]]:
    rows = session.scalars(select(ModelVersion).order_by(ModelVersion.capability)).all()
    out = [
        ModelOut(
            capability=m.capability, name=m.name, version=m.version, is_active=m.is_active,
            licence=m.licence, metrics=m.metrics,
        )
        for m in rows
    ]  # fmt: skip
    return Envelope(data=out, meta=meta(rows, note="model registry; baselines register from M3"))


@router.get("/jobs/{job_id}", tags=["jobs"])
def get_job(job_id: UUID, session: SessionDep) -> dict[str, Any]:
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return {
        "job_id": str(job.id),
        "kind": job.kind,
        "status": job.status,
        "progress": job.progress,
        "result": job.result,
        "error": job.error,
    }
