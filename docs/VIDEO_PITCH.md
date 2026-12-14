# ShipperFast: 3-minute pitch video (hackathon submission)

Structure: Problem → Solution → Demo → AI approach → Impact, 180 s. Narration is about 450 spoken words
(≈ 150 words a minute, a brisk pitch pace). If a take runs long, drop the lines marked *(trim)*.
Speak as "we". Two voices work well: one for problem, AI and impact, one for the demo.

`docs/VIDEO_SCRIPT.md` is the older click-by-click demo walk; this file follows the hackathon's
required structure.

---

## 0:00–0:30 · Problem (the vibe)

**On screen:** drone or stock shot of the Chattogram anchorage (or the Control Tower map zoomed
on the outer anchorage). Title card: **"Chattogram: one port, a whole export economy."**
Captions pop in as each fact is said: *"Typical wait: ~3 h"*, *"1 in 10 ships: > 2 days (2025)"*,
*"Cyclone · Hartal · Eid truck ban"*, *"EU duty-free ends 2032"*.

> A garment factory in Gazipur finishes an order on time, and still misses its ship.
> Bangladesh's garments and medicines leave mostly through one river port: Chattogram.
> A typical ship waits three hours. But in 2025, one in ten waited over two days.
> A cyclone, a hartal or an Eid truck ban stalls the whole corridor.
> Exporters' logistics teams find out late, by phone.
> And with duty-free access to Europe ending in 2032, there's no margin left for air-freight rescues.

## 0:30–1:00 · Solution

**On screen:** the landing page hero, *"See port delays long before they reach your orders."*,
then the "Five lenses, one decision" cards. Overlay three question chips: **When will it
arrive? · What's at risk? · What do we do?**

> We built ShipperFast, an AI control tower for the Chattogram–Dhaka corridor.
> For every order it answers three questions: when will it really arrive, what's at risk, and what should we do?
> It's built for Bangladesh: it knows Dhaka's daytime truck ban, that a hartal stops trucks but not trains,
> and it prices everything in taka.
> What's different: five AI models feed one decision, and every recommendation shows its evidence, cost and confidence.

## 1:00–2:00 · Demo (screen recording, 1280 px, light theme)

| Time | Screen and click | Narration |
|---|---|---|
| 1:00–1:12 | **Control Tower**, real data (LIVE badges visible): KPI strip, live port map, daily brief | "This is Chattogram today, live from the port authority's own schedule and berth reports, refreshed every fifteen minutes. Ships waiting, yards, gates, and a daily brief that cites every number." |
| 1:12–1:20 | Data selector (top right) → **Cyclone shuts Chattogram + denim mill flood**; hold on the SYNTHETIC badge | "Now a simulated shock, with fictional companies and a clear synthetic badge: a cyclone shuts the port and a denim mill floods." |
| 1:20–1:32 | **Disruption Radar** → "Chattogram port suspends cargo handling"; point at the fused confidence and the evidence quote | "News alone gives sixty-seven percent confidence. The cyclone alert from the hazard feed agrees, so evidence fusion lifts it to eighty-six, and every claim links to the sentence it came from." |
| 1:32–1:40 | **Supplier Network** → the Chattogram row at the top of the risk leaderboard | "The supplier graph names the single point of failure: the port. The network runs out before the port can recover." |
| 1:40–1:50 | **Disruption Radar → Feeds** → "Tropical Cyclone SYN-01" → **Accept** on "Export via BDMGL" | "So the system proposes exporting through Mongla: worth about eighty-nine thousand dollars, at ninety-five percent confidence. Nothing happens until a person clicks Accept." |
| 1:50–2:00 | **Route Planner** → Chattogram → Gazipur → **Plan route**; the "Disruptions on this route" card and the road / rail / barge options | "Trucks now wait at the closed port: on-time odds fall from ninety-four to fourteen percent, and the planner lays out road, rail and river barge by time, cost and CO2." |

## 2:00–2:30 · AI approach

**On screen:** a single input → AI → output diagram (build it as one slide; animate left to right).
Under it, a Quality Lab defect heatmap on a stitching image fades in when "vision" is said.

```
INPUT (free, open data)          AI (CPU-only)                                   OUTPUT
Port authority schedule  ──►  C4 Port dwell: LightGBM quantiles + conformal  ──►  Berth & leave P10/P50/P90
27k real port calls (GFW)      bands, survival forest for time remaining
News (GDELT)             ──►  C2 Rules + local LLM, must quote its source    ──►  Located, dated disruptions
Hazard alerts (GDACS)    ──►  Nexus Bayesian evidence fusion                 ──►  Fused confidence
Supplier & order graph   ──►  C1 Knowledge graph + survival LP + Monte Carlo ──►  Single points of failure
OSM roads, rail, barge   ──►  C3 Monte Carlo multimodal planner, Pareto      ──►  Door ETA, P(on time), CO2e
Factory inspection photos──►  C5 DINOv2 few-shot anomaly detection           ──►  Defect heatmaps, lot risk
                                                                                ▼
                                    Costed actions · human Accept / Dismiss · buyer tracking link
Rule: every model must beat a simple baseline on a time-based holdout.
```

> In: open data, from twenty-seven thousand real port calls to news, hazard alerts and factory photos.
> Port dwell uses gradient-boosted quantile models with conformal bands: eighteen percent better than the baseline for cargo ships.
> News runs through rules and a local LLM that must quote its source.
> A knowledge graph finds single points of failure.
> A DINOv2 vision model spots defects from just eight good samples.
> Out: arrival times with on-time odds, and costed actions.
> *(trim)* Every model must beat a simple baseline.

## 2:30–3:00 · Impact and next step

**On screen:** **Scenario Studio**, "with vs without" columns, then a KPI card:
*Revenue at risk US$1.87M → US$1.20M · OTIF +1.6 pts · Net +US$98K (simulated cyclone)* ·
*Storm warnings 34–53 h ahead (real backtest 2023–2026)*. Then a "Next" card, then the closing
title with the tagline in English and Bangla (see Localization below).

> In the simulated cyclone, accepting the actions cuts revenue at risk by a third and nets about ninety-eight thousand dollars.
> On three years of real port data, the storms we caught were flagged thirty-four to fifty-three hours early,
> *(trim)* and we publish what we missed.
> It runs today, on free data and an ordinary CPU.
> Next: pilots with Gazipur and Savar exporters, Bangla news and interface, then Mongla and Payra.
> ShipperFast: see port delays long before they reach your orders.

The pilots line is a placeholder: change it to your team's real next step before recording.

---

## Requirement checklist

| Requirement | Where it is met |
|---|---|
| 180 s structured pitch | Five segments, timed above |
| Clear problem and user | 0:00–0:30: logistics managers at garment and pharma exporters; the Gazipur factory story |
| AI-native approach | 2:00–2:30: quantile ML with conformal intervals, grounded LLM, knowledge graph, vision foundation model, evidence fusion |
| Input → AI → output | The 2:00 diagram, narrated "In: … Out: …" |
| Demo or prototype | 1:00–2:00: the working app, real data then the simulated scenario |
| Bangla / localization | 0:30 (truck ban, hartal, taka), 2:30 (Bangla news and interface next), Bangla tagline on the closing card |
| Impact and KPIs | 2:30: revenue at risk, OTIF, net value, warning lead time; potential users on the closing card |

## Localization: what to say and what not to claim

Built and safe to show: prices in taka at the World Bank's 2025 rate, times in Bangladesh
Standard Time, Dhaka's daytime truck ban in the route planner, hartals stopping trucks while rail
and barge run, every spelling of the port (Chattogram / Chittagong / Ctg) in the news reader,
LDC-graduation duty in the Tariff Monitor, and the Bangla font already loaded in the app.

Not built yet, so say it as "next": Bangla-language news (English only today, Q-10) and a Bangla
interface. The Eid truck ban is part of the problem; the route planner does not model it yet.

Closing card, optional Bangla line (have a native speaker check it):
**বন্দরের দেরি আপনার অর্ডারে পৌঁছানোর অনেক আগেই দেখুন।**
Bangla subtitles for the whole video are a cheap extra point if time allows.

## Fact sheet (every number in the narration, with its source)

| Claim | Value | Source |
|---|---|---|
| Typical wait at Chattogram | P50 3.3 h (2025) | `docs/model-cards/c4-port-dwell.md`, CPA berth split |
| One in ten waited over two days | P90 52.2 h (2025) | same table |
| Duty-free access to Europe ends | 24 Nov 2032 (EBA, after LDC graduation on 24 Nov 2029) | `docs/DECISIONS.md` A-150 (UN GA A/81/L.8; primary text still to verify) |
| Port authority data every 15 min | CPA TOS + PCS fast poll | `apps/worker/src/cportal_worker/cpa.py` |
| News 67 % → fused 86 % | 0.665 → 0.859 | `docs/model-cards/nexus-fusion.md` |
| Export via Mongla | US$88.8K at 0.95 | `docs/model-cards/nexus-recommendations.md` |
| On-time 94 % → 14 % | Chattogram → Gazipur road, cyclone scenario | `docs/model-cards/c3-routing-baseline.md` (A-148) |
| 27,000 real port calls | 27,315 GFW visits, 2023 → Oct 2026 | `docs/model-cards/c4-port-dwell.md` |
| 18 % better on cargo ships | MAE 75.7 h vs 92.1 h; 80 % band covers 83 % | same card |
| Defects from eight good samples | DINOv2 few-shot k = 8: image AUROC 0.89 (stitch) to 0.97 (pill) | `docs/model-cards/c5-defect-intel.md` |
| Revenue at risk cut by a third | US$1.87M → US$1.20M (P90), OTIF +1.6 pts, net +US$98.4K | `docs/model-cards/nexus-studio.md` (synthetic scenario) |
| Storm warnings 34–53 h ahead | 3 of 7 alerts matched (precision 0.43); recall 2 of 28 episodes | `docs/model-cards/nexus-backtest.md` (real data) |

If a judge asks: the LLM's grounding target (95 %) is not met, so it stays a second opinion and
ungrounded fields are dropped; the backtest's recall is low (most port slowdowns were Eid and
unrest, which the hazard feed cannot see). Saying so is part of the pitch's credibility.

## Recording notes

- Record the demo on `make demo` (local) or refresh the hosted site first: its data has been
  stale since 20 Nov (`make cloud-refresh-timer`, then `make cloud-tariffs`). Live numbers change:
  read the 1:00 segment's figures off the screen.
- Run `make golden` just before the take: it resets accepted decisions so **Accept** is clickable.
- Keep the default fictional company names (do not set `CPORTAL_NAME_PACK=bd_demo`).
- Credits on the closing card: port visits © Global Fishing Watch (CC BY-NC 4.0); stitch images
  StitchNet v2 (CC BY 4.0); if you show pill or capsule images, MVTec AD (CC BY-NC-SA 4.0);
  map © OpenStreetMap contributors.
- Backup footage if a page misbehaves: `docs/screenshots/` (light and dark per page).
