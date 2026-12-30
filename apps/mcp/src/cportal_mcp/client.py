"""A small read-only client for the ShipperFast REST API (A-163, ADR-022).

It only ever sends GET: there is no method here that writes, so the MCP server cannot change data
even with the full API token. Errors come back as short sentences an AI app can show a person.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_URL = "http://127.0.0.1:8000"
# Render's free tier sleeps after a quiet spell and needs up to a minute to wake (ADR-022).
DEFAULT_TIMEOUT_S = 75.0


class ApiError(Exception):
    """The API could not answer; the message is meant for the person reading the AI app."""


@dataclass(frozen=True)
class Settings:
    base_url: str = DEFAULT_URL
    token: str | None = None
    timeout_s: float = DEFAULT_TIMEOUT_S

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """Read SHIPPERFAST_API_URL, SHIPPERFAST_API_TOKEN (read-only) and SHIPPERFAST_TIMEOUT_S."""
        e = os.environ if env is None else env
        url = (e.get("SHIPPERFAST_API_URL") or DEFAULT_URL).rstrip("/")
        if not url.startswith(("http://", "https://")):
            raise ValueError("SHIPPERFAST_API_URL must start with http:// or https://")
        if url.startswith("http://") and not url.startswith(
            ("http://127.0.0.1", "http://localhost")
        ):
            raise ValueError("use https for a remote API, so the token is never sent in clear")
        timeout = float(e.get("SHIPPERFAST_TIMEOUT_S") or DEFAULT_TIMEOUT_S)
        return cls(base_url=url, token=e.get("SHIPPERFAST_API_TOKEN") or None, timeout_s=timeout)


def _detail(response: httpx.Response) -> str:
    """The API answers errors as RFC 9457 problem JSON; fall back to the status text."""
    try:
        body = response.json()
    except ValueError:
        return response.reason_phrase or "error"
    if isinstance(body, dict):
        return str(body.get("detail") or body.get("title") or response.reason_phrase)
    return response.reason_phrase or "error"


class ShipperFastApi:
    """GET-only access to `/api/v1`. `transport` lets tests swap in a fake API."""

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self.settings = settings
        headers = {"accept": "application/json", "user-agent": "cportal-mcp/0.1"}
        if settings.token:
            headers["authorization"] = f"Bearer {settings.token}"
        self._client = httpx.Client(
            base_url=settings.base_url,
            headers=headers,
            timeout=settings.timeout_s,
            transport=transport,
            follow_redirects=False,
        )

    def get(self, path: str, params: Mapping[str, Any] | None = None) -> Any:
        """GET `path` with the non-empty `params`; return the decoded JSON or raise ApiError."""
        query = {k: v for k, v in (params or {}).items() if v is not None and v != []}
        try:
            response = self._client.get(path, params=query)
        except httpx.TimeoutException as exc:
            raise ApiError(
                f"The API did not answer within {self.settings.timeout_s:.0f} s. A free-tier "
                "server may still be waking up, so try again in a minute."
            ) from exc
        except httpx.TransportError as exc:
            raise ApiError(f"Can't reach the API at {self.settings.base_url}.") from exc
        if response.status_code == 401:
            raise ApiError("The API refused the token. Check SHIPPERFAST_API_TOKEN.")
        if response.status_code == 403:
            raise ApiError("The token is read-only and this request is not a read.")
        if response.status_code == 404:
            raise ApiError(f"Not found: {_detail(response)}")
        if response.status_code >= 400:
            raise ApiError(f"The API answered {response.status_code}: {_detail(response)}")
        try:
            return response.json()
        except ValueError as exc:
            raise ApiError("The API answered with something that is not JSON.") from exc

    def close(self) -> None:
        self._client.close()
