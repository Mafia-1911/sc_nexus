"""FastAPI app: `/api/v1` REST, `/ws/live`, `/health` (02 §3, 04 §7).

Run: `uv run uvicorn cportal_api.main:app --reload`.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import os
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Any

from cportal_core import __version__
from cportal_core.db import engine
from cportal_core.names import brand_name, load_pack
from fastapi import APIRouter, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from cportal_api.deps import SessionDep
from cportal_api.live import positions_snapshot
from cportal_api.routers import (
    brief,
    dwell,
    events,
    graph,
    kpis,
    network,
    port_live,
    ports,
    quality,
    quality_ai,
    routes,
    scenarios,
    ships,
    sources,
    tariffs,
    trade_network,
    traffic,
)
from cportal_api.schemas import BrandOut, Problem

PROBLEM = "application/problem+json"
# Answer without the API token: the landing JSON and the uptime probe (Render, compose).
PUBLIC_PATHS = frozenset({"/", "/health"})
# What API_READ_TOKEN may do (A-163).
READ_METHODS = frozenset({"GET", "HEAD"})


def _problem(status: int, title: str, detail: str | None, request: Request) -> JSONResponse:
    body = Problem(title=title, status=status, detail=detail, instance=str(request.url.path))
    return JSONResponse(body.model_dump(), status_code=status, media_type=PROBLEM)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    threading.Thread(target=routes.warm, name="c3-warm", daemon=True).start()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        lifespan=lifespan,
        title=f"{brand_name()} API",
        version=__version__,
        description=(
            f"Cportal ({brand_name()}) API. Every data response carries `meta` with the data "
            "mode (live, replay, synthetic): synthetic rows are never presented as real."
        ),
        responses={404: {"model": Problem}, 422: {"model": Problem}},
    )
    token = os.environ.get("API_TOKEN")
    # A second, read-only token for the MCP server (A-163, ADR-022): it opens GET and HEAD only,
    # so it can be handed to a teammate's AI app and revoked without touching the website's token.
    read_token = os.environ.get("API_READ_TOKEN")
    if token:  # the deployed API (A-120): only the website's server, which holds the token

        @app.middleware("http")
        async def require_token(request: Request, call_next: Any) -> Any:
            given = request.headers.get("authorization", "")
            if request.url.path in PUBLIC_PATHS or hmac.compare_digest(given, f"Bearer {token}"):
                return await call_next(request)
            if read_token and hmac.compare_digest(given, f"Bearer {read_token}"):
                if request.method in READ_METHODS:
                    return await call_next(request)
                return _problem(403, "Forbidden", "the read-only token allows GET only", request)
            return _problem(401, "Unauthorized", "missing or wrong API token", request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_problem(request: Request, exc: HTTPException) -> JSONResponse:
        titles = {404: "Not Found", 501: "Not Implemented", 400: "Bad Request"}
        return _problem(
            exc.status_code, titles.get(exc.status_code, "Error"), str(exc.detail), request
        )

    @app.exception_handler(RequestValidationError)
    async def validation_problem(request: Request, exc: RequestValidationError) -> JSONResponse:
        detail = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return _problem(422, "Unprocessable Entity", detail, request)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        """Public landing JSON for the deployed API: name, version and where to look next."""
        return {
            "name": brand_name(),
            "status": "running",
            "version": __version__,
            "health": "/health",
            "docs": "/docs",
            "api": "/api/v1",
        }

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        try:
            with engine().connect() as conn:
                conn.execute(text("select 1"))
            db = "ok"
        except Exception as exc:  # report, don't crash the probe
            db = f"down: {type(exc).__name__}"
        return {"status": "ok" if db == "ok" else "degraded", "db": db, "version": __version__}

    api = APIRouter(prefix="/api/v1")

    @api.get("/meta", response_model=BrandOut, tags=["meta"])
    def meta_info() -> BrandOut:
        pack = load_pack()
        return BrandOut(
            brand=brand_name(),
            name_pack=pack.pack,
            banner=pack.banner if pack.has_real_names else None,
            has_real_names=pack.has_real_names,
            version=__version__,
        )

    routers = (
        sources,
        scenarios,
        ports,
        dwell,
        quality,
        quality_ai,
        events,
        graph,
        routes,
        network,
        kpis,
        ships,
        traffic,
        port_live,
        brief,
        tariffs,
        trade_network,
    )
    for module in routers:
        router = module.router
        api.include_router(router)
    app.include_router(api)

    @app.websocket("/ws/live")
    async def live(ws: WebSocket, session: SessionDep, scenario: str = "baseline") -> None:
        """Vessel positions for one scenario, pushed when the replay clock moves, at most once a
        second (02 §10). Real AIS would arrive the same way; today the worker's replay feeds it."""
        await ws.accept()
        await ws.send_text(json.dumps({"type": "hello", "brand": brand_name()}))
        last_ts: str | None = None
        try:
            while True:
                payload = await asyncio.to_thread(positions_snapshot, scenario, session)
                session.close()  # the pool's connection goes back between ticks
                if payload["ts"] != last_ts:
                    last_ts = payload["ts"]
                    await ws.send_text(json.dumps(payload, default=str))
                # Wait for the next tick by listening: a closed browser ends the loop even when
                # the replay clock is still (no sends), instead of holding a session forever.
                with suppress(TimeoutError):
                    await asyncio.wait_for(ws.receive_text(), timeout=1.0)
        except (WebSocketDisconnect, RuntimeError):
            return

    @app.get("/api/v1/live", tags=["ports"])
    def live_snapshot(session: SessionDep, scenario: str = "baseline") -> dict[str, Any]:
        """The same positions message as `/ws/live`, once: for hosts without WebSockets to the
        browser (the deployed site polls it through its own server, A-117)."""
        return json.loads(json.dumps(positions_snapshot(scenario, session), default=str))

    return app


app = create_app()
