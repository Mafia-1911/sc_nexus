# Architecture decision records

Template: `docs/brief/07-decisions.md` §3. Status values: proposed, accepted, superseded.

| ADR | Title | Status |
|---|---|---|
| [ADR-001](ADR-001-modular-monolith-with-one-package-per-capability.md) | Modular monolith with one package per capability | accepted |
| [ADR-002](ADR-002-postgres-16-postgis-pgvector-as-the-single-store.md) | Postgres 16 + PostGIS + pgvector as the single store | accepted |
| [ADR-003](ADR-003-ais-history-and-raw-payloads-in-parquet-duckdb-only-recent-d.md) | AIS history and raw payloads in Parquet + DuckDB; only recent data in Postgres | accepted |
| [ADR-004](ADR-004-apscheduler-outbox-listennotify-jobs-table.md) | APScheduler + outbox + LISTEN/NOTIFY; jobs table | accepted |
| [ADR-005](ADR-005-cpu-inference-training-in-free-notebooks.md) | CPU inference; training in free notebooks | accepted |
| [ADR-006](ADR-006-maplibre-gl-free-tiles-deck.gl-overlays.md) | MapLibre GL + free tiles; deck.gl overlays | accepted |
| [ADR-007](ADR-007-corridor-graph-from-the-geofabrik-extract-first-valhalla-onl.md) | Corridor graph from the Geofabrik extract first; Valhalla only on a measured gap | accepted |
| [ADR-008](ADR-008-llm-provider-interface-local-only.md) | LLM provider interface: local only | accepted |
| [ADR-009](ADR-009-synthetic-world-and-chattogram-port-des-calibrated-to-real-m.md) | Synthetic world and Chattogram port DES, calibrated to real marginals | accepted |
| [ADR-010](ADR-010-connector-modes-live-replay-and-synthetic-through-the-same-p.md) | Connector modes live, replay and synthetic through the same parsers | accepted |
| [ADR-011](ADR-011-two-strikes-fallback-per-source.md) | Two-strikes fallback per source | accepted |
| [ADR-012](ADR-012-lineage-time-and-point-in-time-features.md) | Lineage, time and point-in-time features | accepted |
| [ADR-013](ADR-013-local-osm-extraction-instead-of-overpass.md) | Local OSM extraction instead of Overpass | accepted |
| [ADR-014](ADR-014-name-packs-and-the-brand-variable.md) | Name packs and the brand variable | accepted |
| [ADR-015](ADR-015-web-app-next-16-cache-components-typed-client-live-socket.md) | Web app: Next.js 16 with Cache Components, a typed server client and a live socket | accepted |
| [ADR-016](ADR-016-c1-dependency-analytics-lp-cascade-transparent-baseline.md) | C1 as structural analytics, an LP and a cascade, with a transparent baseline | accepted |
| [ADR-017](ADR-017-c2-grounded-rules-first-llm-second-opinion.md) | C2 as grounded rules first, a local LLM as a second opinion, Nexus for buffers | accepted |
| [ADR-018](ADR-018-c3-own-road-graph-monte-carlo-chains-pareto.md) | C3 on our own OSM road graph, Monte Carlo mode chains and a Pareto filter | accepted |
| [ADR-019](ADR-019-c4-gfw-labels-point-in-time-cqr-rsf-replay.md) | C4 on GFW port-visit labels, point-in-time features, CQR, a survival forest and an honest replay | accepted |
| [ADR-020](ADR-020-c5-dinov2-onnx-few-zero-shot-aql-betabinomial.md) | C5 on DINOv2-S patches (ONNX, CPU), few- and zero-shot scoring, ISO 2859-1 lots and a beta-binomial lot risk | accepted |
| [ADR-021](ADR-021-c6-tariff-monitor-versioned-measures-snapshot-diffs.md) | C6 tariff monitor as its own capability package, with versioned measures, snapshot diffs and a precomputed rate matrix | accepted |
| [ADR-022](ADR-022-read-only-mcp-server-over-the-api.md) | A read-only MCP server over the REST API, run on stdio by the AI app, with its own read token | accepted |
