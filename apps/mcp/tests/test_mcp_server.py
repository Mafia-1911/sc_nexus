"""A-163, ADR-022: the MCP server's tools, against a fake API and over the MCP protocol."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from cportal_mcp.client import ApiError, Settings, ShipperFastApi
from cportal_mcp.server import MAX_CHARS, MAX_ITEMS, build_server
from mcp.shared.memory import create_connected_server_and_client_session

META = {"mode": "synthetic", "as_of": "2026-12-15T00:00:00Z"}
SHIPMENT = "3f2b8c1e-6a4d-4b7e-9c0f-1d2e3f4a5b6c"

# Every tool, with arguments, and the request it must make (path and query items).
CASES: list[tuple[str, dict[str, Any], str, set[tuple[str, str]]]] = [
    ("port_wait_forecast", {}, "/api/v1/ports/BDCGP/forecast", {("horizon_d", "7")}),
    ("port_state", {"locode": "bdcgp"}, "/api/v1/ports/BDCGP/state", set()),
    (
        "ships_at_port",
        {"status": ["at_anchorage", "at_berth"], "limit": 500},
        "/api/v1/ships",
        {("status", "at_anchorage"), ("status", "at_berth"), ("limit", "50")},
    ),
    (
        "disruptions",
        {"country": "bgd", "min_confidence": 0.7},
        "/api/v1/events",
        {("country", "BGD"), ("min_conf", "0.7"), ("limit", "20")},
    ),
    (
        "tariff_for_product",
        {"hs6": "610910", "markets": ["usa"]},
        "/api/v1/tariffs/products/610910",
        {("market", "USA")},
    ),
    ("shipments", {}, "/api/v1/shipments", {("active", "true"), ("limit", "20")}),
    ("shipment_detail", {"shipment_id": SHIPMENT}, f"/api/v1/shipments/{SHIPMENT}", set()),
    (
        "critical_suppliers",
        {"industry": "garments"},
        "/api/v1/graph/critical",
        {("metric", "risk"), ("industry", "garments"), ("limit", "10")},
    ),
    ("quality_summary", {}, "/api/v1/quality/summary", set()),
    ("daily_brief", {}, "/api/v1/brief", set()),
    ("data_sources_health", {}, "/api/v1/sources/health", set()),
]


class FakeApi:
    """Records each request and answers with `reply(request)`."""

    def __init__(self, reply: Callable[[httpx.Request], httpx.Response] | None = None) -> None:
        self.requests: list[httpx.Request] = []
        self._reply = reply or (lambda r: httpx.Response(200, json={"data": [], "meta": META}))

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self._reply(request)

    def api(self, token: str | None = "read-token") -> ShipperFastApi:
        settings = Settings(base_url="https://api.example", token=token, timeout_s=5)
        return ShipperFastApi(settings, transport=httpx.MockTransport(self))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def _call(fake: FakeApi, tool: str, args: dict[str, Any]) -> Any:
    async with create_connected_server_and_client_session(build_server(fake.api())) as client:
        return await client.call_tool(tool, args)


@pytest.mark.anyio
async def test_lists_every_tool_as_read_only() -> None:
    async with create_connected_server_and_client_session(build_server(FakeApi().api())) as c:
        init_tools = (await c.list_tools()).tools
    assert {t.name for t in init_tools} == {name for name, *_ in CASES}
    for t in init_tools:
        assert t.annotations is not None and t.annotations.readOnlyHint, t.name
        assert t.annotations.destructiveHint is False, t.name
        assert t.description and len(t.description) > 40, t.name


@pytest.mark.anyio
@pytest.mark.parametrize(("tool", "args", "path", "query"), CASES)
async def test_each_tool_makes_one_get(
    tool: str, args: dict[str, Any], path: str, query: set[tuple[str, str]]
) -> None:
    fake = FakeApi()
    result = await _call(fake, tool, args)
    assert not result.isError, result.content
    [req] = fake.requests
    assert req.method == "GET"
    assert req.url.path == path
    assert set(req.url.params.multi_items()) == query
    assert req.headers["authorization"] == "Bearer read-token"
    assert result.structuredContent["meta"]["mode"] == "synthetic"  # the badge reaches the model


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("port_state", {"locode": "../../admin"}),
        ("port_wait_forecast", {"horizon_days": 30}),
        ("tariff_for_product", {"hs6": "61091"}),
        ("tariff_for_product", {"hs6": "610910", "markets": ["United States"]}),
        ("disruptions", {"min_confidence": 2}),
        ("disruptions", {"country": "BD"}),
        ("shipment_detail", {"shipment_id": "1; DROP TABLE"}),
        ("critical_suppliers", {"metric": "cheapest"}),
        ("ships_at_port", {"status": ["sunk"]}),
    ],
)
async def test_bad_input_never_reaches_the_api(tool: str, args: dict[str, Any]) -> None:
    fake = FakeApi()
    result = await _call(fake, tool, args)
    assert result.isError
    assert fake.requests == []


@pytest.mark.anyio
async def test_long_lists_are_cut() -> None:
    rows = [{"i": i} for i in range(MAX_ITEMS + 25)]
    fake = FakeApi(lambda r: httpx.Response(200, json={"data": rows, "meta": META}))
    result = await _call(fake, "data_sources_health", {})
    data = result.structuredContent["data"]
    assert len(data) == MAX_ITEMS + 1 and data[-1] == {"omitted": 25}


@pytest.mark.anyio
async def test_big_answers_fit_the_budget() -> None:
    """A wide answer (like a tariff for every market) is cut until it fits, keeping its shape."""
    markets = [
        {"market": f"M{m}", "lines": [{"note": "x" * 200} for _ in range(30)]} for m in range(8)
    ]
    fake = FakeApi(lambda r: httpx.Response(200, json={"data": {"markets": markets}, "meta": META}))
    result = await _call(fake, "tariff_for_product", {"hs6": "610910"})
    assert len(json.dumps(result.structuredContent)) <= MAX_CHARS
    first = result.structuredContent["data"]["markets"][0]
    assert first["lines"][-1]["omitted"] > 0 and result.structuredContent["meta"] == META


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "says"),
    [
        (401, "refused the token"),
        (403, "read-only"),
        (404, "Not found: no such port"),
        (503, "503: no such port"),
    ],
)
async def test_api_errors_become_plain_sentences(status: int, says: str) -> None:
    problem = {"title": "Error", "detail": "no such port"}
    fake = FakeApi(lambda r: httpx.Response(status, json=problem))
    result = await _call(fake, "port_state", {})
    assert result.isError
    assert says in result.content[0].text


def test_timeout_and_unreachable_are_explained() -> None:
    def slow(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ApiError, match="waking up"):
        FakeApi(slow).api().get("/api/v1/brief")
    with pytest.raises(ApiError, match="Can't reach"):
        FakeApi(down).api().get("/api/v1/brief")


def test_no_token_sends_no_header() -> None:
    fake = FakeApi()
    fake.api(token=None).get("/api/v1/brief")
    assert "authorization" not in fake.requests[0].headers


def test_settings_from_env() -> None:
    s = Settings.from_env(
        {"SHIPPERFAST_API_URL": "https://api.example/", "SHIPPERFAST_API_TOKEN": "t"}
    )
    assert (s.base_url, s.token) == ("https://api.example", "t")
    assert Settings.from_env({}).base_url == "http://127.0.0.1:8000"
    with pytest.raises(ValueError, match="https"):
        Settings.from_env({"SHIPPERFAST_API_URL": "http://api.example"})
    with pytest.raises(ValueError, match="http"):
        Settings.from_env({"SHIPPERFAST_API_URL": "ftp://api.example"})


def test_client_has_no_write_method() -> None:
    """Read-only by construction: the client offers GET and nothing that writes."""
    public = {n for n in vars(ShipperFastApi) if not n.startswith("_")}
    assert public == {"get", "close"}
    src = Path(__file__).parents[1] / "src" / "cportal_mcp"
    code = "\n".join(p.read_text() for p in src.glob("*.py"))
    assert not re.search(r"\.(post|put|patch|delete|request)\(", code)


def test_imports_no_other_cportal_package() -> None:
    """ADR-022: an API client only, so it never reaches into the database or the models."""
    src = Path(__file__).parents[1] / "src" / "cportal_mcp"
    for p in src.glob("*.py"):
        for name in re.findall(r"^(?:from|import) (cportal_\w+)", p.read_text(), re.M):
            assert name == "cportal_mcp", f"{p.name} imports {name}"


def test_config_example_is_valid_json() -> None:
    path = Path(__file__).parents[1] / "claude_desktop_config.example.json"
    server = json.loads(path.read_text())["mcpServers"]["shipperfast"]
    assert server["args"][-1] == "cportal-mcp"
    assert set(server["env"]) == {"SHIPPERFAST_API_URL", "SHIPPERFAST_API_TOKEN"}
