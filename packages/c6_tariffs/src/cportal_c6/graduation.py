"""Bangladesh's LDC graduation cliff (C6, BACKEND.md §6 step 1, A-150).

For each watched product and market: the duty Bangladesh pays today (the live matrix) and after
its preference transition ends (`config/tariffs/graduation.yaml`): EBA in the EU and DCTS
Comprehensive in the UK last 3 years past graduation (24 Nov 2029, UN GA res. A/81/L.8). The
"after" figure is a range, never a guess: standard GSP in the EU is MFN less 20 % for textiles
at best and MFN at worst (graduated section, or origin rules failed); the UK range is free to
MFN. Surcharges in force today are carried over unchanged. A scenario's order book gives the
duty at stake (fictional buyers, synthetic orders, badged as such).
"""

from __future__ import annotations

from functools import cache
from typing import Any
from uuid import UUID

import yaml
from cportal_core.enums import OrderStatus
from cportal_core.models import CustomerOrder, Organization, Product
from cportal_core.paths import config_dir
from sqlalchemy import select
from sqlalchemy.orm import Session

from cportal_c6 import catalog, service
from cportal_c6.schemas import (
    CellOut,
    ExposureMarketOut,
    ExposureOut,
    GraduationMarketOut,
    GraduationOut,
    GraduationRowOut,
)

OPEN_ORDERS = (OrderStatus.OPEN, OrderStatus.IN_PRODUCTION)


@cache
def config() -> dict[str, Any]:
    with (config_dir() / "tariffs" / "graduation.yaml").open(encoding="utf-8") as fh:
        data: dict[str, Any] = yaml.safe_load(fh)
    return data


def _today(c: CellOut) -> tuple[float | None, float | None]:
    if c.is_resolved:
        return c.effective_pct_min, c.effective_pct_max
    return c.lower_pct, c.upper_pct


def after(c: CellOut, spec: dict[str, Any]) -> tuple[float | None, float | None]:
    """The (lowest, highest) duty once the market's preference ends; None = unknown."""
    rule = spec["after"]
    lo, hi = _today(c)
    if rule == "unchanged":
        return lo, hi
    if rule == "no_data":
        return None, hi  # today's figure is MFN without preferences: an upper bound
    mfn = c.base_pct
    if mfn is None:
        return None, None
    add = c.additional_pct or 0.0
    if rule == "gsp_standard":
        textile = c.hs6[:2] in spec.get("textile_chapters", [])
        best = mfn * (1 - float(spec.get("textile_cut_pct", 20)) / 100) if textile else 0.0
        return round(best + add, 2), round(mfn + add, 2)
    if rule == "unknown_range":
        return round(add, 2), round(mfn + add, 2)
    raise ValueError(f"unknown graduation rule {rule!r}")


def view(session: Session) -> GraduationOut:
    cfg = config()
    origin = str(cfg["origin"])
    markets = cfg["markets"]
    matrix = service.matrix(session, origins=[origin], markets=list(markets))
    names = {p.hs6: p for p in catalog.products()}
    exports = set(cfg.get("export_chapters", []))
    rows: list[GraduationRowOut] = []
    for c in matrix.cells:
        spec = markets.get(c.market)
        product = names.get(c.hs6)
        if spec is None or product is None or c.hs6[:2] not in exports:
            continue
        lo, hi = _today(c)
        a_lo, a_hi = after(c, spec)
        rows.append(
            GraduationRowOut(
                hs6=c.hs6, name=product.name, industry=product.industry, market=c.market,
                today_lo=lo, today_hi=hi, after_lo=a_lo, after_hi=a_hi, rule=str(spec["after"]),
                today_is_ceiling=c.is_ceiling, data_mode=c.data_mode, sources=c.sources,
            )
        )  # fmt: skip
    info = catalog.markets()
    return GraduationOut(
        origin=origin,
        as_of=matrix.as_of,
        graduation=cfg["graduation"],
        graduation_basis=" ".join(str(cfg["graduation_basis"]).split()),
        verify=bool(cfg.get("verify", True)),
        markets=[
            GraduationMarketOut(
                code=code,
                name=str(info.get(code, {}).get("name", code)),
                preference=spec.get("preference"),
                preference_until=spec.get("preference_until"),
                until_basis=spec.get("until_basis"),
                after_label=str(spec["after_label"]),
                rules_of_origin=" ".join(str(spec.get("rules_of_origin") or "").split()) or None,
            )
            for code, spec in markets.items()
        ],
        rows=sorted(rows, key=lambda r: (r.industry, r.hs6, r.market)),
    )


def market_of(country_iso2: str | None) -> str | None:
    if not country_iso2:
        return None
    code = country_iso2.upper()
    if code in config().get("eu_members", []):
        return "EUN"
    return {"US": "USA", "GB": "GBR", "JP": "JPN", "CA": "CAN"}.get(code)


def exposure(session: Session, scenario_id: UUID, scenario: str) -> ExposureOut:
    """Duty on a scenario's open orders today and after the cliff, by market. The order value
    stands in for the customs value (an estimate: freight and insurance are not added)."""
    grad = view(session)
    rate = {(r.market, r.hs6): r for r in grad.rows}
    q = (
        select(CustomerOrder.revenue_usd, Product.hs6, Organization.country_iso2)
        .join(Product, Product.id == CustomerOrder.product_id)
        .join(Organization, Organization.id == CustomerOrder.buyer_org_id)
        .where(CustomerOrder.scenario_id == scenario_id, CustomerOrder.status.in_(OPEN_ORDERS))
    )
    totals: dict[str, dict[str, Any]] = {}
    skipped = 0
    for revenue, hs6, country in session.execute(q):
        market = market_of(country)
        r = rate.get((market, hs6)) if market is not None and hs6 is not None else None
        if market is None or r is None or revenue is None:
            skipped += 1
            continue
        t = totals.setdefault(market, {"orders": 0, "revenue": 0.0, "today": [0.0, 0.0],
                                       "after": [0.0, 0.0], "unknown": 0})  # fmt: skip
        t["orders"] += 1
        t["revenue"] += float(revenue)
        if None in (r.today_lo, r.today_hi, r.after_lo, r.after_hi):
            t["unknown"] += 1
            continue
        for k, (lo, hi) in (
            ("today", (r.today_lo, r.today_hi)),
            ("after", (r.after_lo, r.after_hi)),
        ):
            t[k][0] += float(revenue) * float(lo or 0) / 100
            t[k][1] += float(revenue) * float(hi or 0) / 100
    return ExposureOut(
        scenario=scenario,
        as_of=grad.as_of,
        markets=[
            ExposureMarketOut(
                market=m,
                orders=t["orders"],
                revenue_usd=round(t["revenue"]),
                duty_today_lo_usd=round(t["today"][0]),
                duty_today_hi_usd=round(t["today"][1]),
                duty_after_lo_usd=round(t["after"][0]),
                duty_after_hi_usd=round(t["after"][1]),
                orders_unknown=t["unknown"],
            )
            for m, t in sorted(totals.items())
        ],
        orders_skipped=skipped,
        notes=[
            "Fictional buyers and orders from the scenario (synthetic); duty rates are real.",
            "Order value used as the customs value: freight and insurance not added (estimate).",
            f"'After' assumes today's book ships after the preference ends ({_ends(grad)}).",
        ],
    )


def _ends(grad: GraduationOut) -> str:
    dates = sorted({m.preference_until for m in grad.markets if m.preference_until})
    return ", ".join(d.isoformat() for d in dates) or "no preference ends"
