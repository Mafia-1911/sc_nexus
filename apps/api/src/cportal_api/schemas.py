"""API envelope and shared response models (04 §7).

Every data response is `{data, meta}`; `meta` carries the data mode, the DS-IDs behind the data,
`as_of` and the model version, so the UI renders the LIVE / REPLAY / SYNTHETIC badge from it.
Lists are cursor-paginated. Errors are RFC 9457 problem+json. Geometries are GeoJSON.
"""

from __future__ import annotations

import base64
import json
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from cportal_c1.schemas import DisruptionIn, NodeMetrics, WhatIfResult
from pydantic import AwareDatetime, BaseModel, Field

ModeLabel = Literal["live", "replay", "synthetic", "mixed", "none"]


class Meta(BaseModel):
    mode: ModeLabel = Field(description="Badge for the UI: one mode, or 'mixed'")
    modes: dict[str, int] = Field(default_factory=dict, description="Rows per data mode")
    sources: list[str] = Field(default_factory=list, description="DS-IDs (or 'sim')")
    as_of: AwareDatetime
    scenario: str | None = None
    horizon: Literal["past", "now", "future", "scenario"] | None = Field(
        default=None, description="Real data: past, now (nowcast) or future (forecast); or scenario"
    )
    model_version: str | None = None
    note: str | None = None


class Envelope[T](BaseModel):
    data: T
    meta: Meta


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None
    limit: int


class Problem(BaseModel):
    """RFC 9457 problem details."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None


class JobAccepted(BaseModel):
    job_id: UUID
    status: str
    poll: str


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[dict[str, Any]]


def encode_cursor(*parts: Any) -> str:
    raw = json.dumps([p.isoformat() if isinstance(p, datetime) else str(p) for p in parts])
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> list[str]:
    padded = cursor + "=" * (-len(cursor) % 4)
    value: list[str] = json.loads(base64.urlsafe_b64decode(padded.encode()))
    return value


# --- resources ----------------------------------------------------------------------------------


class SourceOut(BaseModel):
    ds_id: str
    name: str
    tier: str
    status: str
    default_mode: str | None
    fallback: str | None
    nc: bool
    last_success_ts: datetime | None
    freshness_h: float | None = Field(None, description="Hours since the last successful run")
    licence: str | None = None
    cadence: str | None = None
    effective_mode: str | None = Field(None, description="Mode in use after two strikes")
    failures: int = 0
    last_error: str | None = None
    records_last_run: int | None = None


class ScenarioOut(BaseModel):
    key: str
    name: str
    is_baseline: bool
    seed: int
    definition: dict[str, Any]


class ScenarioResultOut(BaseModel):
    capability: str
    kpis: dict[str, Any]
    artifacts: dict[str, Any]


class PortOut(BaseModel):
    id: UUID
    locode: str | None
    name: str
    port_type: str
    tidal: bool
    max_draught_m: float | None
    geometry: dict[str, Any] | None


class PortStateOut(BaseModel):
    ts: datetime
    queue_by_type: dict[str, Any]
    berth_occupancy: dict[str, Any]
    arrivals_24h: int | None
    departures_24h: int | None
    mean_wait_h_24h: float | None
    tide: dict[str, Any]


class PortCallOut(BaseModel):
    id: UUID
    vessel_id: UUID
    vessel_name: str | None
    status: str
    visit_kind: str | None
    method: str
    arrival_ts: datetime | None
    berth_start_ts: datetime | None
    departure_ts: datetime | None
    waiting_h: float | None
    berth_h: float | None
    dwell_h: float | None
    quality_flags: list[Any]
    data_mode: str
    source_id: str


class SarFlagOut(BaseModel):
    flag: str
    detections: int


class SarPassOut(BaseModel):
    """One Sentinel-1 pass over the area (F-2): ships the radar saw, and how many GFW matched to
    an AIS broadcast. `dark` is None when the rows carry no matching (the synthetic world)."""

    date: date
    total: int
    matched: int | None
    dark: int | None
    top_flags: list[SarFlagOut]


class SarOut(BaseModel):
    area: str
    passes: list[SarPassOut]
    latest: SarPassOut | None
    dark_share: float | None
    has_matching: bool
    licence: str
    notes: list[str]


class ActivityOut(BaseModel):
    date: str
    calls_total: int | None
    calls_by_type: dict[str, Any]
    import_t: float | None
    export_t: float | None


class EventOut(BaseModel):
    id: UUID
    type: str
    subtype: str | None
    title: str
    status: str
    severity: float | None
    confidence: float | None
    alert_level: str | None
    start_est: datetime | None
    end_est: datetime | None
    locodes: list[str]
    country_iso3: list[str]
    geometry: dict[str, Any] | None
    source_id: str
    data_mode: str
    summary: str | None = None
    duration_p50_h: float | None = None
    duration_p90_h: float | None = None
    first_seen: datetime | None = None
    last_updated: datetime | None = None
    mentions: int = 0
    source_url: str | None = Field(
        default=None, description="The first report's article, or the hazard feed's own page"
    )
    confidence_fused: float | None = Field(
        None, description="Nexus evidence fusion (08 §3): news confidence plus corroboration"
    )
    corroboration: list[dict[str, Any]] = Field(
        default_factory=list, description="Signals behind the fused confidence (kind, strength)"
    )
    fusion_checks: list[dict[str, Any]] = Field(
        default_factory=list, description="Checks that found no anomaly yet (not held against it)"
    )


class MentionOut(BaseModel):
    article_id: UUID
    url: str
    outlet: str | None
    published_at: datetime | None
    text: str = Field(description="Title + snippet the spans index into")
    evidence: dict[str, list[Any]] = Field(description="field → [start, end, quote]")
    extractor: str | None
    confidence: float | None
    llm_agrees: bool | None = None


class AlertOut(BaseModel):
    id: UUID
    kind: str
    severity: str
    title: str
    body: str | None
    status: str
    event_id: UUID | None
    entity_refs: list[Any]
    created_at: datetime
    data_mode: str


class RecommendationOut(BaseModel):
    id: UUID
    alert_id: UUID
    action_type: str
    status: str
    targets: list[Any]
    params: dict[str, Any]
    expected_benefit_usd: float | None
    expected_cost_usd: float | None
    expected_value_usd: float | None = Field(None, description="Benefit minus cost (08 §4)")
    confidence: float | None
    rationale: str | None
    evidence_refs: list[Any]
    data_mode: str
    decided_at: datetime | None
    feedback: str | None


class EventDetailOut(BaseModel):
    event: EventOut
    mentions: list[MentionOut]
    linked_facilities: list[dict[str, Any]]
    alerts: list[AlertOut]
    recommendations: list[RecommendationOut]


class DecisionIn(BaseModel):
    decision: Literal["accepted", "dismissed"]
    feedback: str | None = Field(default=None, max_length=1000)


class GraphNodeOut(BaseModel):
    id: str = Field(description="Facility UUID, or port:<LOCODE>")
    kind: str
    type: str
    name: str
    organization: str | None = Field(description="Always the fictional name (risk view, Q-05)")
    industry: str | None
    country: str
    cluster: str | None
    lat: float | None
    lon: float | None
    is_fictional: bool
    risk_score: float | None
    risk_band: str | None
    dominated_value_usd: float
    dominated_orders: int
    downstream_open_order_value_usd: float
    tts_d: float | None
    tts_capped: bool
    ttr_d: float | None


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    kind: Literal["supply", "import", "export"]
    products: list[str]
    share: float = Field(description="Largest supply share on this link")
    mode: str
    relationships: int


class SupplyGraphOut(BaseModel):
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]


class CriticalOut(BaseModel):
    metric: str
    items: list[NodeMetrics]
    tts_below_ttr: list[str] = Field(description="Nodes whose TTS is shorter than their TTR")


class NodeDetailOut(BaseModel):
    metrics: NodeMetrics
    inputs: dict[str, list[dict[str, Any]]] = Field(description="Product → qualified suppliers")
    customers: dict[str, list[dict[str, Any]]] = Field(description="Product → plants supplied")
    events: list[dict[str, Any]]
    dominated_orders: list[dict[str, Any]]
    whatif_defaults: DisruptionIn


class WhatIfOut(WhatIfResult):
    id: UUID
    scenario: str | None


class DoorEtaOut(BaseModel):
    """Nexus door ETA (08 §1, NX-AC02): Monte Carlo over the remaining legs."""

    as_of: datetime
    p10: datetime
    p50: datetime
    p90: datetime
    on_time_prob: float | None = Field(None, description="P(door ≤ due); null without a due date")
    due: datetime | None = None
    drivers: list[dict[str, Any]] = Field(
        default_factory=list, description="Mean extra hours vs plan by cause"
    )
    holds: list[dict[str, Any]] = Field(
        default_factory=list, description="Disruptions at this shipment's locations (evidence)"
    )


class ShipmentOut(BaseModel):
    id: UUID
    reference: str
    status: str
    mode_chain: list[Any]
    cargo_profile: str
    planned_eta: datetime | None
    predicted_eta_p50: datetime | None
    predicted_eta_p90: datetime | None
    legs: list[dict[str, Any]] = Field(default_factory=list)
    door_eta: DoorEtaOut | None = None


class BatchOut(BaseModel):
    id: UUID
    lot_code: str
    status: str
    produced_at: datetime
    size_units: int
    aql_result: dict[str, Any]
    facility: str
    supplier: str | None


class DatasetOut(BaseModel):
    dataset_ref: str
    title: str
    licence: str | None
    nc: bool
    task: str
    n_images: int | None
    classes: list[Any]


class ModelOut(BaseModel):
    capability: str
    name: str
    version: str
    is_active: bool
    licence: str | None
    metrics: dict[str, Any]


class BrandOut(BaseModel):
    brand: str
    name_pack: str
    banner: str | None
    has_real_names: bool
    version: str


class Kpi(BaseModel):
    key: str
    label: str
    value: float | int | None
    unit: str | None = None
    detail: str | None = None
    meta: Meta


class KpiStrip(BaseModel):
    kpis: list[Kpi]


class BriefCite(BaseModel):
    """A row a brief sentence rests on (NX-R05: no uncited numbers)."""

    kind: Literal[
        "event",
        "alert",
        "recommendation",
        "shipment",
        "snapshot",
        "gates",
        "model",
        "scenario",
        "source",
        "tariff",
    ]
    id: str
    label: str
    href: str | None = None


class BriefLine(BaseModel):
    text: str
    tone: Literal["info", "watch", "risk"] = "info"
    cites: list[BriefCite]


class BriefOut(BaseModel):
    title: str
    as_of: AwareDatetime
    lines: list[BriefLine]


class ShipmentEstimateIn(BaseModel):
    """A shipment the user describes (feedback 2026-12-15, A-159): nothing is stored."""

    dest: str = Field(description="C3 place key, e.g. gazipur")
    qty_teu: int = Field(default=1, ge=1, le=200)
    reefer: bool = False
    due: date | None = Field(default=None, description="Needed at the door by this day")
    ship: str | None = Field(default=None, max_length=80)
    berth_p50: datetime | None = Field(default=None, description="The listed ship's berth P50")
    berth_p90: datetime | None = None
    eta: datetime | None = Field(default=None, description="Or only the ship's ETA at Chattogram")


class ShipmentEstimateOut(BaseModel):
    ship: str | None
    dest: str
    basis: str
    berth_p50: datetime
    release_p50: datetime
    inland: dict[str, Any]
    door_p10: datetime
    door_p50: datetime
    door_p90: datetime
    on_time_prob: float | None
    due: date | None
    drivers: list[dict[str, Any]]
    samples: int
    notes: list[str]
