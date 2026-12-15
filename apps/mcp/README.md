# ShipperFast MCP server (read-only)

Lets an AI app such as Claude Desktop, Cursor or VS Code ask ShipperFast questions in plain
words ("how many ships are waiting at Chattogram?", "what duty does the US charge on HS 610910
from Bangladesh?") and answer from the live API. Design and trade-offs: ADR-022.

- **Read-only:** every tool is one `GET /api/v1/…`; the client has no method that writes.
- **Runs on your computer:** the AI app starts it over stdio. Nothing new is deployed.
- **Own token:** use `API_READ_TOKEN` (GET only), never the website's `API_TOKEN`.

## Tools

| Tool | API call | Answers |
|------|----------|---------|
| `port_wait_forecast` | `/ports/{locode}/forecast` | ships waiting at the outer anchorage, P10/P50/P90 (C4) |
| `port_state` | `/ports/{locode}/state` | queues, berth occupancy, 24 h flows, mean wait, tide |
| `ships_at_port` | `/ships` | ships expected, at anchorage or at berth, with time to dock |
| `disruptions` | `/events` | disruptions from news and feeds, with confidence (C2) |
| `tariff_for_product` | `/tariffs/products/{hs6}` | duty per market and origin, with the measures (C6) |
| `shipments`, `shipment_detail` | `/shipments`, `/shipments/{id}` | planned and predicted arrival (P50/P90) |
| `critical_suppliers` | `/graph/critical` | suppliers whose loss hurts most (C1) |
| `quality_summary` | `/quality/summary` | lots, rejections, QA holds, lines in alarm (C5) |
| `daily_brief` | `/brief` | today's brief, each sentence with its source rows |
| `data_sources_health` | `/sources/health` | which sources are fresh or stale |

Every answer keeps the API's `meta.mode` (live, replay, synthetic, mixed); the model is told to
say when data is synthetic. Lists are cut to 50 items and answers to about 24k characters.

## Set up

1. On Render, add `API_READ_TOKEN` (any long random string, for example from
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`) to the API service.
2. Install [uv](https://docs.astral.sh/uv/) and clone this repository.
3. Copy `claude_desktop_config.example.json` into Claude Desktop's config (Settings → Developer
   → Edit Config), fix the path to `apps/mcp`, paste the read token, and restart the app.

Locally, `make api` then `SHIPPERFAST_API_URL=http://127.0.0.1:8000 make mcp` (no token needed
when the API runs without `API_TOKEN`).

| Variable | Default | Meaning |
|----------|---------|---------|
| `SHIPPERFAST_API_URL` | `http://127.0.0.1:8000` | API base URL; https unless localhost |
| `SHIPPERFAST_API_TOKEN` | none | the read-only token |
| `SHIPPERFAST_TIMEOUT_S` | 75 | per request; the free host can take a minute to wake |

## Check

`make mcp-check` (lint, types, 33 tests: each tool's request, bad input, error messages, size
limits and the read-only rule, through the MCP SDK's in-memory client).
