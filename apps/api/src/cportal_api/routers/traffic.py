"""/traffic: the Route Planner's traffic layer (U-07): live where a source has it, modelled always.

Live: Mapbox traffic vector tiles (DS-TRAF-02; TomTom has no Bangladesh coverage, A-103),
proxied so the token never reaches a browser (rule 8), Bangladesh only, cached 5 minutes to
stay inside the free tier. Modelled: C3's own hour-of-day profile (a Dhaka zone and the
corridor) and the central-Dhaka truck ban, labelled as a model, not live data.
"""

from __future__ import annotations

import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import httpx
from cportal_c3.priors import load_priors
from cportal_core.settings import get_settings
from fastapi import APIRouter, HTTPException, Query, Response
from shapely.geometry import LineString

from cportal_api.deps import meta
from cportal_api.schemas import Envelope, Meta

router = APIRouter(tags=["traffic"])
TILE = "https://api.mapbox.com/v4/mapbox.mapbox-traffic-v1/{z}/{x}/{y}.vector.pbf"
BD = (20.3, 87.8, 26.9, 92.9)  # lat_min, lon_min, lat_max, lon_max (Bangladesh, with margin)
TTL_S = 300
_cache: dict[tuple[int, int, int], tuple[float, bytes]] = {}
DHAKA = timezone(timedelta(hours=6))
ATTRIBUTION = "© Mapbox © OpenStreetMap"


def _tile_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    n = 2.0**z

    def lat(yy: float) -> float:
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / n))))

    return lat(y + 1), x / n * 360 - 180, lat(y), (x + 1) / n * 360 - 180


def _in_bangladesh(z: int, x: int, y: int) -> bool:
    s, w, n, e = _tile_bounds(z, x, y)
    return not (n < BD[0] or s > BD[2] or e < BD[1] or w > BD[3])


@router.get("/traffic/status", response_model=Envelope[dict[str, Any]])
def status() -> Envelope[dict[str, Any]]:
    live = bool(get_settings().secret("MAPBOX_TOKEN"))
    return Envelope(
        data={
            "live": live,
            "live_source": "DS-TRAF-02 Mapbox traffic" if live else None,
            "attribution": ATTRIBUTION if live else None,
            "modelled_source": "C3 hour-of-day profile and truck ban (estimates)",
            "note": "Bangladesh: live congestion lines where Mapbox has them; TomTom has none",
        },
        meta=meta([], None),
    )


DIRECTIONS = "https://api.mapbox.com/directions/v5/mapbox/driving-traffic/{a};{b}"
CORRIDOR = ((91.8070, 22.3120), (90.4260, 23.7320))  # Chattogram port gate → Kamalapur ICD
_factor: dict[str, Any] = {}


def live_factor() -> float | None:
    """Live / typical driving time on the Chattogram-Dhaka corridor (Mapbox, A-123), cached 10
    minutes; None without a token or when Mapbox has no typical time. Clamped to [0.7, 2.5]."""
    token = get_settings().secret("MAPBOX_TOKEN")
    if not token:
        return None
    if _factor and time.monotonic() - _factor["at"] < 600:
        return _factor["value"]
    (ax, ay), (bx, by) = CORRIDOR
    value = None
    try:
        r = httpx.get(DIRECTIONS.format(a=f"{ax},{ay}", b=f"{bx},{by}"),
                      params={"access_token": token, "overview": "false"}, timeout=10)  # fmt: skip
        route = (r.json().get("routes") or [{}])[0] if r.status_code == 200 else {}
        if route.get("duration") and route.get("duration_typical"):
            value = round(min(2.5, max(0.7, route["duration"] / route["duration_typical"])), 3)
    except (httpx.HTTPError, ValueError):
        value = None
    _factor.update(at=time.monotonic(), value=value)
    return value


@router.get("/traffic/factor", response_model=Envelope[dict[str, Any]])
def factor() -> Envelope[dict[str, Any]]:
    """The live road factor the Route Planner applies to legs starting in the next 3 h."""
    return Envelope(
        data={
            "factor": live_factor(),
            "corridor": "Chattogram port gate → Kamalapur ICD",
            "source": "DS-TRAF-02 Mapbox driving-traffic (live / typical)",
        },
        meta=meta([], None),
    )


@router.get("/traffic/tiles/{z}/{x}/{y}.pbf")
def tile(z: int, x: int, y: int) -> Response:
    if not 6 <= z <= 16 or not _in_bangladesh(z, x, y):
        raise HTTPException(404, "outside the served area")
    token = get_settings().secret("MAPBOX_TOKEN")
    if not token:
        raise HTTPException(404, "no live traffic source configured")
    key = (z, x, y)
    hit = _cache.get(key)
    if hit is not None and time.monotonic() - hit[0] < TTL_S:
        body = hit[1]
    else:
        r = httpx.get(TILE.format(z=z, x=x, y=y), params={"access_token": token}, timeout=15)
        if r.status_code == 404:
            body = b""
        elif r.status_code != 200:
            raise HTTPException(502, f"Mapbox answered {r.status_code}")
        else:
            body = r.content  # httpx has already undone the gzip transfer encoding
        _cache[key] = (time.monotonic(), body)
    if not body:
        return Response(status_code=204)
    return Response(
        content=body,
        media_type="application/x-protobuf",
        headers={"cache-control": f"public, max-age={TTL_S}"},
    )


# Road speeds on the main corridors (A-158): Mapbox's congestion tiles hold only a few "low"
# segments per Dhaka tile and its directions congestion is "unknown" across Bangladesh, but the
# driving-traffic profile still returns a speed per road segment (live where Mapbox has probe
# data, its typical speed for the hour elsewhere). Drawn by speed band, labelled as such.
DHAKA_PTS = {
    "gabtoli": (90.3443, 23.7838), "jatrabari": (90.4347, 23.7104), "mirpur10": (90.3687, 23.8069),
    "motijheel": (90.4172, 23.7330), "airport": (90.4086, 23.8513), "dhanmondi": (90.3760, 23.7465),
    "gulshan": (90.4125, 23.7925),
}  # fmt: skip
ROADS = [  # (from, to): C3 places or the Dhaka points above
    ("BDCGP", "BDKAM"), ("BDKAM", "gazipur"), ("BDKAM", "savar"), ("savar", "dhaka_epz"),
    ("BDKAM", "narayanganj"), ("gazipur", "bhaluka"), ("BDCGP", "cepz"), ("BDCGP", "kepz"),
    ("BDMGL", "BDKAM"), ("tongi", "dhaka_epz"), ("gabtoli", "jatrabari"),
    ("mirpur10", "motijheel"), ("airport", "jatrabari"), ("gulshan", "dhanmondi"),
]  # fmt: skip
BANDS = ((40.0, "free"), (25.0, "moderate"), (12.0, "heavy"), (0.0, "severe"))  # km/h floors
SPEEDS_TTL_S = 600
_speeds: dict[str, Any] = {}
_speeds_lock = threading.Lock()


def _band(kmh: float) -> str:
    return next(name for floor, name in BANDS if kmh >= floor)


def _point(key: str, places: dict[str, Any]) -> tuple[float, float]:
    if key in DHAKA_PTS:
        return DHAKA_PTS[key]
    p = places[key]
    return float(p["lon"]), float(p["lat"])


def _runs(
    coords: list[list[float]], speeds: list[float | None], dist: list[float]
) -> list[dict[str, Any]]:
    """Consecutive segments in one speed band, merged and simplified (~15 m)."""
    out: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for i, v in enumerate(speeds):
        if v is None or i + 1 >= len(coords):
            continue
        kmh = v * 3.6
        band = _band(kmh)
        if cur is not None and cur["band"] == band and cur["coords"][-1] == coords[i]:
            cur["coords"].append(coords[i + 1])
            cur["m"] += dist[i]
            cur["mt"] += dist[i] / max(v, 0.1)
        else:
            cur = {"band": band, "coords": [coords[i], coords[i + 1]], "m": dist[i],
                   "mt": dist[i] / max(v, 0.1)}  # fmt: skip
            out.append(cur)
    feats = []
    for r in out:
        line = LineString(r["coords"]).simplify(0.00015)
        feats.append({
            "type": "Feature",
            "properties": {"band": r["band"], "speed_kmh": round(r["m"] / r["mt"] * 3.6, 1),
                           "km": round(r["m"] / 1000, 2)},
            "geometry": {"type": "LineString",
                         "coordinates": [[round(x, 5), round(y, 5)] for x, y in line.coords]},
        })  # fmt: skip
    return feats


def _road(a: tuple[float, float], b: tuple[float, float], token: str) -> list[dict[str, Any]]:
    r = httpx.get(
        DIRECTIONS.format(a=f"{a[0]},{a[1]}", b=f"{b[0]},{b[1]}"),
        params={"access_token": token, "annotations": "speed,distance", "overview": "full",
                "geometries": "geojson"},
        timeout=15,
    )  # fmt: skip
    if r.status_code != 200:
        return []
    route = (r.json().get("routes") or [{}])[0]
    ann = (route.get("legs") or [{}])[0].get("annotation") or {}
    coords = (route.get("geometry") or {}).get("coordinates") or []
    return _runs(coords, ann.get("speed") or [], ann.get("distance") or [])


def road_speeds() -> dict[str, Any] | None:
    """All corridors, fetched in parallel, cached 10 minutes; None without a Mapbox token."""
    token = get_settings().secret("MAPBOX_TOKEN")
    if not token:
        return None
    with _speeds_lock:
        if _speeds and time.monotonic() - _speeds["at"] < SPEEDS_TTL_S:
            return _speeds["value"]
        places = load_priors().places
        pairs = [(_point(a, places), _point(b, places)) for a, b in ROADS]
        with ThreadPoolExecutor(max_workers=6) as pool:
            parts = list(pool.map(lambda ab: _safe_road(ab[0], ab[1], token), pairs))
        feats = [f for part in parts for f in part]
        km: dict[str, float] = {}
        for f in feats:
            km[f["properties"]["band"]] = km.get(f["properties"]["band"], 0) + f["properties"]["km"]
        value = {
            "geojson": {"type": "FeatureCollection", "features": feats},
            "bands_kmh": {"free": "≥ 40", "moderate": "25–40", "heavy": "12–25", "severe": "< 12"},
            "km_by_band": {k: round(v, 1) for k, v in km.items()},
            "roads": sum(1 for p in parts if p),
            "fetched_at": datetime.now(UTC).isoformat(),
        }
        _speeds.update(at=time.monotonic(), value=value)
        return value


def _safe_road(a: tuple[float, float], b: tuple[float, float], token: str) -> list[dict[str, Any]]:
    try:
        return _road(a, b, token)
    except (httpx.HTTPError, ValueError, KeyError):
        return []


@router.get("/traffic/speeds", response_model=Envelope[dict[str, Any]])
def speeds() -> Envelope[dict[str, Any]]:
    """Road speed by segment on the main corridors now (Mapbox driving-traffic), by band."""
    value = road_speeds()
    if value is None:
        raise HTTPException(404, "no live traffic source configured")
    n = len(value["geojson"]["features"])
    return Envelope(
        data=value,
        meta=Meta(
            mode="live" if n else "none",
            modes={"live": n} if n else {},
            sources=["DS-TRAF-02"],
            as_of=datetime.fromisoformat(value["fetched_at"]),
            note="Mapbox driving-traffic speeds: live where Mapbox has probe data, its typical "
            "speed for this hour elsewhere. Refreshed every 10 minutes.",
        ),
    )


def _circle(lat: float, lon: float, km: float, n: int = 72) -> list[list[float]]:
    dlat = km / 111.32
    dlon = km / (111.32 * math.cos(math.radians(lat)))
    ring = [
        [round(lon + dlon * math.cos(2 * math.pi * i / n), 5),
         round(lat + dlat * math.sin(2 * math.pi * i / n), 5)]
        for i in range(n)
    ]  # fmt: skip
    return [*ring, ring[0]]


@router.get("/traffic/modelled", response_model=Envelope[dict[str, Any]])
def modelled(
    hour: int | None = Query(default=None, ge=0, le=23, description="Dhaka hour; default now"),
) -> Envelope[dict[str, Any]]:
    """C3's congestion model as map zones for one hour: speed factor in the Dhaka zone and on the
    corridor (1 = free flow), and the central-Dhaka truck ban when it is in force."""
    p = load_priors()
    road = p["road"]
    h = datetime.now(UTC).astimezone(DHAKA).hour if hour is None else hour
    centre = road["dhaka_centre"]
    dhaka = float(road["profile"]["dhaka"][h])
    corridor = float(road["profile"]["corridor"][h])
    start, end, radius_km, _ = p.truck_ban()
    ban = start <= h < end if start < end else (h >= start or h < end)
    features = [
        {
            "type": "Feature",
            "properties": {"zone": "dhaka", "factor": dhaka,
                           "label": f"Dhaka: trucks at {dhaka:.0%} of free-flow speed (modelled)"},
            "geometry": {"type": "Polygon", "coordinates": [_circle(centre["lat"], centre["lon"],
                                                                    float(road["dhaka_radius_km"]))]},
        },
        {
            "type": "Feature",
            "properties": {"zone": "truck_ban", "active": ban,
                           "label": f"Truck ban {start:02d}:00–{end:02d}:00 "
                                    f"({'in force' if ban else 'lifted'})"},
            "geometry": {"type": "Polygon", "coordinates": [_circle(centre["lat"], centre["lon"],
                                                                    float(radius_km))]},
        },
    ]  # fmt: skip
    return Envelope(
        data={
            "hour": h,
            "corridor_factor": corridor,
            "geojson": {"type": "FeatureCollection", "features": features},
            "source": "C3 hour-of-day profile and truck ban (estimates, config/priors/c3.yaml)",
        },
        meta=meta([], None, note="modelled, not live"),
    )
