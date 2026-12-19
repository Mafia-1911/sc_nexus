"""/trade-network (C1 on real data, A-162): Bangladesh's trade-dependency network.

Built from partner-reported UN Comtrade flows (DS-TRADE-01, mirror) and World Bank LPI
(DS-TRADE-03), with recent real disruption events (C2) in the main supplier countries. Countries,
products and sectors only: no firm is named or scored. The network is cached in the process for
10 minutes (annual data), so reads stay inside the budget after the first one.
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

from cportal_c1 import trade
from cportal_c1.trade import TradeEvent, TradeNetworkOut, TradeWhatIfIn, TradeWhatIfOut
from fastapi import APIRouter, HTTPException

from cportal_api.deps import SessionDep
from cportal_api.schemas import Envelope, Meta

router = APIRouter(tags=["trade-network"])
SOURCES = ["DS-TRADE-01", "DS-TRADE-03"]
EVENTS_S = 300.0  # recent disruption events: re-read every 5 minutes
_events: dict[str, Any] = {}


class TradeNetworkView(TradeNetworkOut):
    events: list[TradeEvent]


def _meta(rows: int, as_of: datetime | None, note: str | None = None) -> Meta:
    """Real data captured from the source and replayed (REPLAY badge), always the real world."""
    return Meta(
        mode="replay" if rows else "none",
        modes={"replay": rows} if rows else {},
        sources=SOURCES,
        as_of=as_of or datetime.now().astimezone(),
        horizon="past",
        note=note,
    )


@router.get("/trade-network", response_model=Envelope[TradeNetworkView])
def trade_network(session: SessionDep) -> Envelope[TradeNetworkView]:
    """Suppliers → inputs → Bangladesh's export sectors → markets, the concentration of each
    input, and recent real disruption events in the main supplier countries."""
    rows, net, as_of = trade.snapshot(session)
    if not rows:
        events: list[TradeEvent] = []
    elif "at" in _events and time.monotonic() - _events["at"] < EVENTS_S:
        events = _events["list"]
    else:
        countries = [s.iso3 for s in net.suppliers[:5]]  # about 80 % of the inputs
        events = [trade.event_out(e) for e in trade.events(session, countries)]
        _events.update(at=time.monotonic(), list=events)
    note = None if rows else "No trade rows yet: run `uv run ingest --replay DS-TRADE-01`."
    view = TradeNetworkView(**net.model_dump(), events=events)
    return Envelope(data=view, meta=_meta(len(rows), as_of, note))


@router.post("/trade-network/whatif", response_model=Envelope[TradeWhatIfOut])
def trade_what_if(session: SessionDep, body: TradeWhatIfIn) -> Envelope[TradeWhatIfOut]:
    """One supplier country loses part of its supply to Bangladesh for some days: the input
    value lost, who else supplies each input, and the exports of the sectors that use them."""
    rows, _net, as_of = trade.snapshot(session)
    try:
        out = trade.what_if(rows, body)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    return Envelope(data=out, meta=_meta(len(rows), as_of))
