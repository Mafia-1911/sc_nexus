# CloudCamp submission: criteria, where we stand, and text to paste

Prepared 2026-12-15 for the CloudCamp Bangladesh portal (cloudcampbd.com, "The Infinity AI
Buildfest"). Submitting on the portal is the team's job; this file only prepares it.

## 1. Where the criteria come from

The saved portal page in the upload is only the loading screen, and the zip holds only the app
shell. The scoring code is in the portal's public JavaScript, read on 2026-12-15:

| File on cloudcampbd.com/assets/ | What it holds |
|---|---|
| `SubmissionDetail-D4Y1AdT0.js` | **Submission Score**, 215 points, tiers, Submit Checklist |
| `event-settings-DN1N03xy.js` | **Pre-Judgment Score** default rules (127), shown as /100 |
| `AIUsageSection-t5IpESQW.js`, `DataLifecycleSection-Dq7w2VPR.js` | form fields and option lists |
| `submission-validation-ByW42TjJ.js` | required-field check (Ready to Submit) |
| `RubricGuide-sEjBFcIs.js` | judges' rubric: loaded per event at run time, **not readable** here |

Caveats: the files are minified and were read through a summarising fetch, so treat point values
as close but not guaranteed. The event can override the Pre-Judgment defaults. The judges'
rubric (weighted, normalised to 0–100) is separate from both scores and is not known.

## 2. How the two scores work

**Submission Score (215; Master ≥ 161, Architected ≥ 111, Functional ≥ 61, else Surface):**

| Block | Max | What earns it |
|---|---|---|
| Story | 30 | Pitch 5 (full at 80 chars), public summary 5 (150), problem 10 (200), solution 10 (200); linear in length |
| Proof | 25 | YouTube 10, demo link 7, GitHub 4, Figma 2 + Facebook video 1 + other link 1 (max 4) |
| AI-Native Build | 110 | prompt usage 10 and token optimisation 10 (50 chars); LLMs 3 each (max 15) + comments 5; RAG methods 3 each (max 12) + comments 5; MCP max 20 (5 if used, details 3, 3 per server built, 1 per server used, 2 if a built server is reused); open-source tools 8, agent frameworks 7, fine-tuning 5, evaluation 7, guardrails 6 (40 chars each) |
| Data Lifecycle | 25 | counts: source types ≤ 5, acquisition ≤ 4, formats ≤ 3, storage ≤ 4, viz tools ≤ 3, ML methods ≤ 4; governance notes 2 (60 chars) |
| Ready to Submit | 25 | share of required fields filled |
| Bonus (outside 215) | 23 | frontend AI tools ≤ 5, workflow automation ≤ 4, local runtimes ≤ 6, local models 2 each ≤ 8 |

The governance-notes 2 points look unreachable: the score reads `governance_notes`, but no form
field writes it (the form's section 10 writes `data_quality`, `privacy_compliance`, …).

**Pre-Judgment Score (/100, "submission richness"; may become the phase's preliminary score):**
earned ÷ max over many small rules. The ones worth most: problem and solution 10 each (tiers at
100 / 300 / 500 / **800** chars), public summary 3 (**500** chars), YouTube 10 (valid video ID),
GitHub 2 (valid owner/repo URL), prompt library 5, LLMs 5 + 15, RAG 5 + 12 + named techniques
(contextual RAG 5, variable chunking 3, both 3, GraphRAG 5), prompt usage 5 (**300** chars) + 10,
token optimisation 3 + 10, AI-DLC frameworks 8 + 3 + notes 3 + 4, token-optimisation tools 6 + 4,
agentic frameworks 6 + 5, MCP servers built 3 + 10, used 3 + 5, graph DB 5, vector DB 3,
lakehouse 3, tunnelling tools 4, team size 5, a member from outside Bangladesh 1, a woman on the
team 1, and about 60 short-text rules of 1–3 points each across the AI and Data tabs.

## 3. Criterion by criterion

Status: **Yes** = the project does it and the portal just needs the text; **Team** = only the
team can do it; **Gap** = the project does not do it today.

| # | Criterion | Portal asks for | Status | Evidence in the repo | What to do |
|---|---|---|---|---|---|
| 1 | Project name | name | Yes | README: ShipperFast | Paste §4.1 |
| 2 | Pitch | one line; 80+ chars | Yes | `docs/VIDEO_PITCH.md` | Paste §4.1 |
| 3 | Public summary | 150+ chars (500+ for Pre-Judgment) | Yes | README, AGENTS.md §1 | Paste §4.1 (≈ 770 chars) |
| 4 | Domain, challenge | pick from lists | Team | — | Pick the logistics / supply-chain options |
| 5 | Problem statement | 200+ chars (800+ for Pre-Judgment) | Yes | `docs/VIDEO_PITCH.md` 0:00–0:30, brief 01-product | Paste §4.2 (≈ 1,000 chars) |
| 6 | Solution | 200+ chars (800+) | Yes | handoff §1, capability table | Paste §4.2 (≈ 1,100 chars) |
| 7 | YouTube video | a valid YouTube link | **Team** | script ready: `docs/VIDEO_PITCH.md`, `docs/VIDEO_SCRIPT_180S.md` | Record, upload (unlisted works), paste the link: +10 on both scores |
| 8 | Demo link | URL | Yes | https://shipper-fast.vercel.app (`docs/STATUS.md`) | Paste; wake the API first (Render sleeps after 15 min) |
| 9 | GitHub repo | github.com/owner/repo | Team | Rafee-M/sc_nexus and Mafia-1911/sc_nexus exist | Paste the repo judges can open (public, or give them access) |
| 10 | Figma, Facebook video | links | Gap | no Figma file | Skip (2 + 1 points) unless you have them |
| 11 | Other links | URLs (≤ 3 count) | Yes | API health URL, docs on GitHub | Paste §4.3 |
| 12 | Prompt usage | how prompts are designed and versioned | Yes | `docs/PROMPTS.md` P-01 | Paste §4.4 |
| 13 | Token optimisation | caching, trimming, smaller models… | Yes | rules first, LLM on top-K only; snippet only; JSON schema; `num_ctx` 2048 | Paste §4.4; tick the tools listed there |
| 14 | LLMs / models used | list + notes | Yes | Qwen3 4B (default), Llama 3.1 8B (evaluated), DINOv2, AnomalyCLIP/CLIP; Claude for coding | Tick and add §4.4 |
| 15 | Retrieval & RAG | methods + notes | **Gap** | no retrieval; `article.embedding` (pgvector, 384-d, HNSW index) exists but is never filled | Do not tick methods. Option: build hybrid news search (question B) |
| 16 | MCP built / used | servers, tools, transport, reuse | Met (A-163) | `apps/mcp`: read-only stdio server, 11 tools over the API, ADR-022 | Paste §4.9; tick a client or host only once the team has connected it |
| 17 | Open-source tools | 40+ chars | Yes | `pyproject.toml`, `apps/web/package.json` | Paste §4.4 |
| 18 | Agent frameworks | 40+ chars (80+) | Yes, honestly | no agent framework in the product; coding agents built it | Paste §4.4 (says so plainly) |
| 19 | Fine-tuning | 40+ chars (80+) | Yes, honestly | no LLM fine-tuning; C4 trains LightGBM quantile models; C5 few-shot on frozen DINOv2 | Paste §4.4 |
| 20 | Evaluation | 40+ chars (80+) | **Strong** | every model card has a baseline and a time-based holdout | Paste §4.4 |
| 21 | Guardrails, safety | 40+ chars (80+) | Yes | grounding rule, synthetic badges, local-only LLM, server-side keys | Paste §4.4 |
| 22 | Frontend AI builders | multi-select | Team | not recorded in the repo | Tick only tools the team used (Lovable, v0, Cursor…) |
| 23 | Workflow automation | multi-select | Yes (custom) | APScheduler + Postgres outbox with LISTEN/NOTIFY (ADR-004) | Add as custom; do not tick n8n etc. |
| 24 | Local runtimes, models | multi-select | Yes | Ollama; qwen3:4b, llama3.1:8b | Tick `ollama`, `qwen`, `llama3` |
| 25 | Agentic frameworks | multi-select | Team | none in the product | Optional custom "Claude Code (coding agent)" if the team counts it |
| 26 | AI-DLC frameworks + notes | multi-select, 80–100+ chars | Yes | `AGENTS.md`, `CLAUDE.md`, ADRs, gates G0–G3, skills | Tick `agents_md`, `claude_skills`; paste §4.4 notes |
| 27 | /docs module | live public /docs page with admin controls | **Gap** | none (API `/docs` is token-gated) | Recommended but not scored; see question C |
| 28 | Data sources | types + details | Yes | 68 sources in `config/sources.yaml`, 43 verified | Tick and paste §4.5 |
| 29 | Acquisition | methods + details | Yes | REST, WebSocket (AIS), RSS, CPA pages (polite scraper), scheduled jobs, LLM extraction | Tick and paste §4.5 |
| 30 | Formats, parsing, cleaning, schema | lists + 30–50 chars each | Yes | parsers per source, Pydantic records, JSON Schema from probes | Paste §4.5 |
| 31 | Storage | targets + details | Yes | Postgres 16 + PostGIS (ADR-002). ADR-003 plans Parquet + DuckDB for AIS history, but no code writes or reads Parquet yet | Tick relational only; vector, warehouse, lakehouse and graph are not used (pgvector is installed but no vectors are stored) |
| 32 | Visualisation | tools | Yes (custom) | MapLibre GL, Sigma.js + graphology, own SVG charts | Add as custom entries |
| 33 | Insights / ML methods | methods + details | Yes | LightGBM, conformal intervals, survival, anomaly detection, beta-binomial, rules | Tick and paste §4.5 |
| 34 | Pipelines, streaming, outbound | text | Yes | worker schedule, outbox, AIS WebSocket, `{data, meta}` REST API, OpenAPI | Paste §4.5 |
| 35 | Quality, privacy, lineage, cost | text 50–80 chars | Yes | lineage columns (ADR-012), two-strikes fallback, contract tests, 300 ms budget | Paste §4.5 |
| 36 | Tunnelling tools | multi-select | Team | not in the repo | Tick only if used (ngrok, Cloudflare Tunnel…) |
| 37 | Tooling / IDE | IDE, frameworks, deployment, memory files | Yes | `CLAUDE.md`, `AGENTS.md`, `render.yaml`, `scripts/deploy_vercel.sh` | Paste §4.6 |
| 38 | Data & AI provenance | sources, models, responsible AI | Yes | source cards, model cards, licences (NC flagged) | Paste §4.6 |
| 39 | MCP usage (provenance) | servers, tools, permissions | Partly met | as #16; the servers the team used while coding are theirs to list | Paste the permissions line in §4.9 |
| 40 | Prompt library | at least one prompt | Yes | `docs/PROMPTS.md` | Add P-01 at least; P-02…P-05 too |
| 41 | Team | members (5 count), outside-Bangladesh member, woman on team | Team | — | Add every member with a complete profile |

## 4. Text to paste

Character counts are approximate; each one clears the Pre-Judgment top tier where it has one.

### 4.1 Basics

**Project name:** ShipperFast (Supply Chain Nexus)

**Pitch:** An AI control tower for Bangladesh's Chattogram–Dhaka corridor that tells garment and
pharma exporters when each order will really arrive, what is at risk, and what to do, with the
evidence behind every answer.

**Public summary:** ShipperFast turns ships, ports, suppliers, trade news, factory quality and
tariffs into decisions for Bangladesh's export corridor from Chattogram port to the Dhaka
factory clusters. Six capabilities feed one control tower: a supplier risk graph that finds
single points of failure, trade-news intelligence that turns articles into grounded disruption
events, a route planner for road, rail and barge with on-time probabilities, port dwell
forecasts with P10/P50/P90 bands, defect intelligence from product images, and a tariff monitor
for the EU, UK, US, Japan and Canada. A Nexus layer fuses them into scenarios, recommendations
and shipment tracking. Every model is evaluated against a simple baseline, every number shows
its source, and synthetic data is always badged.

### 4.2 Story

**Problem statement:** A garment factory in Gazipur can finish an order on time and still miss
its ship. Bangladesh's garments and medicines leave mostly through one port, Chattogram, and
the road, rail and river links to Dhaka. Most ships wait a few hours, but a long tail waits
days, and a cyclone, a hartal or an Eid truck ban can stall the whole corridor. Exporters'
logistics teams find out late, usually by phone, after the buffer is gone. The signals that
would warn them exist but are scattered: vessel positions, port authority dashboards, news in
English and Bangla, supplier dependencies, factory quality data and changing tariff schedules,
each in its own format and none of them tied to a specific order. Duty-free access to Europe
under Everything But Arms ends in November 2032, after LDC graduation, so margins are thinning
and costly air-freight rescues become harder to afford. Shippers need to know, early and with
honest uncertainty, which orders are at risk and what they can still do about it.

**Solution:** ShipperFast is a modular platform that answers three questions per order: when
will it really arrive, what is at risk, and what should we do. C1 builds a supplier and port
dependency graph and runs what-if cascades to find single points of failure. C2 reads trade
news with transparent rules, adds a local LLM second opinion on the top articles, and keeps only
facts quoted word for word from the text. C3 plans road, rail and barge routes on our own
OpenStreetMap graph with Monte Carlo travel times, so every plan carries an on-time probability,
cost and CO2e. C4 forecasts vessel dwell at Chattogram with LightGBM quantile models and
conformal intervals, trained on real port visits and checked on a time-based holdout. C5 scores
product images for defects with DINOv2 features and turns them into ISO 2859-1 lot decisions and
orders at risk. C6 tracks tariffs from official schedules and explains each rate. The Nexus
layer fuses all six into scenarios, recommendations with evidence, cost and confidence, door
ETAs and buyer tracking links. It runs on free tiers and CPU only.

### 4.3 Links

- Demo: https://shipper-fast.vercel.app
- GitHub: the repository judges can open (see §3 row 9)
- YouTube: the pitch video, once uploaded
- Other: https://cportal-api.onrender.com/health (API health check)

### 4.4 AI-Native Build

**Prompt usage:** Role prompting with a JSON schema enforced by grammar-constrained decoding
(Ollama `format`), temperature 0 for repeatable answers. The C2 prompt makes the model quote its
evidence word for word, and code drops any field whose quote is not in the article, so the LLM
cannot add facts. Prompts are versioned in code (`LLM_VERSION` stored on every prediction) and
evaluated on a 150-article gold set. For building, a standing brief (`AGENTS.md`) and session
prompts with requirement IDs, gates and at most four questions steered the coding agents. All
prompts are listed in `docs/PROMPTS.md`.

**Token optimisation:** Rules run on every article and the LLM only on the top-K, so most text
never reaches a model. The LLM sees title and snippet only, with a 2,048-token context and
reasoning turned off for Qwen3. Structured JSON output avoids retries and parsing waste. Results
are stored as prediction rows and reused, not recomputed. For coding agents, the brief stays
under 12k characters and a retrieval map loads only the brief file a task needs.
*Tick:* `structured_outputs`, `context_trimming`, `smaller_model_routing`.

**LLMs / models:** tick Qwen and Llama (local, through Ollama); tick Claude if the team counts
the coding assistant. Custom: DINOv2 (ONNX), AnomalyCLIP (CLIP ViT-L/14).
*Comments:* Qwen3 4B is the default local model (relevance F1 0.43 vs 0.30 for rules on 150
labelled articles); Llama 3.1 8B was evaluated and dropped. Neither met the 95 % grounding
target, so the LLM stays a second opinion. Vision uses DINOv2 features with AnomalyCLIP as the
zero-shot baseline.

**RAG comments (honest, until question B is built):** No retrieval yet: the LLM judges one
article at a time, and grounding is enforced by checking every quote against the source text.
The schema already has a pgvector column for article embeddings, planned for hybrid search.

**Open-source tools:** FastAPI, SQLAlchemy 2, Pydantic v2, Postgres 16 with PostGIS and pgvector,
LightGBM, scikit-learn, MAPIE, scikit-survival, NetworkX, SciPy, ONNX Runtime,
searoute, feedparser, APScheduler, Ollama, Next.js, Tailwind, MapLibre GL, Sigma.js, Playwright
with axe.

**Agent frameworks:** The product uses no agent framework: each capability is a typed pipeline
with its own service API, joined by Postgres tables and an outbox. AI coding agents built it
under a standing brief (`AGENTS.md`), ADRs and review gates.

**Fine-tuning:** No LLM fine-tuning, by design: we use pretrained and zero-shot models on CPU.
C4 trains LightGBM quantile models on real Chattogram port visits; C5 adapts to each product
with few-shot (k = 8) nearest-neighbour scoring on frozen DINOv2 features.

**Evaluation:** Every model ships with a simple baseline, a model card and a time-based holdout,
and replaces the baseline only if it wins. C4 cargo dwell: MAE 75.7 h vs 92.1 h for the baseline
(17.8 % better), 80 % intervals cover 83 %. C2: F1 on 150 labelled articles. C5: image AUROC per
category and false-alarm rates on normal images. Failures are reported too.

**Guardrails and safety:** LLM output is kept only when its quotes appear in the source text.
The LLM runs locally, so article text never leaves our servers. Synthetic data always carries a
SYNTHETIC badge and fictional names. API keys stay server side. Tariff rates are never guessed:
unresolved cases show as ranges.

**Workflow automation (custom):** APScheduler jobs and a Postgres outbox with LISTEN/NOTIFY.

**Local runtimes and models:** tick `ollama`; models `qwen`, `llama3`. Notes: Ollama serves
qwen3:4b with schema-constrained JSON on a laptop CPU.

**AI-DLC frameworks:** tick `agents_md` and `claude_skills`.
*Notes:* Spec first: a written brief with stable IDs (requirements, decisions, data sources),
probe real sources before designing schemas, ADRs for every architectural choice, stop-and-review
gates G0–G3, and a definition of done (tests, lint, types, docs) for every agent session.

### 4.5 Data Lifecycle

- **Source types:** internal, external_api, public_web, open_datasets, iot_sensors (live AIS
  stream), synthetic.
- **Source details:** 68 registered sources, 43 verified: aisstream and Global Fishing Watch
  (vessels), Chittagong Port Authority dashboards, GDELT and RSS news, USITC, UK Trade Tariff,
  WITS and the Federal Register (tariffs), World Bank FX, OpenStreetMap, weather and hazard feeds.
- **Acquisition:** api_pull, rss_feeds, scraper, automated_flow, ai_extraction.
- **Scrapers used:** a polite HTML scraper for the port authority's public pages: one request at
  a time, a fixed gap and our User-Agent; robots.txt checked.
- **Formats:** JSON, CSV, HTML, XML, YAML, Images.
- **Parsers:** one parser per source, tested against saved real samples; feedparser for RSS.
- **Data cleaning:** unit and time-zone normalisation to UTC, deduplication of syndicated news.
- **Schema validation:** Pydantic v2 records and JSON Schema inferred from probes; contract tests.
- **Storage targets:** relational (Postgres 16 + PostGIS).
- **Storage details:** One Postgres 16 store with PostGIS geometry and lineage columns on every
  table (ADR-002); raw probe samples kept as files for replay.
- **Viz tools (custom):** MapLibre GL, Sigma.js, custom SVG charts.
- **ML methods:** classical_ml, forecasting, anomaly, stats, rule_engine, llm_inference.
- **ML details:** LightGBM quantile regression with conformal intervals and survival models
  (C4); DINOv2 nearest-neighbour anomaly scores and a beta-binomial lot model (C5).
- **Orchestration:** APScheduler worker with a jobs table and an outbox.
- **Scheduling:** port data hourly; live feeds, news and Nexus every 6 hours.
- **Streaming:** aisstream WebSocket for live vessel positions.
- **Outbound APIs:** REST API with a {data, meta} envelope and OpenAPI docs, bearer-token auth.
- **Webhooks and exports:** carbon statement per shipment, printable as PDF; buyer tracking links.
- **Data quality:** two-strikes fallback per source, a live / replay / synthetic badge on every
  data surface, parser tests against saved real samples and contract tests.
- **Privacy:** accounts store only name, email and a scrypt password hash; buyer tracking links
  are signed and expire after 30 days; secrets stay server side.
- **Lineage:** every row records its source, fetch time and mode (live, replay, synthetic).
- **Cost and performance:** free tiers only; CPU inference; heavy results precomputed by the worker.

### 4.6 Tooling and provenance

- **IDE:** Claude Code (add the other coding tools the team used).
- **Frameworks:** FastAPI, Next.js 16, SQLAlchemy 2, Pydantic v2, Tailwind v4, shadcn/ui.
- **Deployment:** Render (API, Docker), Vercel (web), Neon (Postgres), docker-compose locally.
- **Memory files:** AGENTS.md, CLAUDE.md, handoff.md, docs/STATUS.md, docs/DECISIONS.md, ADRs.
- **Data and AI provenance:** source cards in `docs/data-sources/`, model cards in
  `docs/model-cards/`, licences tracked per source with non-commercial ones flagged (GFW, MVTec).

### 4.7 Data Lifecycle text fields (Pre-Judgment Basics tab)

The Basics tab of the Pre-Judgment breakdown scores the Data Lifecycle tab's numbered sections.
Each text below clears its top threshold (80 characters at most).


**Section 3**

- **Parsers used:** One parser module per source, each tested against saved real responses: feedparser for RSS news, an HTML parser for the port authority pages, and JSON and CSV readers for the APIs.
- **Formatters / converters:** Every source is converted into shared Pydantic records (one canonical schema per entity), times are normalised to UTC, and API responses are serialised to JSON in a {data, meta} envelope.
- **Data cleaning & enrichment:** Syndicated copies of the same news story are collapsed, Dhaka local times are converted to UTC, and place names are resolved through a gazetteer with aliases (Chittagong, Chattogram, Ctg).
- **Schema validation:** Pydantic v2 records at every boundary, JSON Schema inferred from probe responses, contract tests that replay saved samples, and database check constraints such as is_synthetic matching the data mode.

**Section 5**

- **Dashboards & reports:** Control Tower dashboard with a daily brief, KPI strips on every page, and a printable carbon statement per shipment (saved as PDF from the browser).

**Section 6**

- **AI / ML details:** C4: LightGBM quantile models with conformal intervals and survival models for remaining port time, trained on real port visits. C5: DINOv2 (ONNX) patch features with few-shot nearest-neighbour anomaly scores. C2: rules plus a local Qwen3 4B second opinion.
- **Non-AI analytics:** Supplier dependency metrics and what-if cascades on a NetworkX graph, ISO 2859-1 sampling plans, a beta-binomial lot risk model, Monte Carlo travel times and SQL aggregations for port KPIs.

**Section 7**

- **Orchestration:** An APScheduler worker runs every job and records it in a jobs table; a Postgres outbox with LISTEN/NOTIFY starts follow-up jobs, for example a new tariff ingest triggers the tariff refresh.
- **Scheduling / triggers:** Interval jobs: port authority pages every 15 minutes, hourly and daily; each live source on its own interval; outbox sweep every minute; tariff refresh every 6 hours.
- **Streaming / real-time:** A WebSocket connector for aisstream.io live AIS (it has no Bangladesh coverage, so the corridor uses replayed GFW data) and live map updates pushed to the browser over a socket.

**Section 8**

- **Outbound APIs:** REST API under /api/v1 (FastAPI) with a {data, meta} envelope that carries the data mode and sources, an OpenAPI contract, bearer-token auth, and a typed web client generated from the OpenAPI file.
- **Webhooks & exports:** Printable carbon statement per shipment and signed read-only buyer tracking links that expire after 30 days. No outbound webhooks yet.
- **Embeddings / model serving:** Models run in-process on CPU: ONNX Runtime for DINOv2 image scoring, LightGBM forecasts precomputed by the worker, and a local Ollama server for the LLM. No embedding endpoint yet.

**Section 9**

- **Open-source data stack:** Postgres 16 with PostGIS and pgvector, FastAPI, SQLAlchemy and Pydantic, APScheduler for jobs, NetworkX and SciPy for the supplier graph, LightGBM, scikit-learn, MAPIE and scikit-survival for port forecasts, ONNX Runtime for vision, feedparser for news, searoute for sea distances, Ollama for the local LLM, MapLibre GL and Sigma.js for maps and graphs.

**Section 10**

- **Data quality:** Two-strikes rule: a source that fails twice falls back to replay or synthetic data with the same schema. Every data surface shows a LIVE, REPLAY or SYNTHETIC badge, and parser tests run on saved real samples.
- **Privacy & compliance:** No personal data in the analytics. Accounts keep only name, email and a scrypt password hash; buyer links are signed and expire after 30 days; API keys stay on the server; non-commercial data licences are flagged.
- **Lineage & observability:** Every table carries lineage columns: source ID, source record ID, data mode, generator version, ingested and available times. Point-in-time features filter on the available time, so backtests cannot see the future.
- **Cost & performance:** Free tiers and CPU only. Heavy results are precomputed by the worker so API reads stay under 300 ms at p95; the tariff matrix (770 cells) is rebuilt in about 0.3 s.

Leave empty or unticked, because the project does not do them: graph DB, lakehouse or warehouse,
MCP servers for data access, OCR, speech-to-text, tunnelling tools (unless the team used one).
The "Vector DB" box is ticked on the portal today: pgvector is installed with an indexed
embedding column, but no vectors are stored yet, so untick it unless the retrieval feature is built.

### 4.8 AI-Native Build, Proof and provenance gaps (from the live breakdown, 2026-12-15)

Portal state on 2026-12-15: Pre-Judgment 312/425 (Basics 92/149, AI Detail 184/232, Links 14/17,
Build Provenance 17/20, Team 5/7); Submission Score 197/215.

Text-only fixes (true today):
- **Prompt usage** (needs 300+ chars; has 257): paste §4.4.
- **Evaluation** (needs 80+; has 66): paste §4.4.
- **AI-DLC frameworks** (1 of 3): also tick `agents_md` and `claude_skills` (`AGENTS.md`,
  `CLAUDE.md`, skills named in `CLAUDE.md`).
- **AI-DLC process notes** (two rules, 100+ chars): paste §4.4 notes.
- **Token-optimisation tools** (3 of 4): `summary_memory` is true (`docs/STATUS.md` and
  `handoff.md` give each agent session a summary instead of the history).
- **Other AI notes** (40+): All AI runs on CPU and free tiers: no paid model APIs, a local LLM
  only (ADR-008), and every model is compared with a simple baseline before it replaces it.
- **Other data stack notes** (30+): Probe first: every source was called and its raw response
  saved before the schema was designed; synthetic data reuses the same schemas and is always badged.
- **Context / memory files** (30+): AGENTS.md, CLAUDE.md, handoff.md, docs/STATUS.md,
  docs/DECISIONS.md and the ADRs in docs/adr/.
- **Other links** (1 of 3): the API health check and links to `docs/model-cards/` and `docs/adr/`
  in the submitted repository.

Claims on the portal that the repository does not back (checked on m3-c1, c101922):
- **RAG:** four techniques ticked (including contextual RAG, variable chunking and GraphRAG) with
  architecture notes; worth about 37 Pre-Judgment and 17 Submission points. No retrieval,
  chunking or embedding code exists; `article.embedding` is never written.
- **MCP servers built:** none existed on 2026-12-15 before A-163; `apps/mcp` now exists (§4.9).
- Team-only facts the repo cannot show: frontend AI builders (5), workflow tools (2), agentic
  frameworks (3), local runtimes and models (2 each), MCP servers used (3), tunnelling tools (2).

### 4.9 MCP server (A-163, ADR-022)

Built and tested on 2026-12-15: `apps/mcp`. Verified against the API on a local seeded database
over real stdio with the MCP SDK's client; not yet against the deployed API (needs
`API_READ_TOKEN` on Render) or inside Claude Desktop.

- **MCP servers built (name):** ShipperFast MCP (`apps/mcp`, script `cportal-mcp`)
- **Details:** A read-only MCP server written with the official Python SDK. Its 11 tools each
  make one GET on our REST API: port wait forecast, port state, ships at port, disruptions,
  tariff for a product, shipments, one shipment, critical suppliers, quality summary, daily brief
  and data sources health. Inputs are checked before any call, answers keep the data-mode badge
  (live, replay or synthetic) and are cut to about 24k characters.
- **Transport:** tick `stdio` only.
- **Clients / hosts:** tick only the apps the team has actually connected it to. Tested so far
  with the MCP Python SDK's own client; Claude Desktop needs the config in
  `apps/mcp/claude_desktop_config.example.json`.
- **Reuse notes:** leave empty unless the server is really reused elsewhere.
- **MCP permissions (Build Provenance):** Our own MCP server only reads: it uses a separate
  GET-only API token (API_READ_TOKEN) that can be revoked without touching the website, and
  every tool is marked read-only.

## 5. What the score looks like

Estimate for the Submission Score with the text above, all of it true of the project today:

| Block | Now (honest fill) | With the video | With MCP (question A) | With RAG search (question B) |
|---|---|---|---|---|
| Story | 30 | 30 | 30 | 30 |
| Proof | 12 | 22 | 22 | 22 |
| AI-Native Build | ≈ 78 | ≈ 78 | ≈ 98 | ≈ 104 |
| Data Lifecycle | ≈ 23 | ≈ 23 | ≈ 23 | ≈ 23 (+ vector storage) |
| Ready to Submit | 25 | 25 | 25 | 25 |
| **Total / 215** | **≈ 168, Master** | **≈ 178** | **≈ 198** | **≈ 204** |

The Pre-Judgment percentage depends on the event's own rule set; the long texts in §4 reach its
top tiers, and the video, MCP and RAG rows are its largest remaining blocks.
