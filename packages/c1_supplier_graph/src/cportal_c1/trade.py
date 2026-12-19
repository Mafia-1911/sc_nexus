"""C1 on real data (A-162): Bangladesh's trade-dependency network from mirror flows.

Bangladesh reports nothing to UN Comtrade for 2022-2024, so the network is built from what its
partners report: exports to Bangladesh of garment and pharma inputs (who supplies what) and
imports from Bangladesh of garments and medicines (who buys). Countries, products, sectors and
markets only: no firm is named or scored (AGENTS rule 3). Values are real annual USD; the link
from an input to the sectors that use it is a stated mapping, not a measured split.

Pure functions over `TradeRow`s, plus a cached loader for the API.
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Any, Literal

from cportal_core.models import CountryIndicator, DisruptionEvent, TradeFlow
from cportal_core.paths import config_dir
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

SOURCE = "DS-TRADE-01"
LPI_CODE = "LP.LPI.OVRL.XQ"
SINGLE_COUNTRY = 0.5  # top supplier share above which an input counts as single-country
TOP_SUPPLIERS = 8
TOP_MARKETS = 10
CACHE_S = 600.0


@dataclass(frozen=True)
class InputDef:
    label: str
    industry: Literal["garments", "pharma"]
    sectors: tuple[str, ...]  # export sectors that use it (stated mapping, not a measured split)


INPUTS: dict[str, InputDef] = {
    "52": InputDef("Cotton: fibre, yarn, woven fabric", "garments", ("61", "62", "63")),
    "54": InputDef("Man-made filament yarn and fabric", "garments", ("61", "62")),
    "55": InputDef("Man-made staple fibre and yarn", "garments", ("61", "62", "63")),
    "60": InputDef("Knitted fabric", "garments", ("61",)),
    "3204": InputDef("Dyes", "garments", ("61", "62", "63")),
    "9606": InputDef("Buttons", "garments", ("61", "62")),
    "9607": InputDef("Zippers", "garments", ("61", "62")),
    "8452": InputDef("Sewing machines", "garments", ("61", "62", "63")),
    "2941": InputDef("Antibiotics (APIs)", "pharma", ("3004",)),
    "2933": InputDef("Heterocyclic APIs", "pharma", ("3004",)),
    "2936": InputDef("Vitamins", "pharma", ("3004",)),
    "2937": InputDef("Hormones", "pharma", ("3004",)),
    # Finished goods for the home market, not inputs of an export sector.
    "3002": InputDef("Vaccines and blood products", "pharma", ()),
    "3004": InputDef("Finished medicines (imports)", "pharma", ()),
}
SECTORS: dict[str, str] = {
    "61": "Knitwear",
    "62": "Woven garments",
    "63": "Home textiles",
    "3004": "Medicines",
}
CAVEATS = [
    "Mirror flows: what partners report trading with Bangladesh (Bangladesh reports nothing to "
    "UN Comtrade for 2022-2024). Exports to Bangladesh are usually FOB, imports from it CIF.",
    "Partners that do not report to UN Comtrade (e.g. Taiwan) are missing.",
    "Latest year each partner reported: 2024, or 2023 where 2024 is not out yet.",
    "Which sectors use an input is our mapping, not a measured split; values on those links "
    "are not shown.",
]


@dataclass(frozen=True)
class TradeRow:
    reporter: str  # ISO3 of the partner that reported the flow
    hs: str
    year: int
    flow: Literal["export", "import"]  # the reporter's flow: export = shipped to Bangladesh
    value_usd: float


# --- Output contract --------------------------------------------------------------------------


class TradeNode(BaseModel):
    id: str
    label: str
    kind: Literal["supplier", "input", "sector", "market"]
    value_usd: float
    iso3: str | None = None
    hs: str | None = None


class TradeLink(BaseModel):
    source: str
    target: str
    kind: Literal["flow", "uses"] = Field(
        description="flow: real USD; uses: input → sector mapping (no value)"
    )
    value_usd: float | None = None


class SupplierShare(BaseModel):
    iso3: str
    name: str
    value_usd: float
    share: float


class Concentration(BaseModel):
    hs: str
    label: str
    industry: str
    total_usd: float
    suppliers: int
    top: list[SupplierShare]
    hhi: float = Field(description="Herfindahl-Hirschman index, 0-10,000")
    top1_share: float
    top3_share: float
    single_country: bool
    sectors: list[str]


class SupplierOut(BaseModel):
    iso3: str
    name: str
    value_usd: float
    share_of_inputs: float
    inputs: int
    lpi: float | None = None
    lpi_year: int | None = None


class MarketOut(BaseModel):
    iso3: str
    name: str
    value_usd: float
    share: float
    by_sector: dict[str, float]


class SectorOut(BaseModel):
    hs: str
    label: str
    exports_usd: float
    markets: int
    top_market: str | None
    top_market_share: float | None
    inputs: list[str]


class Coverage(BaseModel):
    supplier_reporters: int
    market_reporters: int
    years: dict[str, int] = Field(description="partners per latest year used")
    rows: int


class TradeNetworkOut(BaseModel):
    available: bool
    totals: dict[str, float]
    nodes: list[TradeNode]
    links: list[TradeLink]
    concentration: list[Concentration]
    suppliers: list[SupplierOut]
    markets: list[MarketOut]
    sectors: list[SectorOut]
    coverage: Coverage
    caveats: list[str]


class TradeWhatIfIn(BaseModel):
    country: str = Field(min_length=3, max_length=3, description="ISO3 of the supplier")
    pct: float = Field(default=100.0, gt=0, le=100, description="share of its supply lost")
    days: int = Field(default=30, ge=1, le=365)


class InputHit(BaseModel):
    hs: str
    label: str
    annual_from_country_usd: float
    country_share: float
    lost_usd: float
    sectors: list[str]
    alternatives: list[SupplierShare]


class SectorStake(BaseModel):
    hs: str
    label: str
    exports_in_window_usd: float
    inputs_hit: list[str]


class TradeWhatIfOut(BaseModel):
    country: str
    name: str
    pct: float
    days: int
    lost_usd: float
    inputs: list[InputHit]
    sectors: list[SectorStake]
    notes: list[str]


class TradeEvent(BaseModel):
    id: str
    type: str
    title: str
    severity: float | None
    when: datetime | None
    countries: list[str]
    url: str | None


# --- Pure analytics ---------------------------------------------------------------------------


@cache
def country_names() -> dict[str, str]:
    """ISO3 → UN Comtrade name (config/c1_countries.json, written by the trade fetch)."""
    path = config_dir() / "c1_countries.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def name_of(iso3: str) -> str:
    return country_names().get(iso3, iso3)


def latest(rows: Iterable[TradeRow]) -> list[TradeRow]:
    """Each partner's latest reported year per flow (2024, else 2023): one year per partner."""
    rows = list(rows)
    year: dict[tuple[str, str], int] = {}
    for r in rows:
        key = (r.reporter, r.flow)
        year[key] = max(year.get(key, 0), r.year)
    return [r for r in rows if r.year == year[(r.reporter, r.flow)]]


def concentration(values: dict[str, float]) -> tuple[float, float, float]:
    """(HHI 0-10,000, top-1 share, top-3 share) of a supplier → value map."""
    total = sum(v for v in values.values() if v > 0)
    if total <= 0:
        return 0.0, 0.0, 0.0
    shares = sorted((v / total for v in values.values() if v > 0), reverse=True)
    return round(sum(s * s for s in shares) * 10_000, 1), shares[0], sum(shares[:3])


def _by(rows: Iterable[TradeRow], flow: str) -> dict[str, dict[str, float]]:
    """hs → reporter → USD for one flow."""
    out: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if r.flow == flow and r.value_usd > 0:
            out[r.hs][r.reporter] += r.value_usd
    return out


def _shares(values: dict[str, float], n: int, total: float | None = None) -> list[SupplierShare]:
    """Top `n` suppliers with their share of `total` (default: of `values`)."""
    total = total or sum(values.values()) or 1.0
    top = sorted(values.items(), key=lambda kv: -kv[1])[:n]
    return [SupplierShare(iso3=k, name=name_of(k), value_usd=v, share=v / total) for k, v in top]


def build(
    rows: Sequence[TradeRow], lpi: dict[str, tuple[float, int]] | None = None
) -> TradeNetworkOut:
    """The network, concentration table, suppliers, markets and sectors from raw mirror rows."""
    lpi = lpi or {}
    used = latest(rows)
    inputs = {hs: v for hs, v in _by(used, "export").items() if hs in INPUTS}
    outputs = {hs: v for hs, v in _by(used, "import").items() if hs in SECTORS}
    total_in = sum(sum(v.values()) for v in inputs.values())
    total_out = sum(sum(v.values()) for v in outputs.values())

    supplier_total: dict[str, float] = defaultdict(float)
    supplier_inputs: dict[str, int] = defaultdict(int)
    for per in inputs.values():
        for iso, v in per.items():
            supplier_total[iso] += v
            supplier_inputs[iso] += 1
    market_total: dict[str, float] = defaultdict(float)
    market_by: dict[str, dict[str, float]] = defaultdict(dict)
    for hs, per in outputs.items():
        for iso, v in per.items():
            market_total[iso] += v
            market_by[iso][hs] = v

    table = []
    for hs, per in inputs.items():
        hhi, top1, top3 = concentration(per)
        d = INPUTS[hs]
        table.append(
            Concentration(
                hs=hs,
                label=d.label,
                industry=d.industry,
                total_usd=sum(per.values()),
                suppliers=len(per),
                top=_shares(per, 3),
                hhi=hhi,
                top1_share=top1,
                top3_share=top3,
                single_country=top1 > SINGLE_COUNTRY,
                sectors=[SECTORS[s] for s in d.sectors],
            )
        )
    table.sort(key=lambda c: -c.hhi)

    suppliers = [
        SupplierOut(
            iso3=iso,
            name=name_of(iso),
            value_usd=v,
            share_of_inputs=v / (total_in or 1.0),
            inputs=supplier_inputs[iso],
            lpi=lpi.get(iso, (None, None))[0],
            lpi_year=lpi.get(iso, (None, None))[1],
        )
        for iso, v in sorted(supplier_total.items(), key=lambda kv: -kv[1])
    ]
    markets = [
        MarketOut(
            iso3=iso,
            name=name_of(iso),
            value_usd=v,
            share=v / (total_out or 1.0),
            by_sector=market_by[iso],
        )
        for iso, v in sorted(market_total.items(), key=lambda kv: -kv[1])
    ]
    sectors = []
    for hs, per in outputs.items():
        top = max(per.items(), key=lambda kv: kv[1]) if per else None
        tot = sum(per.values())
        sectors.append(
            SectorOut(
                hs=hs,
                label=SECTORS[hs],
                exports_usd=tot,
                markets=len(per),
                top_market=name_of(top[0]) if top else None,
                top_market_share=top[1] / tot if top and tot else None,
                inputs=[h for h, d in INPUTS.items() if hs in d.sectors and h in inputs],
            )
        )
    sectors.sort(key=lambda s: -s.exports_usd)

    nodes, links = _graph(inputs, outputs, suppliers, markets)
    years: dict[str, int] = defaultdict(int)
    for _reporter, yr in {(r.reporter, r.year) for r in used}:
        years[str(yr)] += 1
    coverage = Coverage(
        supplier_reporters=len({r.reporter for r in used if r.flow == "export"}),
        market_reporters=len({r.reporter for r in used if r.flow == "import"}),
        years=dict(sorted(years.items())),
        rows=len(rows),
    )
    return TradeNetworkOut(
        available=bool(inputs or outputs),
        totals={"inputs_usd": total_in, "exports_usd": total_out},
        nodes=nodes,
        links=links,
        concentration=table,
        suppliers=suppliers[:25],
        markets=markets[:25],
        sectors=sectors,
        coverage=coverage,
        caveats=CAVEATS,
    )


def _graph(
    inputs: dict[str, dict[str, float]],
    outputs: dict[str, dict[str, float]],
    suppliers: list[SupplierOut],
    markets: list[MarketOut],
) -> tuple[list[TradeNode], list[TradeLink]]:
    """Suppliers → inputs (USD) ⇢ sectors (mapping) → markets (USD); the rest as 'Other'."""
    top_s = {s.iso3 for s in suppliers[:TOP_SUPPLIERS]}
    top_m = {m.iso3 for m in markets[:TOP_MARKETS]}
    nodes: list[TradeNode] = []
    links: list[TradeLink] = []
    supplier_value: dict[str, float] = defaultdict(float)
    for hs, per in inputs.items():
        other = 0.0
        for iso, v in per.items():
            if iso in top_s:
                links.append(
                    TradeLink(source=f"s:{iso}", target=f"i:{hs}", kind="flow", value_usd=v)
                )
                supplier_value[iso] += v
            else:
                other += v
        if other > 0:
            links.append(
                TradeLink(source="s:other", target=f"i:{hs}", kind="flow", value_usd=other)
            )
            supplier_value["other"] += other
    for s in suppliers[:TOP_SUPPLIERS]:
        nodes.append(
            TradeNode(
                id=f"s:{s.iso3}", label=s.name, kind="supplier", value_usd=s.value_usd, iso3=s.iso3
            )
        )
    if supplier_value.get("other"):
        nodes.append(
            TradeNode(
                id="s:other",
                label="Other suppliers",
                kind="supplier",
                value_usd=supplier_value["other"],
            )
        )
    for hs in sorted(inputs, key=lambda h: -sum(inputs[h].values())):
        d = INPUTS[hs]
        nodes.append(
            TradeNode(
                id=f"i:{hs}", label=d.label, kind="input", value_usd=sum(inputs[hs].values()), hs=hs
            )
        )
        for sector in d.sectors:
            if sector in outputs:
                links.append(TradeLink(source=f"i:{hs}", target=f"x:{sector}", kind="uses"))
    market_value: dict[str, float] = defaultdict(float)
    for hs in sorted(outputs, key=lambda h: -sum(outputs[h].values())):
        per = outputs[hs]
        nodes.append(
            TradeNode(
                id=f"x:{hs}", label=SECTORS[hs], kind="sector", value_usd=sum(per.values()), hs=hs
            )
        )
        other = 0.0
        for iso, v in per.items():
            if iso in top_m:
                links.append(
                    TradeLink(source=f"x:{hs}", target=f"m:{iso}", kind="flow", value_usd=v)
                )
                market_value[iso] += v
            else:
                other += v
        if other > 0:
            links.append(
                TradeLink(source=f"x:{hs}", target="m:other", kind="flow", value_usd=other)
            )
            market_value["other"] += other
    for m in markets[:TOP_MARKETS]:
        nodes.append(
            TradeNode(
                id=f"m:{m.iso3}", label=m.name, kind="market", value_usd=m.value_usd, iso3=m.iso3
            )
        )
    if market_value.get("other"):
        nodes.append(
            TradeNode(
                id="m:other", label="Other markets", kind="market", value_usd=market_value["other"]
            )
        )
    return nodes, links


def what_if(rows: Sequence[TradeRow], req: TradeWhatIfIn) -> TradeWhatIfOut:
    """Supplier `country` loses `pct` % of its supply to Bangladesh for `days` days: the import
    value lost per input (pro-rata of the annual mirror value), who else supplies each input,
    and what the sectors that use those inputs export in the same window (not a loss)."""
    used = latest(rows)
    inputs = _by(used, "export")
    outputs = _by(used, "import")
    country = req.country.upper()
    frac = req.pct / 100.0 * req.days / 365.0
    hits: list[InputHit] = []
    for hs, per in inputs.items():
        annual = per.get(country, 0.0)
        if hs not in INPUTS or annual <= 0:
            continue
        others = {k: v for k, v in per.items() if k != country}
        total = sum(per.values())
        d = INPUTS[hs]
        hits.append(
            InputHit(
                hs=hs,
                label=d.label,
                annual_from_country_usd=annual,
                country_share=annual / total,
                lost_usd=annual * frac,
                sectors=[SECTORS[s] for s in d.sectors],
                alternatives=_shares(others, 2, total),
            )
        )
    if not hits:
        raise LookupError(f"{country}: no reported supply of tracked inputs to Bangladesh")
    hits.sort(key=lambda h: -h.lost_usd)
    stakes = []
    for sector, label in SECTORS.items():
        hit = [h.hs for h in hits if sector in INPUTS[h.hs].sectors]
        if not hit or sector not in outputs:
            continue
        exports = sum(outputs[sector].values()) * req.days / 365.0
        stakes.append(
            SectorStake(hs=sector, label=label, exports_in_window_usd=exports, inputs_hit=hit)
        )
    stakes.sort(key=lambda s: -s.exports_in_window_usd)
    notes = [
        "Lost value = the country's annual shipments to Bangladesh × share lost × days / 365, "
        "assuming nobody replaces them within the window.",
        "Sector exports are what the sectors that use these inputs sell in the same window: "
        "what is exposed, not a loss estimate.",
    ]
    return TradeWhatIfOut(
        country=country,
        name=name_of(country),
        pct=req.pct,
        days=req.days,
        lost_usd=sum(h.lost_usd for h in hits),
        inputs=hits,
        sectors=stakes,
        notes=notes,
    )


# --- Database -------------------------------------------------------------------------------


def load_rows(session: Session) -> tuple[list[TradeRow], datetime | None]:
    """Real mirror rows with Bangladesh (DS-TRADE-01) and when they became available."""
    q = select(
        TradeFlow.reporter_iso3,
        TradeFlow.hs_code,
        TradeFlow.year,
        TradeFlow.flow,
        TradeFlow.value_usd,
        TradeFlow.available_at,
    ).where(
        TradeFlow.source_id == SOURCE,
        TradeFlow.is_mirror.is_(True),
        TradeFlow.is_synthetic.is_(False),
        TradeFlow.scenario_id.is_(None),
        TradeFlow.partner_iso3 == "BGD",
        TradeFlow.value_usd.is_not(None),
    )
    rows: list[TradeRow] = []
    as_of: datetime | None = None
    for reporter, hs, year, flow, value, available in session.execute(q):
        if value is None:
            continue
        if flow == "export":
            rows.append(TradeRow(reporter, hs, int(year), "export", float(value)))
        elif flow == "import":
            rows.append(TradeRow(reporter, hs, int(year), "import", float(value)))
        else:
            continue
        if available is not None and (as_of is None or available > as_of):
            as_of = available
    return rows, as_of


def load_lpi(session: Session) -> dict[str, tuple[float, int]]:
    """Latest World Bank LPI (overall, 1-5) per country."""
    q = (
        select(CountryIndicator.country_iso3, CountryIndicator.value, CountryIndicator.year)
        .where(CountryIndicator.indicator_code == LPI_CODE, CountryIndicator.value.is_not(None))
        .order_by(CountryIndicator.year)
    )
    return {iso: (float(v), int(y)) for iso, v, y in session.execute(q) if v is not None}


_cache: dict[str, Any] = {}


def snapshot(session: Session) -> tuple[list[TradeRow], TradeNetworkOut, datetime | None]:
    """Rows and the built network, cached in the process for 10 minutes (annual data)."""
    if "at" in _cache and time.monotonic() - _cache["at"] < CACHE_S:
        return _cache["rows"], _cache["net"], _cache["as_of"]
    rows, as_of = load_rows(session)
    net = build(rows, load_lpi(session))
    _cache.update(at=time.monotonic(), rows=rows, net=net, as_of=as_of)
    return rows, net, as_of


def events(
    session: Session, countries: Sequence[str], days: int = 30, limit: int = 8
) -> list[DisruptionEvent]:
    """Recent real disruption events (C2 radar) in the given supplier countries or at
    Chattogram, most severe and newest first."""
    since = datetime.now(UTC) - timedelta(days=days)
    when = func.coalesce(DisruptionEvent.last_updated, DisruptionEvent.start_est)
    q = (
        select(DisruptionEvent)
        .where(
            DisruptionEvent.scenario_id.is_(None),
            DisruptionEvent.is_synthetic.is_(False),
            when >= since,
            DisruptionEvent.country_iso3.overlap(list(countries))
            | DisruptionEvent.locodes.contains(["BDCGP"]),
        )
        .order_by(func.coalesce(DisruptionEvent.severity, 0).desc(), when.desc())
        .limit(limit)
    )
    return list(session.scalars(q))


def event_out(e: DisruptionEvent) -> TradeEvent:
    return TradeEvent(
        id=str(e.id),
        type=str(e.type),
        title=e.title,
        severity=e.severity,
        when=e.last_updated or e.start_est,
        countries=list(e.country_iso3 or []),
        url=e.url,
    )
