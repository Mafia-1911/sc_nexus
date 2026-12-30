# ADR-022: A read-only MCP server over the REST API, run on stdio by the AI app, with its own read token

Status: accepted   Date: 2026-12-15   Deciders: user (A-163, "Build it", 2026-12-15)

**Context:** The CloudCamp portal scores MCP servers the team built (about 9 Pre-Judgment and 8
Submission points, `docs/SUBMISSION.md`). An MCP server lets an AI app (Claude Desktop, Cursor,
VS Code) call tools; here the useful tools are the questions the website already answers. The
deployed API (A-120) accepts one shared token that only the website's server holds; the Render
host has 512 MB and sleeps after 15 minutes idle. D-06 asks for an ADR for any new service.

**Decision:**
- **App `apps/mcp`** (`cportal_mcp`, script `cportal-mcp`), written with the official MCP Python
  SDK (`mcp`, MIT) and httpx. It is a **standalone uv project, not a workspace member**: it
  imports no other Cportal package (a test enforces it) and installs in seconds without the ML
  stack. A side effect: relocking the root workspace needs the PyTorch index (A-160), which this
  app does not.
- **Tools are API calls, not database reads:** 11 tools, each one `GET /api/v1/…` (port wait
  forecast, port state, ships at port, disruptions, tariff for a product, shipments, one
  shipment, critical suppliers, quality summary, daily brief, data sources health). The client
  has no method that writes. Each tool carries `readOnlyHint` and checks its inputs (port code,
  HS6, ISO3, UUID, ranges) before any request.
- **Transport: stdio only.** The AI app starts the program on the user's computer; nothing new
  is deployed and the Render host's memory is untouched.
- **Authentication: a second token, `API_READ_TOKEN`.** The API middleware accepts it for GET
  and HEAD only and answers 403 to anything else; it never turns the gate on by itself. It can
  be given to a teammate's AI app and rotated without touching the website's `API_TOKEN`. The
  server sends it as a bearer token, refuses plain http to anything but localhost, and does not
  follow redirects.
- **Answers stay honest and small:** the API's `meta` block (data mode live, replay, synthetic
  or mixed) is passed through, and the server instructions tell the model to say when data is
  synthetic. Lists are cut to 50 items and whole answers to about 24k characters, noting what
  was left out. Timeouts are 75 s because the free host can take a minute to wake.

**Alternatives:**
- Streamable HTTP on Render: one URL for everyone, but it needs OAuth to be safe and adds a
  second process to a 512 MB host. Rejected for now; the tools would not change.
- Tools that read Postgres directly: faster, but they would need database credentials on a
  laptop and would bypass the API's data-mode rules. Rejected.
- Reusing `API_TOKEN`: gives write access and cannot be revoked separately. Rejected.

**Consequences:** One more token to set on Render (`API_READ_TOKEN`, optional). `make mcp-check`
runs the app's lint, types and 33 tests and is part of `make check`. Verified on 2026-12-15
against the API on a local seeded database over real stdio; not yet verified against the
deployed API (needs the read token on Render) or inside Claude Desktop. The port wait forecast
returns the API's 404 until C4 has been trained for the port.
