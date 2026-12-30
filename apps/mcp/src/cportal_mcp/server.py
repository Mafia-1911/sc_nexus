"""ShipperFast MCP server (A-163, ADR-022): read-only tools over the REST API, on stdio.

An AI app (Claude Desktop, Cursor, VS Code) starts this program and calls its tools. Each tool is
one GET on `/api/v1`, with the inputs checked here first and long lists cut to `MAX_ITEMS`, so a
model never receives a huge answer. Every API answer keeps its `meta` block, whose `mode` says
whether the rows are live, replay or synthetic; the server instructions tell the model to say so.

Run: `uv run --project apps/mcp cportal-mcp` (env: SHIPPERFAST_API_URL, SHIPPERFAST_API_TOKEN).
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal
from urllib.parse import quote
from uuid import UUID

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from cportal_mcp.client import ApiError, Settings, ShipperFastApi

MAX_ITEMS = 50  # longest list a tool returns; the rest is counted, not sent
MAX_CHARS = 24_000  # about 6k tokens: past this, lists are cut harder (see `_fit`)
INSTRUCTIONS = (
    "Tools for ShipperFast, a supply-chain platform for the Chattogram (port code BDCGP) to Dhaka "
    "corridor: port waits, ships, disruptions in the news, tariffs, shipments, critical "
    "suppliers and factory quality. All tools only read. Every answer has meta.mode: live, "
    "replay, synthetic or mixed. Always tell the person when the data is synthetic or mixed, "
    "and quote numbers as the tool returns them instead of estimating."
)
READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)
LOCODE = re.compile(r"^[A-Z]{5}$")
HS6 = re.compile(r"^\d{6}$")
ISO3 = re.compile(r"^[A-Z]{3}$")
SHIP_STATUS = Literal["expected", "at_anchorage", "in_port", "at_berth", "departed"]
METRIC = Literal["dominance", "downstream", "tts_gap", "risk"]


def _check(value: str, pattern: re.Pattern[str], what: str) -> str:
    v = value.strip().upper()
    if not pattern.match(v):
        raise ToolError(f"{what} looks wrong: {value!r}")
    return v


def _shrink(data: Any, limit: int = MAX_ITEMS) -> Any:
    """Cut every list longer than `limit`, noting how many items were left out."""
    if isinstance(data, list):
        head = [_shrink(x, limit) for x in data[:limit]]
        if len(data) > limit:
            head.append({"omitted": len(data) - limit})
        return head
    if isinstance(data, dict):
        return {k: _shrink(v, limit) for k, v in data.items()}
    return data


def _fit(data: Any) -> Any:
    """Shrink lists until the JSON fits MAX_CHARS, so one answer never floods the model's context.

    A tariff answer for every market and origin runs to about 40k characters; cutting each list
    to 20, 10 or 5 items keeps its shape and says how much was left out.
    """
    out = _shrink(data)
    for limit in (20, 10, 5, 2):
        if len(json.dumps(out, default=str)) <= MAX_CHARS:
            break
        out = _shrink(data, limit)
    return out


def build_server(api: ShipperFastApi) -> FastMCP:
    """The server with every tool bound to `api` (tests pass a fake transport)."""
    mcp = FastMCP("ShipperFast", instructions=INSTRUCTIONS)

    def call(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            data = api.get(path, params)
        except ApiError as exc:
            raise ToolError(str(exc)) from exc
        out = _fit(data)
        return out if isinstance(out, dict) else {"items": out}

    @mcp.tool(annotations=READ_ONLY)
    def port_wait_forecast(locode: str = "BDCGP", horizon_days: int = 7) -> dict[str, Any]:
        """How many ships will be waiting in the port's outer anchorage over the next days (C4),
        as a P10/P50/P90 range, with recent history. `locode` is the UN port code; Chattogram is
        BDCGP. Up to 14 days ahead."""
        if not 1 <= horizon_days <= 14:
            raise ToolError("horizon_days must be between 1 and 14")
        code = quote(_check(locode, LOCODE, "Port code"), safe="")
        return call(f"/api/v1/ports/{code}/forecast", {"horizon_d": horizon_days})

    @mcp.tool(annotations=READ_ONLY)
    def port_state(locode: str = "BDCGP") -> dict[str, Any]:
        """A port's latest snapshot: queues by ship type, berth occupancy, arrivals and
        departures in the last 24 h, mean wait in hours and the tide."""
        code = quote(_check(locode, LOCODE, "Port code"), safe="")
        return call(f"/api/v1/ports/{code}/state")

    @mcp.tool(annotations=READ_ONLY)
    def ships_at_port(status: list[SHIP_STATUS] | None = None, limit: int = 20) -> dict[str, Any]:
        """Ships expected at, waiting at or alongside Chattogram, each with its estimated time to
        dock and a P90. Filter by one or more statuses; at most 50 ships come back."""
        return call("/api/v1/ships", {"status": status, "limit": max(1, min(limit, MAX_ITEMS))})

    @mcp.tool(annotations=READ_ONLY)
    def disruptions(
        country: str | None = None,
        event_type: str | None = None,
        min_confidence: float = 0.5,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Supply-chain disruptions found in trade news and feeds (C2), such as strikes, port
        closures or storms, each with severity, expected duration and a confidence from 0 to 1.
        `country` is an ISO 3166 alpha-3 code such as BGD."""
        if not 0 <= min_confidence <= 1:
            raise ToolError("min_confidence must be between 0 and 1")
        iso = _check(country, ISO3, "Country code") if country else None
        return call(
            "/api/v1/events",
            {
                "country": iso,
                "type": event_type,
                "min_conf": min_confidence,
                "limit": max(1, min(limit, MAX_ITEMS)),
            },
        )

    @mcp.tool(annotations=READ_ONLY)
    def tariff_for_product(
        hs6: str, markets: list[str] | None = None, origins: list[str] | None = None
    ) -> dict[str, Any]:
        """Import duty for a product (C6) by its 6-digit HS code, for each market and origin,
        with the measure behind each rate. Unresolved cases come back as ranges, never guesses.
        Markets and origins are ISO alpha-3 codes such as USA or BGD; pass them to get every
        line, because an answer for all markets is cut to fit."""
        code = quote(_check(hs6, HS6, "HS code"), safe="")
        m = [_check(x, ISO3, "Market code") for x in markets or []]
        o = [_check(x, ISO3, "Origin code") for x in origins or []]
        return call(f"/api/v1/tariffs/products/{code}", {"market": m, "origin": o})

    @mcp.tool(annotations=READ_ONLY)
    def shipments(active_only: bool = True, limit: int = 20) -> dict[str, Any]:
        """Shipments on the corridor: status, transport modes, planned arrival and the predicted
        arrival as P50 and P90."""
        return call(
            "/api/v1/shipments",
            {"active": active_only, "limit": max(1, min(limit, MAX_ITEMS))},
        )

    @mcp.tool(annotations=READ_ONLY)
    def shipment_detail(shipment_id: str) -> dict[str, Any]:
        """One shipment by its id (a UUID from `shipments`): legs, planned and predicted arrival."""
        try:
            sid = UUID(shipment_id.strip())
        except ValueError as exc:
            raise ToolError(f"Shipment id looks wrong: {shipment_id!r}") from exc
        return call(f"/api/v1/shipments/{sid}")

    @mcp.tool(annotations=READ_ONLY)
    def critical_suppliers(
        metric: METRIC = "risk", industry: str | None = None, limit: int = 10
    ) -> dict[str, Any]:
        """The suppliers whose loss would hurt the supply network most (C1). `metric` is risk,
        dominance, downstream reach or tts_gap (time to survive minus time to recover);
        `industry` is garments or pharma."""
        return call(
            "/api/v1/graph/critical",
            {"metric": metric, "industry": industry, "limit": max(1, min(limit, MAX_ITEMS))},
        )

    @mcp.tool(annotations=READ_ONLY)
    def quality_summary() -> dict[str, Any]:
        """Quality Lab summary (C5): lots inspected, rejections, QA holds, orders at risk and
        production lines in alarm."""
        return call("/api/v1/quality/summary")

    @mcp.tool(annotations=READ_ONLY)
    def daily_brief() -> dict[str, Any]:
        """Today's brief: port state, disruptions and tariff changes, each sentence with the rows
        it cites."""
        return call("/api/v1/brief")

    @mcp.tool(annotations=READ_ONLY)
    def data_sources_health() -> dict[str, Any]:
        """The data sources the platform depends on, with their age; stale ones come first."""
        return call("/api/v1/sources/health")

    return mcp


def main() -> None:
    """Entry point for an AI app: read the env, then serve on stdio until the app closes."""
    api = ShipperFastApi(Settings.from_env())
    try:
        build_server(api).run("stdio")
    finally:
        api.close()


if __name__ == "__main__":
    main()
