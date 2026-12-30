# STATUS (updated 2026-12-26)

API check and Vercel Git builds (2026-12-26):
- **APIs: no code fault found.** The deployed code (62453b0) ran locally against the hosted DB
  (read-only GETs, the web's `day=today&scenario=` defaults): all 60 GET routes answer; the
  only non-200s are by design (404 "pick a scenario" for synthetic-only C1 graph, C5 lots and
  the order book; 501 zero-shot off on the 512 MB host). Production web build, 13 pages on real
  data and in the cyclone scenario: no console errors or failed requests. ruff, format, mypy
  (253 files), import contracts 6 kept, pytest (DB tests skip), tsc, ESLint pass.
- **Vercel Git builds fixed:** they failed because the project's Root Directory was unset (the
  build ran at the repo root: "Couldn't find any `pages` or `app` directory"). Set to
  `apps/web`, so a push to `m3-c1` now deploys the website.
- **Stale hosted data:** CPA berths and ship positions in Neon end 2026-12-14/15; run
  `make cloud-refresh` (or its timer) to bring them up to date.
- **Reachability note:** from the developer's network in Bangladesh, Render's Cloudflare edge
  answers 429 (managed challenge) and `*.vercel.app` does not connect; test from elsewhere.


Read-only MCP server (2026-12-15; A-163, ADR-022): `apps/mcp` serves 11 read-only tools over the
REST API on stdio (`make mcp`), authenticated with a new GET-only `API_READ_TOKEN`; `make
mcp-check` (33 tests) is part of `make check`. Verified end to end against the API on a local
seeded database; still to do by the team: set `API_READ_TOKEN` on Render and connect Claude
Desktop with `apps/mcp/claude_desktop_config.example.json`. Portal text in `docs/SUBMISSION.md`
§4.9. RAG stays as the team left it on the portal (user's call); the repo has no retrieval code.

CloudCamp submission prep (2026-12-15; A-162): `docs/SUBMISSION.md` assesses all 41 portal
criteria (two scores: the 215-point Submission Score and the Pre-Judgment Score), with the
evidence in the repo and text to paste into the portal; `docs/PROMPTS.md` is the prompt library.
Honest fill today ≈ 168 / 215 (Master tier); the team's YouTube video adds 10. Real gaps, waiting
on the user's go-ahead: hybrid news search on the existing pgvector column (RAG rows), a public
`/docs` page (portal-recommended, not scored). The MCP server is now built (A-163, above).

Merged PR #3 (Rafee-M:m3-c1, 2026-12-15; A-161): the upstream API exposure clean-up below and
`docs/VIDEO_SCRIPT_180S.md`. `main.py` takes the PR's version (exact-path `PUBLIC_PATHS` token
exemption, lint-clean) with `quality_ai` (A-160) kept in the routers; the PR's decision A-148
clashed with A-148 here and is now A-161. `docs/VIDEO_SCRIPT_180S.md` sits beside
`docs/VIDEO_PITCH.md`: pick one before recording.
Second feedback round (2026-12-15, A-161…A-164):
- **Quality Lab model picker (A-161):** choose the teammate's WinCLIP (when its engine runs) or
  CLIP from Hugging Face running in the browser (B/32 default, B/16), with each model's
  measured AUROC and threshold on the page. Checked end to end in a production build: first
  run 57–106 s (89 MB download), then 5–8 s; no page errors; axe clean after two contrast
  fixes. Honest result: good on carpet and leather (AUROC 0.93–0.95), weak on capsules and
  pills (0.61–0.70); our few-shot model stays far better (0.96–1.0). The teammate's engine now
  runs locally after pinning open-clip (thin margins, ~9 s per image); still off on Render.
- **Supplier Network on real data (A-162):** `/network` without a scenario now shows the trade
  network from UN Comtrade mirror flows (1,950 rows ingested into the hosted DB) with LPI, a
  Sankey, a concentration table, a country what-if and recent real disruptions; tabs in a
  scenario. API `/trade-network` (+ `/whatif`), 7 s cold from here to Neon, cached after.
- **3D landing globe (A-163)** on the welcome page; light, dark and reduced motion checked.
- **Video work gitignored and `/ships` speed fix (A-164).**
- **Checks:** ruff, format, mypy (253 files), import contracts 6 kept, pytest all passing (the
  DB-backed API tests skip: port 5432 belongs to another project's container, so the new
  `/trade-network` contract test is written but did not run here); tsc, ESLint; production
  build; e2e: Quality picker, trade network (both themes, axe clean, no sideways scroll), the
  in-browser CLIP run. Screenshots: `docs/screenshots/network_trade_{light,dark}.png`.
- **Waiting on the user:** the stored UN Comtrade key now gets 401 (the keyless preview
  works, capped at 500 rows per call); a fresh free key from comtradedeveloper.un.org would
  lift the cap. Open Supply Hub (real garment facilities) still needs their registration.
- **Machine:** the root disk is ~99 % full (1 GB free); caches go to `data/cache/`.

User feedback pass (2026-12-15; plan, built in this order; A-157…):
1. **Speed and loading:** a circular spinner on every loading panel and on page changes; wake
   the API from the landing page (Render's free plan sleeps after 15 min: the first call took
   77 s, warm calls ~0.3–0.6 s server time); keep-warm ping documented.
2. **Scenario Studio blank:** it needs a scenario and the site opens on real data. Show the
   cyclone scenario by default with a switcher on the page (synthetic badge kept).
3. **Ports & Vessels vs Control Tower:** different layout. Snapshot, port KPIs and the queue
   forecast first, the live map lower; ship lists collapsible ("Show all N"); the Tariffs
   "What changed" panel collapsible.
4. **Data & Models:** HeiGIT (openrouteservice) featured at the top; filter sources by
   verified / needs registration / manual; a "What we take" column per source.
5. **Quality Lab images on the hosted site:** the gallery files live in `data/c5/` (gitignored,
   not in the image), so Render has none. Ship small thumbnails with the website.
6. **Route Planner live traffic:** Mapbox's congestion tiles hold ~10 "low" segments per Dhaka
   tile and its directions congestion is "unknown" everywhere in Bangladesh, so the map looked
   empty. Add road speeds from Mapbox driving-traffic on the main corridors (live where Mapbox
   has probes, its typical speeds elsewhere; labelled as such).
7. **Shipments empty on real data:** a form to estimate a shipment (vessel, destination, due
   date) → berth, inland and door estimates from C4 and C3; no data stored.
8. **Teammate's Quality AI (origin/main c9d3bfb, WinCLIP):** not mergeable as is (module name
   `cportal_c5` clashes with C5, a second `/quality` page, torch + anomalib too heavy for the
   512 MB host). Bring it in renamed, as an optional engine, with its inspector UI.

Done (items 1–8; A-157 spinners, layouts, Studio, HeiGIT, sources, thumbnails; A-158 road
speeds; A-159 shipment estimate; A-160 the teammate's Quality AI):
- **Checks:** ruff, format, mypy (249 files), import contracts 6 kept; tsc, ESLint; pytest 477
  passed, 107 skipped (DB tests: the local DB cannot start, port 5432 taken). Browser, production
  build against the hosted DB read-only: the new feedback test, Ports SAR, scenario a11y (2), the
  full a11y suite (22, both themes) and 8 smoke tests pass. Not passing locally, for reasons of
  the read-only, far-away setup and not the changes: the Supplier Network what-if and the
  Route Planner plan (both write to the DB), and two Control Tower tests (20–35 s per page from
  here to Neon; their timeouts are 5–60 s). The Route Planner smoke test now expects the new
  legend ("Road speed now").
- **Speed:** the real fix is the keep-warm monitor (docs/USER_TASKS.md); until then the site
  wakes the API from the landing page.
- **Item 8, teammate's Quality AI merged (A-160):** origin/main (c9d3bfb) merged into `m3-c1`.
  Their engine is now `packages/c5_quality` (module `cportal_c5q`), an optional extra:
  `make quality-ai-setup` (CPU torch + anomalib, ~1 GB), then `make quality-demo` (Gradio) or
  `make quality-smoke`. The API serves it at `/quality/zero-shot/{info,inspect}` and answers 501
  without it (Render: `CPORTAL_C5_LIVE=0`). Their inspector sits on the Quality Lab under the
  gallery: samples, a notice and a disabled run button when the engine is off; data badge and
  non-commercial (MVTec) badge. Default install and Docker image: no torch (checked with
  `uv export` and a dry run of the Dockerfile's two `uv sync` steps). Checks: ruff, format,
  mypy (250 files), import contracts 6 kept, pytest 480 passed / 108 skipped (their engine
  test skips without the extra), tsc, ESLint, axe clean on the new section in both themes.
  Not run: the engine itself (not installed here), so their WinCLIP import against the
  locked anomalib 2.9.1 is unverified. Their e2e (`e2e/quality.spec.ts`) runs only with
  `E2E_QUALITY_AI=1` and the engine running.
- **Deployed (2026-12-15):** pushed `m3-c1` (f5af7fb, items 1–8); Render rebuilt the API and the
  web went out with `scripts/deploy_vercel.sh`. Live checks (no login, so pages behind it were
  checked through their API calls): a Quality Lab thumbnail from the CDN (200, WebP);
  `/traffic/speeds` 200 with road bands; `/quality/zero-shot/info` 501 as designed;
  `POST /shipments/estimate` 200 in 6.2 s (Gazipur, 281 km fastest road, door P50 25 Dec).
  Browser checks of the merged Quality page ran locally (production build, both themes, axe
  clean, no sideways scroll); a contrast fix for the teammate's threshold link came out of it.

Pitch video script (2026-12-14): `docs/VIDEO_PITCH.md`, the 3-minute hackathon pitch in the
required order (problem, solution, demo, AI approach, impact), with an input → AI → output
diagram, a fact sheet tracing every spoken number to its model card, and recording notes. No
code changed. Before recording: refresh the hosted data or record on `make demo`.

Deploy and feature pass, part 3 (2026-12-14; A-155, A-156):
- **Deployed:** pushed to `m3-c1`; Render rebuilt the API; the web was deployed with
  `scripts/deploy_vercel.sh` (Vercel's git-triggered builds fail in seconds; the CLI deploy is
  the working path). Hosted DB: `make cloud-tariffs` and a forced C5 refresh; checked on the
  live API (carbon statement, next-10 lots on 46 lines, EU/UK preference to 2032-11-24).
- **Landing page:** headline "See port delays long before they reach your orders.", the
  user's intro text, first card "Predicts port dwell time".
- **Satellite panel (F-2):** "Seen from space" on Ports & Vessels: Sentinel-1 radar detections
  per pass (GFW, replay to 17 Oct), matched to AIS or not; 63 % of detections had no AIS match
  over 28 passes. Non-commercial licence on the card.
- **Carbon speed:** 3–4 queries instead of ~12 (hosted call was 3.3 s).
- **Not run:** the hosted CPA refresh and its hourly timer (`make cloud-refresh`,
  `make cloud-refresh-timer`): the permission check blocked them; the user runs them.
- **Local note:** another project's Postgres holds port 5432, so the local cportal DB is down
  and DB-backed API tests skip; browser checks ran against the hosted DB read-only.

Feature pass, part 2 (2026-11-30; A-153, A-154):
- **Next 10 lots (F-6, C5):** Quality Lab shows, for the selected line, how many of its next 10
  lots will fail AQL (distribution, 80 % band, P(at least one)), from the beta-binomial model by
  Monte Carlo, precomputed at refresh. Backtest (46 lines, ≈ 7 lots each): error 0.25 lots vs
  0.52 for the base rate; the band held 100 % (wider than needed, said on the page).
- **Carbon statement (F-5, Nexus):** `/track/<token>/carbon` (linked from Shipments and the
  buyer's tracking page): CO2e per leg with the DESNZ row, distance basis (stored sea lane,
  searoute sea route, or straight line × 1.3 estimate) and what is not included; prints as a PDF
  on light paper. Example: Chattogram → Port Klang → Los Angeles, 3.26 t CO2e per TEU, 99 % at
  sea. API `GET /api/v1/shipments/{id}/carbon`.
- **Fix (A-154):** the Quality Lab lot board is keyboard-reachable (axe serious, never caught
  because the a11y spec only saw the empty real-data page).
- **Checks:** ruff, format, mypy, import contracts; tsc, ESLint; pytest; 29 browser tests (5
  features + scenario a11y, 11 pages × 2 themes) on a production build. The dark Control Tower
  a11y check failed once on the first run and passed on rerun (map timing; page unchanged).
- **Still not done:** money-at-stake counter (CPA demurrage schedule to verify), Telegram alerts
  (needs the user's OK: bot token, new table), satellite panel, GNN / RL experiments, Bangla.

Feature pass (2026-11-29; A-148…A-152; ideas from `docs/proposals/2026-11-18-gap-analysis-and-features.md`):
- **Routes react to disruptions (G-1, C3-AC05, A-148):** open stoppage events hold plan legs at
  their places per Monte Carlo sample (fused confidence; strike = trucks only, port closure = all
  modes). Plans show "+N h from disruptions" and the Route Planner a "Disruptions on this route"
  card with "Plan from Mongla" when Chattogram is stopped. In a scenario, the planner uses its
  events and clock. Cyclone: Chattogram → Gazipur road P50 16.8 → 96 h, on-time 0.94 → 0.14.
- **Honesty fixes (A-149):** FX from the World Bank (2025 average 121.92 BDT/USD, WDI
  PA.NUS.FCRF added to DS-TRADE-03); Quality Lab shows real false-alarm rates on test normals;
  the queue fan legend shows its held-out coverage (84 %); a route note on the truck speed level.
- **LDC graduation cliff (A-150):** graduation was deferred to **24 Nov 2029** (UN GA A/81/L.8,
  29 Oct 2026), so EBA and UK DCTS Comprehensive end 24 Nov 2032; the EU table's EBA end date was
  corrected from 2029 to 2032. Tariff Monitor card: duty today → range after the preference ends
  (EU T-shirt Free → 9.6–12 %, UK Free → 0–12 %, US unchanged), rules-of-origin notes, and with a
  scenario the duty on its open orders (cyclone scenario: EU +$2.6–3.2 M on $26.6 M of orders).
- **Shipments page and buyer tracking links (A-151):** `/shipments` (scenario only) with door
  ETAs; each row has a signed 30-day read-only link `/track/<token>` that opens without an
  account.
- **Next.js 16.4.3 → 16.4.6 (A-152):** `next build` refused 16.4.3 (security advisory).
- **Checks:** ruff, format, mypy, import contracts clean; tsc and ESLint clean; browser tests
  `e2e/features.spec.ts` (3 features + scenario a11y) and `e2e/a11y.spec.ts` (11 pages × 2
  themes): 27 passed on a production build. Three C6 API tests were fixed: two pinned the old
  graduation date, one depended on today's date (the brief's 7-day window); its clock is now
  frozen. Local DB: C6 migrations and tariff samples loaded (they were missing).
- **Dev note:** `next dev` on this NTFS drive cannot keep its hot-reload socket, so client pages
  do not hydrate; run browser tests on `next build && next start`, with Playwright `--output`
  outside the repo (the corrupted `test-results` folder blocks the default).
- **Deployed site:** https://shipper-fast.vercel.app (cportal-two redirects there); Render API
  answers (cold start ≈ 26 s). Hosted data is stale since 20 Nov: the hourly refresh timer stops
  on reboot (`make cloud-refresh-timer`), and run `make cloud-tariffs` for the new EU date.
- **Not done from the idea list:** money-at-stake counter (needs CPA's demurrage schedule,
  verify first), Telegram alerts (bot token + a watchlist table: needs the user's OK), satellite
  panel, GNN / RL experiments, carbon PDF, defect forecast, Bangla toggle.

Upstream API exposure checked and fixed (2026-11-20; A-161, numbered A-148 on Rafee-M:m3-c1):
- **Reviewed** the four commits `0dd709b`…`0a40931` (PR #2 merge, Dockerfile `CMD`, public `/`
  and `/health`). Kept their behaviour; fixed what broke: `make lint` failed on `main.py`
  (import order, formatting), and the Dockerfile defaulted to port 10000 while compose publishes
  and health-checks 8000. `main.py` is back to the reviewed version plus the `/` endpoint and
  the exact-path token exemption; a test checks that `/docs`, `/openapi.json` and data stay gated.
- **Verified then:** `make lint`, `make type` and all 562 tests passed (with a local Postgres); the
  OpenAPI contract unchanged; the Dockerfile `CMD` run as-is without `PORT` migrates and
  serves `/health` and `/` on 8000.
- **Since resolved here:** the C5 Universal Quality AI merge (Q-27, Q-28) is A-160; Next.js
  16.4.6 is A-152.


C6 review fixes (2026-11-19; `docs/tariffs/REVIEW_2026-11-19.md`; A-142…A-147):
- **All 14 review findings checked**: 13 real, fixed one per commit, each with a test that
  failed before or reproduced the defect; 14a was not a defect. Highlights: unresolved cells show
  real bounds (≥, ≤, range), never MFN as a floor; UK excluded countries honoured; empty fetches
  ignored; news confirmation matches product and group origins; C2 signal direction and rate
  fixed; Cambodia's partial EBA withdrawal no longer a guessed 0 %.
- **Also fixed:** the `Dockerfile` did not install `packages/c6_tariffs`, so `make demo` and the
  Render build failed (`f2d63a2`).
- **Verified:** `make check` passes everything except one test that already failed before these
  changes: `/api/v1/graph` p95 is 330–390 ms on this 4-CPU container, and it fails on the
  commit before the fixes too. C1 code is unchanged. The Docker demo was built and run here
  (DEPLOY.md §6): 11 of 11 tariff browser tests pass, and the smoke, accessibility and sources
  tests pass apart from 4 that need data this container lacks (map tiles, the C4 GFW backfill,
  the C5 image set), as already noted in A-141.
- **Next:** push the bundle to `Rafee-M/sc_nexus` (this session cannot write to it); on the
  hosted demo run `make cloud-tariffs` (new migration and parser version).


Tariff Monitor UI (2026-11-18; Q-22…Q-26 approved; A-135…A-141; plan `docs/tariffs/UI_PLAN.md`):
- **New page `/tariffs`** (nav "Tariff Monitor"): industry and compare chips, origin or market
  chips, 4 KPI tiles, matrix of effective duty (products × markets or origins) on the theme's
  depth ramp (validated, Q-22) with "Free", ranges, "≥" (no single number, hatched), "≤"
  (ceiling: no preference data), "varies" (WITS lines differ) and a "2023" stale label; activity
  card with News / Schedule changes / Official notices; inline detail card (rate stack SVG,
  compare origins, how the rate is made up with scheme names and source links, national lines
  grouped by rate, changes); feed status (live, hand-kept, missing with to-do).
- **Cards elsewhere:** Route Planner "Duty at the border" overlay (export: destination duty by
  origin; import: Bangladesh feed missing) with Cargo and Export market selects (Q-24); Supplier
  Network node drawer (buyers abroad: duty into their market; overseas suppliers: feed missing;
  real data with its own badge, Q-23) and `?node=` deep link (A-140); Disruption Radar "Tariff
  check" on real trade-policy events; Control Tower brief line (cited).
- **Backend added for it:** C2 tariff signal and `tariff_news` stories (A-137), event subtypes,
  cuts and exemptions raise no alerts (G-9 fixed); `GET /tariffs/news`; component scheme names;
  `is_ceiling` (A-138); HS 960290 → 960200 (G-10, 22 of 22 codes now in WITS); migration
  `3ea4e301beca`.
- **Bugs found and fixed:** C2 real events stored as synthetic after area events (A-136,
  pre-existing); `is_ceiling` migration on filled tables (A-135); phantom changes from
  unversioned snapshots; Live badge contrast 4.34:1 (shared Badge, A-139).
- **Live data now (dev DB, 2026-11-18):** 17,148 current measures; 3 real tariff stories (US
  tariff shock on Indian textiles: raise; India-US deal: direction unclear; US zero tariff on
  Bangladeshi pharma: exemption), all "announced, not in the schedule yet"; 49 Federal Register
  notices; no schedule change yet (needs a second daily fetch).
- **Checks:** pytest 525 passed, 1 failed (`/api/v1/graph` latency, failing before this work);
  ruff, format, import contracts, mypy, alembic check clean; tsc and ESLint clean; e2e:
  `tariffs.spec.ts` 10 passed + 1 skipped (Radar card: no real trade-policy event now; verified
  once with a labelled test article that was removed), axe 20 of 20 (10 pages × 2 themes),
  sources 15 passed; smoke: every test on a changed page passes; 5 e2e failures elsewhere are
  missing CPA/C4/C5 data in this container (A-141). Screenshots `docs/screenshots/tariff-monitor-*`,
  `route-planner-tariff-*`, `network-tariff-*`. UI checked by the author (no separate checker
  agent was used).
- **Next:** graduation scenario (BACKEND.md §6 step 1), exposure on orders, rules-of-origin
  check, Japan/Canada preference data (removes the ceilings), EU TARIC feed.
- **Note for the user:** `next build` reports a known security advisory for Next.js 16.4.3;
  not upgraded in this task.

UI plan for the Tariff Monitor (2026-11-18, A-134): `docs/tariffs/UI_PLAN.md` (+ `.docx`).
New page on the Disruption Radar's workbench pattern; tariff cards on the Route Planner map,
Supplier Network node drawer, Radar trade-policy events, and a Control Tower brief line.
Tasks T0–T7 with checklists. Findings: G-9 (C2 treats tariff cuts as disruptions), G-10 (HS
960290 does not exist). **Waiting on user: yes to the plan, and Q-22…Q-26** (UI_PLAN.md §9).
No UI code written yet. Tariff news: C2 captures it live as generic trade-policy events; the
link to the tariff tables is task T7.

Tariff Monitor backend (C6, 2026-11-18; Q-18/Q-21 answered with the defaults; A-126…A-132;
ADR-021; docs `docs/tariffs/BACKEND.md` and `docs/tariffs/LIVE_FEEDS.md`):
- **Sources:** DS-TRADE-04 WITS (MFN, 5 markets, weekly), -05 USITC HTS (US schedule + Chapter
  99, daily), -06 Federal Register (notices, 6-hourly), -07 UK Trade Tariff (daily, ≈ 190
  calls), -08 EU preferences (manual table). Registry, cards, raw schemas, samples.
- **Tables (migration `d4dfca106281`):** tariff_nomenclature, tariff_measure (versioned by
  content), tariff_origin_group, tariff_origin_member, tariff_snapshot, tariff_change,
  trade_policy_notice, tariff_effective_rate.
- **`packages/c6_tariffs`:** pure rate engine and diff, store (current flags, change detection,
  precomputed matrix 5 markets × 22 HS6 × 7 origins in ≈ 0.3 s), service, CLI `uv run c6`.
- **Worker:** `c6:refresh` every 6 h and on `source.ingested` for tariff sources; outbox
  `tariff.changed`. **API:** `/api/v1/tariffs/{overview,matrix,products/{hs6},changes,notices,
  origins/{iso3}}` (medians 18–30 ms).
- **Results on the real samples:** US cotton T-shirt (HTS 6109.10.00): Bangladesh 26.5 %
  (16.5 % + 10 % note-52 surcharge, exemption 9903.06.12 flagged), Vietnam 29 %, China
  unresolved (four surcharge lines in force per their text); UK: Bangladesh 0 % (DCTS
  Comprehensive) vs 12 % MFN, Vietnam 0 %, India 0 % since 2026-07-15; EU (WITS 2023 + manual):
  Bangladesh 0 % (EBA), India 12 %, Vietnam unresolved.
- **Fix in shared code:** LiveHttp dropped a URL's own query string (A-130).
- **Found on live data and fixed (A-133):** US pharma and aluminium surcharges ignored the
  Chapter 99 category exemptions (now unresolved with the reason); a parser upgrade produced 17
  phantom changes (snapshots now carry the parser version).
- **Live run (dev DB, 2026-11-18):** 17,025 current measures; refresh 5 s; on live data the
  matrix answers in 35 ms median (p95 221 ms), product 42–50 ms median.
- **Checks:** `make test` equivalent 471 passed, 1 failed: `test_read_latency_budget[/api/v1/graph]`,
  which already failed before this work on this container (baseline: 329 passed, the same 1
  failed); C1's what-if speed test failed once under full-suite load and passed alone. Ruff,
  format, import contracts (6 kept, C6 included), mypy clean. No UI yet.
- **Next (backend, docs/tariffs/BACKEND.md §6):** graduation scenario, exposure on orders,
  rules-of-origin check, "ship before cut-off" recommendation, C2 link; then the Tariff
  Monitor page (ui-consistency flow). Missing feeds: EU TARIC first (LIVE_FEEDS.md §2).
- **Waiting on user:** verify the EU table (`config/tariffs/eu_preferences.yaml`, A-129);
  Q-19 (order), Q-20 (teammate PR).

Analysis pass (2026-11-18, user request; A-125; no code changed):
- `docs/proposals/2026-11-18-gap-analysis-and-features.md`: file map, feature state, verified
  logic gaps (G-1 routes ignore C2/C4, G-2 1.64× speed factor unapplied, G-3 constant FX,
  G-4 synthetic due dates, G-5/G-6 honest-band labels), review of Mafia-1911/sc_nexus#1 (cannot
  merge: module, route and router collisions, M2 base), theme fit (no satellite/transformer in
  C4, no GNN, no RL), organisers' suggestions checked, features F-1…F-8 ranked.
- `docs/proposals/C6-tariff-monitor-plan.md`: analytical plan for the Tariff & Trade-Policy
  Monitor (sources, tables, effective-rate engine, change detection, exposure, LDC-graduation
  scenario with BOM origin check, API, UI, C6-AC01…AC07, 5-day slices).
- Probed and sampled (`data/samples/DS-TRADE-04…07`): WITS, USITC HTS, Federal Register, UK
  Trade Tariff API: all 200 without keys. EU TARIC rates not in static HTML; WTO API needs a key.
- Waiting on user: **Q-18…Q-21** (package placement, order, teammate PR, markets).

---

Previous status header: 2026-11-17.

Milestone: **M8 Nexus + demo, in progress** (the user deferred VisA and further C5 depth,
U-06). Branch `m3-c1`. Nothing pushed since M2 (commit only until the whole build is done).

Done (M8 slice 1, shipment tracker, NX-R01 / NX-AC02):
- **Door ETA** (`packages/nexus` `door_eta.py` + `tracker.py`, model card
  `docs/model-cards/nexus-door-eta.md`, priors `config/priors/nexus.yaml`, A-092): 1,000-sample
  Monte Carlo over the remaining legs: mode noise, schedules, C4's Chattogram port-call pool,
  container dwell prior, stoppage disruptions at a leg's LOCODE (prob = confidence). Writes
  `prediction` (nexus, `shipment_door_eta`) and `shipment.predicted_eta_p50/p90`.
- **Worker:** `nexus:door_eta` every 15 min, after C2 events and after C4 retrains; job
  `nexus.door_eta`. **API:** `door_eta` on `/shipments[/{id}]` (P10/P50/P90, P(on time), due,
  drivers, holds). **Web:** Control Tower shipments table shows door ETA, on-time and main driver.
- **Results:** 107 open shipments in ≈ 2.5 s; cyclone moves shipments through Chattogram by up to
  +26 h (P50) / +38 h (P90). Mean P(on time) ≈ 0.34: synthetic due dates are only ≈ 5 h after
  the planned delivery (an artefact, in the card).

Done (M8 slice 2, evidence fusion, NX-R03 / NX-AC03):
- `packages/nexus/fusion.py` (model card `docs/model-cards/nexus-fusion.md`, weights
  `config/priors/fusion.yaml`, A-093): logit(conf) = logit(C2 news conf) + Σ weight·strength over
  hazard feeds (GDACS/PortWatch, one per GDACS id), news (for hazard events) and port departures
  (physical, corroboration only); NX-R03 cap; point-in-time (`available_at` ≤ now). One
  `prediction` row per event and scope (real + each scenario); door ETA holds use it.
- Worker `nexus:refresh` (fusion → door ETA; job `nexus.refresh`). API: `confidence_fused`,
  `corroboration`, `fusion_checks` on `/events[/{id}]`. Web: Disruption Radar shows "67% → 86%
  fused" and "corroborated by" chips. Hero news 0.665 → 0.859 (hazard +1.12); e2e asserts it.
- Ops: host rebooted uncleanly; three screenshots have corrupted NTFS entries (user task to repair);
  `docs/screenshots` left out of Docker builds (A-094).

Done (M8 slice 3, recommendation engine, NX-R04 / NX-AC04; card `nexus-recommendations.md`;
`make test` 295 passed):
- `pull_forward_po` alternative to safety stock (feasible share = days until the event ÷ days the
  order needs, upstream exposure via C1 `input_deps`, EV > 0 only, A-095); fused confidence and
  evidence (event + fusion + corroborating events) on Nexus actions.
- Nexus hazard alerts (`alerts.py`, A-096): GDACS/PortWatch forecasts touching a LOCODE now reach
  the engine. Worker `nexus:refresh` = fusion → alerts → recommendations → door ETA (≈ 3 s).
- API `expected_value_usd`, actions ranked by it. Radar drawer: buffer and pull-forward cards with
  expected value, confidence and evidence. Hero cyclone: buffer US$69.1K and pull-forward US$3.8K
  (confidence 0.95); e2e opens it via the Feeds filter.
- Cosmetic gaps (noted): hazard events show "lasts —" (Nexus uses the type prior); the
  corroboration heading says "news confidence" on feed events too.

Done (M8 slice 4, Scenario Studio, NX-R02 / NX-AC05; card `nexus-studio.md`; `make test` 298 passed):
- `studio.py`: baseline vs `nexus_recommended` on the same inputs (C1 cascade at P90 and P50,
  stock added to plant inventory, reroutes saved with Mongla's share, C5 options); K-05 split
  production / quality / in transit, K-06 OTIF, K-07 inland CO2e per TEU + action CO2e; stored as
  `scenario_result` (nexus) by the worker's `nexus:refresh`. Page: Scenario Studio (tiles,
  comparison, actions, one-page PDF export). Hero: net +US$98.4K, OTIF +1.6 pts, P90 production
  late 5.0 → 3.8, revenue at risk US$1.87M → US$1.20M.
- Bug fixed on the way (A-098): stock was proposed for orders blocked at the shut gateway; the
  engine now proposes `reroute` via Mongla for those and stock only for input shortages; engine
  and studio share one disruption window. Golden-path step 5 now shows "export via Mongla".

Done (M8 slice 5, backtest, NX-AC06; card `nexus-backtest.md`, `uv run nexus backtest`):
- Real data 2023-01-01 → 2026-10-22 (27,292 GFW departures at Chattogram, GDACS/PortWatch):
  7 alerts, 28 port-data episodes; K-04 precision 0.43 (3 of 7), recall 0.07 (2 of 28), K-03
  lead median 43.5 h (34 h May 2023 flood, 53 h Hamoon). False alarms: two cyclones that turned
  away, two earthquakes. Misses: 10 of 26 labelled (8 Eid, the 2024 unrest, Remal at 357 km).
  Hazard feeds only: no news history before Oct 2026.

Done (M8 slice 6, golden path, NX-AC01; script `docs/GOLDEN_PATH.md`):
- `make golden`: offline worker (`CPORTAL_LIVE=0`, `CPORTAL_LLM=0`), demo reset, timed compute
  (`cportal-golden`): C1 → C5 → Nexus for the hero in ≈ 4.5 s (budget 30 s).
- `make golden-walk`: Playwright walks the 8 steps with every non-local request aborted; 5.2 s of
  machine time; only `tiles.openfreemap.org` was blocked (basemap), the story still works →
  `docs/golden-path.json`. Presenter script with the live numbers per step.
- Fix: the studio's K-07 no longer crashes without DESNZ factors (unknown, shown as "—").

Done (Control Tower redesign, user request 2026-11-03; U-07, A-101, A-102):
- Data selector: real data by default (Today estimated / Yesterday / Tomorrow forecast / custom
  date) or synthetic scenarios with plain names; API `day` param resolves Dhaka days (scope
  `as_of`, meta `horizon`); "Estimated" / "Forecast" chips on the KPIs.
- Real KPIs from GFW port calls at the view time (46 vessels in the port area, median 53.6 h in
  port, observed 23 Oct); no synthetic badge or invented order book in real mode.
- Disruption events open their news source (synthetic `.example` articles are not linked).
- "Ships at Chattogram" replaces the shipments table: real ship names, status filters, hover card,
  estimated dock time (scenario baseline; "not observable" in GFW), cargo where known.

Done (keys added by the user, 2026-11-03; A-103…A-105):
- TomTom probed: no live traffic in Bangladesh (blocked); Mapbox lists Bangladesh (user decides).
- DataDocked: hover-card "Look up owner & P&I" (3 trial credits, cached a year, 5/day cap);
  DING HENG 50 cached (owner, manager, class; P&I not on record).
- aisstream global probe (`uv run ais-bd-bound`): BD-bound ships exist in the feed but trickle
  (Indian Ocean coverage thin) → needs an always-on collector.
- Drive: the three `?????` screenshot entries are still there (remount does not repair NTFS).
- Route Planner traffic (A-106): Mapbox live congestion tiles (proxied, Bangladesh only) or
  C3's modelled zones (Dhaka hour profile, truck ban), with a Live / Modelled / Off control.
  TomTom has none (A-103). Plan ETAs still from C3's model (Mapbox ETA factor: next).
- Screenshots paused on Quality Lab e2e (corrupted files; docs later, per the user).

Done (DS-PORT-10, CPA TOS + PCS, user request 2026-11-08; A-107…A-110; card `DS-PORT-10.md`):
- Crawled cpatos.gov.bd's public pages (no robots.txt, no terms found); parsers for the PCS
  schedule (226 visits), vessels at berth (container + break bulk), yard occupancy, containers
  lying, last 24 h, 24 h performance and monthly berth occupancy; `uv run cpa-poll`.
- Automated: worker jobs `cpa:fast` (15 min), `cpa:slow` (hourly), `cpa:daily`; polite
  (sequential, 3 s gaps, User-Agent); raw HTML archived; migration `564e08005599`.
- Visits become real port calls (166 of 226 matched to GFW vessels with an MMSI); snapshots
  hold queues, berth occupancy, yards, lying containers.
- `/port/live` + Control Tower real mode: "Chattogram port now" map (ships at berths at
  approximate positions, anchorage spots illustrative), yard occupancy (NCT 208 %), expected
  arrivals; real-mode Ships use CPA (35 at berth, 95 at anchorage, 22 expected) with real cargo
  progress; dock estimates learn from polling.
- Not yet: sailed-vessel and gate in/out backfills (POST forms), yard/lying into C4 and Nexus.

Done (one data source per view, user request 2026-11-08; A-111, A-112):
- `Scope.rows` is strict: real data → real rows only; a scenario → its own synthetic rows only
  (no real rows mixed in). Nexus fusion, hazard alerts, door-ETA holds, studio and the
  recommendation engine follow the same rule.
- Pages: Control Tower and Ports & Vessels share the CPA crawl in real mode (map, ships, KPIs)
  and the simulated port in a scenario; the C4 dwell model (GFW replay) shows on Ports &
  Vessels in real mode only; Quality Lab real mode shows the public-image gallery and says
  inspection lots exist only in scenarios (API 404s lots without a scenario).
- Abbreviations: glossary on Control Tower and Ports & Vessels; yard card names each terminal.
- Scenario mode on Ports & Vessels: simulated congestion with vs without the shock, KPIs and
  drivers (A-113; DES projection stores `queue_daily`); golden-path step 3 uses it.
- e2e `sources.spec.ts`: 7 pages × both modes, no SYNTHETIC badge in real data, no live/replay
  badge in a scenario.
- Consequence: "Normal operations" has no disruptions, so it has no recommendations; the cyclone
  scenario carries the demo's actions. API test fixture gives the baseline its own synthetic
  strike news. `make test` 316 passed; lint, mypy, tsc, ESLint clean.

Done (CPA history and the real wait split, 2026-11-13; A-114…A-116):
- `uv run cpa-backfill --form sailed|gate`: CPA's date-range reports month by month (10 s apart,
  closed months re-read from the raw archive); the worker's daily CPA job adds the last 7 days.
  Sailed vessels 2023-01 → 2026-11: 5,549 berth stays. Gate in/out: CPA keeps only 2026-10-31
  onwards (new table `gate_flow_daily`, migration `1d1b2be5782e`; chart on Ports & Vessels).
- C4 split (`cportal_c4.service.berth_split`): GFW visit + CPA berth stay of the same ship →
  wait and berth time. 4,317 matched; wait P50 ~3 h every month, 17.5 % over a day, monthly P90
  1–7 days (congestion: Aug 2024, Mar–Jul 2025); berth P50 49–63 h. Model card updated.
- Real-mode KPI "Median wait for a berth" and Ships dock estimates use the split (conditional on
  the wait so far); break-bulk lighterage gets no dock estimate.
- Fixes: C4 now loads GFW visits only (CPA calls had leaked into the daily retrain since 11-08);
  PCS anchorage visits CPA never closed (ATAs up to 8 years old) are stale after 30 days: the
  live anchorage count fell from 88 to 17. GFW refreshed to 2026-11-09.
- Ops: Ollama models moved to the NUSHAN drive (user ran the sudo steps); Docker build cache
  older than 3 days pruned (system drive 12 GB free).

Done (2026-11-17; U-09, A-117…A-119):
- Daily brief on the Control Tower (`/brief`): template over structured rows, every number cited.
- Offline basemap switch (`NEXT_PUBLIC_MAP_SOURCE=local`, Protomaps PMTiles; download is a user task).
- Landing page with sign-up and login (`app_user`, scrypt, signed cookie, `proxy.ts`), on when
  `AUTH_SECRET` is set. Fix: the live socket leaked pooled sessions (pages hung under load).
- Deployment: Oracle Cloud VM (API + worker + Caddy), Neon, Vercel; scripts `deploy_db.sh`,
  `deploy_oracle.sh`, `deploy_vercel.sh`. Hugging Face dropped (Docker Spaces now need PRO).
- `docs/VIDEO_SCRIPT.md` (3 minutes). `make test` 324 passed; e2e 26 passed.
- Waiting on user: Oracle VM (`ORACLE_VM_IP`), Neon URLs, Vercel token (docs/USER_TASKS.md);
  then the agent runs the three deploy scripts in that order (db, oracle, vercel).

Deployment state (2026-11-17 04:20; A-120, A-121):
- Website live on Vercel: https://cportal-two.vercel.app (landing, sign-up, login; the app needs
  the API). Neon holds the data (290 MB copy, verified counts); an hourly transient user timer
  (`make cloud-refresh-timer`, lost on reboot) polls CPA into Neon so Neon can sleep in between.
- Render API not answering yet; the image works locally under Render's limits. User task: check
  Render logs, re-create the service in Virginia (next to Neon us-east-1), redeploy Vercel.

Done after the deploy work (2026-11-17, user away; "deepen the previous layers"):
- C4 berth-wait model (A-122): beats the 30-day baseline on the 2026 holdout (pinball 4.24 vs
  4.59 h); active locally and on Neon; the Ships table uses it for inbound and waiting ships.
- "Expected next" marks inbound ships past their declared ETA as overdue.
- C5: model_version writes sanitise numpy numbers and NaN (the likely cause of the failed VisA
  save; the VisA scoring itself was not re-run).
- C3 live traffic (A-123): the Mapbox live/typical factor on the Chattogram–Dhaka corridor
  (1.02 at 05:00 Dhaka) scales road legs that start in the next 3 h; plan notes say so.
- C5 held-out false alarms (A-124): `c5 recalibrate` (report by default, `--apply` to write);
  not applied (noisy on 9–27 normals); the card now gives honest held-out FPRs.
- Accessibility (polish checklist): `e2e/a11y.spec.ts` runs axe-core (WCAG 2 A/AA) on 9 pages in
  light and dark: no serious or critical violations (fixed: brief dots' ARIA, gallery badge contrast).
- Daily brief badge shows the modes of the data it summarises (was "no data").
- Cloud refresh (hourly CPA; every 6 h also news/hazard feeds, C2 events, Nexus) verified
  against Neon: 34 articles → 21 events, both scenarios refreshed.
- Layout checked at 1366×768 (Control Tower, Scenario Studio): fits.
- Checks: `make test` 330 passed; lint, mypy clean.

Resume here (next session): (1) Render: user task in docs/USER_TASKS.md, then
`scripts/deploy_vercel.sh` if the API URL changes, then an end-to-end check of
https://cportal-two.vercel.app (sign up, Control Tower, Ports, scenario switch); (2) deepen:
C1 LightGBM vs baseline on simulator labels, C2 LLM path quality, Nexus yard/lying evidence,
gate flows into C3 once a few weeks exist; (3) docs pass (README, screenshots) when the user asks.

Next (after deploy): C4 trained on the split (wait and berth as separate targets) → gate flows into C3 once
a few weeks have accrued → yard occupancy and lying containers as Nexus dwell evidence →
BD-bound aisstream collector → continue Scenario Studio → deepen C1–C5. Not checked yet: the
split against our own observed waits (none complete; the worker was down 2026-11-10 → 13).

Checks: `make test` 294 passed (after slice 2); slice 1: 289 passed (latency budgets included; before a host reboot they ran at
≈ 330 ms for every route, unchanged ones too); Control Tower e2e passes, screenshots refreshed.
Cosmetic gaps (noted, not fixed): the on-time badge wraps "47 %" onto two lines; most rows name
"schedules and connections" as the main driver.

Waiting on user: **Q-17** (copilot "Ask Nexus" / MCP server: skip, read-only copilot, or both).

---

Done (M7, C5 defect intelligence):
- **Data:** `uv run vis-fetch`: MVTec AD pill, capsule, carpet, leather (test sets, masks, 60
  normal training images each; NC) and StitchNet v2 (483 garment-stitching images, CC BY 4.0)
  into `data/raw/`, never committed (A-084).
- **`packages/c5_defect_intel`** (ADR-020, model card `docs/model-cards/c5-defect-intel.md`):
  DINOv2-S as ONNX on the CPU; AnomalyDINO-style few-shot and MuSc-style zero-shot scoring with
  heatmaps and tiling; thresholds at 5 % FPR on held-out normals; `c5 eval` writes the report,
  the gallery (`data/c5/`) and the live few-shot banks (`models/c5/`).
- **Lots:** ISO 2859-1 (Table 1 and Table 2-A, checked cell by cell against ANSI/ASQ Z1.4);
  model-assisted counts (confirmed = flagged and real); pharma always held for QA.
- **Risk and SPC:** beta-binomial lot risk per line (Brier vs base rate, reliability); p-chart
  and EWMA alarms. **Impact:** failed lot → order at risk → alert with rework, replacement, air
  and buyer-notice options, each with cost and benefit (C5-AC06). Plant lot quality now feeds C1.
- **Simulator (world 0.3.0):** finished-goods lots on factory lines, linked to their orders
  (`batch.order_id`, migration), a drifting line and a QA hero lot whose order is at risk.
- **Results:** image AUROC few-shot k = 8 / zero-shot: stitch 0.89 / 0.71, pill 0.97 / 0.95,
  capsule 0.96 / 0.93, carpet 1.00 / 1.00, leather 1.00 / 1.00 (pixel AUROC 0.96–0.99 on
  MVTec; textures scored untiled, A-091); ≈ 0.4 s per image on CPU (C5-AC02);
  few-shot rises with k (AC03); AQL tables and OC checks pass (AC04); lot risk Brier 0.046 vs
  0.057 base rate (AC05); 15 failed lots → 15 alerts, 32 costed options (AC06); 8.1 % of
  garment lots escape because the model misses defects (reported as the assistive cost).
- **Worker:** `c5:refresh` (inspect waiting lots, risk, impact). **API:** `/quality/summary`,
  `/quality/batches[/{id}]`, `/quality/lines[/{id}/spc]`, `/quality/gallery`, `POST
  /quality/inspections` (live, ≈ 0.5 s), `/quality/files/…`. **Web:** Quality Lab.
- **openrouteservice** (A-083): 429/403 handling and persisted answers.

- **Since the thin slice (2026-11-01):** MVTec carpet and leather evaluated (gallery, banks,
  model card); AnomalyCLIP baseline script, setup and manifest in
  `packages/c5_defect_intel/baselines/` (U-05: the user runs it); stack rebuilt (`make up`),
  quality routes 57–198 ms warm; `make test` 280 passed.

- **AnomalyCLIP baseline (C5-AC01, met):** user's run (U-05): stitch 0.67, pill 0.82, capsule
  0.90, textures ≈ 1.00; our methods beat it on every object category and tie on textures;
  ≈ 1.8× slower on CPU. Script now shows tqdm progress bars.

Not met yet (honest): VisA capsules
(optional download, U-04); thresholds over-shoot the 5 % FPR with 30 calibration images (stitch
14 %, capsule 9 %, carpet 25 %: MVTec test normals score above train normals); no evaluation
notebook yet (CLI + JSON).

Waiting on user:
- **VisA capsules: deferred** by the user (deepen C5 later). Data and split file are in
  `data/raw/DS-VIS-02/`; scoring ran, but saving the `model_version` row failed (psycopg
  parameter error, not yet diagnosed).
- Soft gate: deepen C5 (AnomalyCLIP, VisA, a notebook, few-shot upload flow) or move to M8?

---

Earlier (M6, C4 port dwell, Chattogram):
- **Data:** `uv run gfw-backfill`: 28,160 real GFW port visits (2023 →) and 164,651 anchorage
  presence rows (A-076); DMA AIS, all seven days in the inbox (03-01 re-fetched).
- **`packages/c4_port_dwell`** (ADR-019, model card `docs/model-cards/c4-port-dwell.md`):
  labels and cleaning; point-in-time features with an observer lag (leakage test, C4-AC07);
  L0 median; L1 LightGBM P10/P50/P90 + MAPIE CQR with TreeSHAP drivers; L2 random survival
  forest for remaining time; L3 direct LightGBM queue forecast with conformal bands.
- **Results (test 2026-07-10 → 09-08):** cargo dwell MAE −17.8 % vs median (C4-AC03), 80 %
  intervals cover 81–83 % (AC04), survival C-index 0.65 and IBS 0.162 vs 0.193 KM (AC05), queue
  MASE 1.16 vs 1.26 and WQL 0.071 vs 0.085 at 7 days (AC06).
- **Worker:** `c4:train` daily and after DS-AIS-02 ingests; replay predictions in `prediction`.
- **API:** `/ports/{locode}/forecast`, `/ports/{locode}/predictions`, `/vessels/{id}/prediction`
  (11–28 ms).
- **Web:** Ports & Vessels: snapshot slider, KPIs, anchorage fan chart with what happened,
  vessel table with departure windows and actual outcomes, drawer with drivers and the
  estimate's track. E2E test added.

Not met yet (honest): C4-AC02 (AIS state machine on DMA vs GFW), all-vessel AC03 (12.3 %),
queue band under-covers (69 %), satellite panel (Q-15 default: SAR counts + thumbnails), weather,
tide, holiday and C2-event features, vessel size, a TSFM, Mongla.

Resolved since: the user chose C5 next.

---

Earlier (M5, C3 routing):
- **`packages/c3_routing`** (ADR-018, model card `docs/model-cards/c3-routing-baseline.md`): own
  road graph from the Geofabrik extract (16,110 edges, motorway → secondary, 11 s); time-dependent
  truck speeds with a Dhaka rush-hour profile and the user-verified truck ban (08:00–20:00);
  road, road + rail (Kamalapur) and road + barge (Pangaon) chains; Monte Carlo P50/P90 and
  on-time probability; cost from cited tariffs; CO2e per leg from DESNZ rows; Pareto rank;
  departure sweep. Chattogram → Gazipur: 4 non-dominated plans in 1.3 s (C3-AC02).
- **Calibration vs ORS HGV** (C3-AC01): distances within 3.2 %, route times within 1.8 % after
  one factor; the factor (1.64) is reported, not applied (A-075, user task to find a real
  truck time).
- **Fix:** hour lookups (ban, profiles, timetables) now use Dhaka time; they ran on UTC (A-074).
- **API:** `/routes/places`, `/network/services`, `POST /routes/optimize`, `/routes/{id}`.
- **Web:** Route Planner: form, Pareto chart, route map, plan cards with mode mix and on-time
  odds, "when to leave" strip, cited factors. E2E test added.
- C2: `qwen3:4b` is the default `LLM_MODEL` (gold-set F1 0.43 vs rules 0.30; A-073).

Not met yet (honest): C3-AC05 (C2 closures and C4 dwell don't change plans yet), cargo
exemptions to the ban, a measured truck speed level; C2-AC01 F1 (rules 0.30).

Resolved since: the user chose C4 next; C3 deepening later.

---

Earlier (M4, C2 trade-news intelligence):
- **`packages/c2_trade_news`** (ADR-017, model card `docs/model-cards/c2-rules-baseline.md`):
  gazetteer + regex extraction with a character span for every field; relevance, type, places,
  start, duration, size, status; clustering into events (a hazard and the closures it causes are
  one event); severity and confidence (independent outlets, single-source cap 0.5); alerts.
  Real articles → real events; each scenario's synthetic articles → that scenario's events.
- **Local LLM** (`cportal_core.llm`, Ollama, JSON-schema constrained, grounded): a second
  opinion on the top-K, stored as predictions. `llama3.1:8b` rejected 12/12 with 9 ungrounded
  quotes; `qwen3:4b` is being pulled for a comparison.
- **`packages/nexus`** (A-064): buffer recommendations per open alert and scenario from C1's
  what-if and the safety-stock formula; accept / dismiss.
- **Worker:** `c2:process` every 15 min and after each news ingest (→ C1 refresh → buffers);
  `c2:llm` hourly when Ollama is reachable.
- **API:** `/events` (source, confidence, since filters), `/events/{id}` with mentions and
  evidence spans, `/alerts` + ack, `/recommendations?kind=buffer` + decision, `/events/extract`.
- **Web:** Disruption Radar: feed, event map, drawer with highlighted evidence, linked plants,
  buffer card with Accept / Dismiss. Hero scenario: one CYCLONE_STORM event at Chattogram from
  five reports (severity 0.80, confidence 0.67) and a buffer recommendation (≈ 2.4 days of cover
  on two inputs, benefit ≈ US$48k vs ≈ US$26 holding cost).
- **Data:** DMA AIS (DS-AIS-03) one day in the inbox + sample; Data Docked (DS-AIS-06) probed,
  internal use only (A-057, A-058). Ocean backdrop with glass cards (A-059).
- Tests: C2 unit tests (11), API tests for events / alerts / decisions, e2e for the Radar
  (6 Playwright tests green). Screenshots `docs/screenshots/disruption-radar-*`.

Not met yet (honest): C2-AC01/AC02 F1 (needs the gold labels), C2-AC07 backtest, GLiNER2
(deferred, A-060), grounded-LLM ≥ 95 % (llama3.1 fails it).

Resolved since: gold labels (F1 measured), `qwen3:4b` benchmarked, Ollama restarted, Q-12.

---

Earlier (M3, C1 supplier risk graph):
- **World v0.2** (A-051): 151 nodes (146 fictional facilities + Chattogram and two hubs), 955
  supply relationships, 140 open orders; four planted sole sources; capacities and stock from
  open-order demand. Seeding replaces a scenario's rows (A-052); seed ≈ 35–48 s.
- **`packages/c1_supplier_graph`** (ADR-016, model card `docs/model-cards/c1-baseline.md`):
  AND/OR removal test for single points of failure, dependency reach, HHI, centralities;
  TTS/TTR and performance impact as HiGHS LPs; daily cascade what-if with backorders,
  re-sourcing, gateway closures and hub reroutes; Monte Carlo P50/P90; transparent risk score
  with exact Shapley drivers; mitigation hints. Imports only core (lint contract).
- **Data:** `graph_metric`, `whatif_result` (one migration). Worker `c1:refresh` every 5 min by
  input fingerprint and immediately on `disruption.*` events; `c1.whatif` Monte Carlo job.
- **API:** `/graph` (network + map), `/graph/critical`, `/graph/nodes/{id}`, `POST
  /graph/whatif` (sync, or 202 with Monte Carlo), `/graph/whatif/{id}`. Risk views always use
  fictional names (Q-05).
- **Web:** Supplier Network page: layered network (Sigma.js) ↔ map, industry filter,
  leaderboard (single points of failure / TTS vs TTR / risk), node drawer (drivers, TTS vs TTR,
  inputs and HHI, linked events, orders with no other path), what-if panel with timeline,
  late orders and mitigations; ripple highlight on the graph.
- **Acceptance (C1-AC01–AC05):** 151 nodes; planted sources recalled 20/20 over five seeds
  (ranks 1–6), gateway first every time; TTS < TTR for every planted source; what-if < 2 s;
  200 Monte Carlo runs ≈ 11 s and reproducible; drivers exact. AC06: linked events raise the
  score ("Open disruption events linked +11" on Mill X) and pre-fill the what-if.
- Tests: 233 Python + 5 Playwright, all green; screenshots `docs/screenshots/supplier-network-*`.

Findings:
- In the hero scenario, Mill X's linked event is a 5-day delay, and plants hold ≥ 7.9 days of
  denim, so the default what-if shows no late orders; a 21-day outage makes 5 orders late
  (US$3.7M, P90 US$8.8M). The brief's "TTS 4 d < TTR 9 d" was illustrative; these are the
  model's numbers.
- DS-RISK-01's committed sample is an API error, so the registry said "verified" wrongly; now
  `blocked` (A-054).

In progress: nothing half-written.

Next (your choice at this gate):
- **Deepen C1:** Monte Carlo in the UI; LightGBM vs the baseline on simulator labels; GNN per
  Q-12; hazard from IBTrACS; SupplyGraph validation.
- **Or move to C2** (Disruption Radar, M4) with the local LLM: `llama3.1:latest` (8B Q4, 4.9 GB)
  is pulled; with ≈ 7 GB RAM and the Docker stack running it will be tight, so the plan is
  GLiNER-style extraction and rules first, the LLM only for the top-K articles.

Blockers: none.

Waiting on user: deepen C1 or move to C2; **Q-12** (GNN scope).

Known limits: cosmetic UI gaps are left as is (overlapping labels when zoomed out, small
nodes); the risk score is uncalibrated (no labels); the basemap needs internet.

---

Previous milestone (M2, kept for reference):

Done (M2, branch `m2-backbone`):
- **Worker** (`apps/worker`, `make worker` or the compose `worker` service): APScheduler jobs
  for the 7 verified live sources (GDELT GKG, RSS, ReliefWeb, openFDA, World Bank, Open-Meteo,
  GDACS) on their card cadences; two strikes then a 6 h cool-down and a `source.degraded`
  outbox event (ADR-011); raw archives with secrets redacted; outbox drained on
  LISTEN/NOTIFY with `FOR UPDATE SKIP LOCKED`; `scenario.run` job; JSON logs; stops cleanly
  on SIGTERM.
- **AIS replay:** the hero scenario's port DES re-rendered as aisstream frames through the real
  parser every 5 s (30×, 48 h loop), pushed to `ais_position_latest` with `pg_notify`.
- **API:** `/api/v1/kpis` (5 KPIs, each with its own badge), `/ws/live` (position snapshots
  when the scenario's replay clock moves), `/shipments?active=true`, richer `/sources`
  (licence, cadence, effective mode, failures, last error).
- **Web** (`apps/web`, ADR-015): Next.js 16 (Cache Components), Tailwind v4 Tidewater tokens,
  light/dark with a persisted toggle, scenario switcher (hero, baseline, real only), brand
  from `CPORTAL_BRAND_NAME`. Control Tower: KPI strip, live MapLibre anchorage map with legend
  and replay clock, disruption feed, open shipments. Data & Models: 48 sources with status,
  mode, freshness, rows and licence (NC flagged), scenario projections, models placeholder,
  attributions. Six other pages are labelled placeholders for M3–M8.
- **Compose:** `make demo` builds and starts db, migrate, api, worker and web, seeds, and
  restarts the worker; verified from empty volumes in a throwaway project (≈ 2 min; seed 32 s).
- **Tests:** 213 Python tests (incl. the replay-clock and active-shipment regressions), ruff,
  import-linter, mypy, `tsc`, ESLint; Playwright smoke (4 tests) green against compose.
  Screenshots (1280 px, light and dark) in [docs/screenshots/](screenshots/).
- Docs: ADR-015, decisions Q-07 answer and A-044…A-050, README quickstart.

Fixed during M2 checks: MapLibre 6's worker URL under the bundler, the map container collapsing
to 0 px under MapLibre's CSS, the first snapshot arriving before the map loaded, real AIS rows
freezing the replay clock, past-ETA shipments shown as in transit, the worker ignoring SIGTERM
for up to 30 s.

In progress:
- Nothing half-written.

Next (after G2):
1. M3 / C1: thin slice of the supplier risk graph (graph from the synthetic world, criticality
   metrics, what-if closure job, Supplier Network page). Ask Q-12 (GNN scope) first.
2. M4 / C2: trade-news intelligence with the local LLM (Ollama 0.40 is installed; no model
   pulled yet; ≈ 7 GB RAM suggests a 3–4 B model, to be proposed then).

Blockers: none.

Waiting on user:
- **G2 review** of the running stack (`make demo`, then http://127.0.0.1:3000).
- Q-12 at M3 start; the Ollama model choice at M4.
- Optional: more CPA berthing PDFs into `data/inbox/DS-PORT-07/`; Copernicus login.

Known limits (honest list):
- The basemap needs internet (OpenFreeMap); the offline Protomaps extract is planned for M8.
- AIS is synthetic replay: aisstream has no Bangladesh coverage (A-019, U-01).
- KPIs "mean wait" and "orders at risk" are observed or rule-based, not forecasts; forecasts
  arrive with C4 (M6) and Nexus (M8). The hero scenario's port effect is modest in DES v0.
- The e2e test checks the map's vessel count and idle state, not pixels; screenshots were
  reviewed by eye.

Data modes: DS-AIS-01=synthetic (replay of the scenario DES), DS-AIS-02=replay,
DS-SAT-04=replay, DS-PORT-01=replay, DS-PORT-05=replay, DS-PORT-07=replay (manual PDF),
DS-WX-01=live, DS-WX-02=live, DS-NEWS-02=live, DS-NEWS-03=live, DS-NEWS-04=live,
DS-PHARMA-01=live, DS-TRADE-03=live; the rest replay from committed samples or are off
(see the Data & Models page).

Model versions active: none (baselines register from M3).

Demo health: `make demo` → Control Tower shows the hero scenario (Cyclone SYN-01 + Mill X
delay) with moving vessels; golden path script comes in M8.
