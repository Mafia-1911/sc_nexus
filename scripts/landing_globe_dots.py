"""Land dots for the landing page's 3D globe (apps/web/components/landing/globe.tsx).

Samples a Fibonacci sphere (evenly spaced points) and keeps the points on land, using Natural
Earth's 1:110m land polygons. Natural Earth is in the public domain
(https://www.naturalearthdata.com/about/terms-of-use/); the raw download is cached in
`data/cache/landing/` (gitignored) and only the derived dots are committed.

Output: `apps/web/components/landing/land-dots.json` (bundled with the lazily loaded globe, so
logged-out visitors get it too): `{"n": count, "q": 10, "d": [lat*10, lon*10, ...]}`, integers in
tenths of a degree (~10 km, plenty for dots on a 500 px globe).

    uv run python scripts/landing_globe_dots.py [points]
"""

from __future__ import annotations

import json
import math
import sys
import urllib.request
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parents[1]
URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
    "ne_110m_land.geojson"
)
CACHE = ROOT / "data" / "cache" / "landing" / "ne_110m_land.geojson"
OUT = ROOT / "apps" / "web" / "components" / "landing" / "land-dots.json"


def land() -> object:
    if not CACHE.exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "cportal-landing/0.1"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            CACHE.write_bytes(resp.read())
    doc = json.loads(CACHE.read_text())
    return prep(unary_union([shape(f["geometry"]) for f in doc["features"]]))


def fibonacci(n: int) -> list[tuple[float, float]]:
    """n evenly spaced (lat, lon) points on the sphere."""
    golden = math.pi * (3 - math.sqrt(5))
    pts = []
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        lon = math.degrees((golden * i) % (2 * math.pi)) - 180
        pts.append((math.degrees(math.asin(y)), lon))
    return pts


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 18000
    geom = land()
    dots = [
        (lat, lon)
        for lat, lon in fibonacci(n)
        if lat > -60 and geom.contains(Point(lon, lat))  # type: ignore[attr-defined]
    ]
    flat = [v for lat, lon in dots for v in (round(lat * 10), round(lon * 10))]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"n": len(dots), "q": 10, "d": flat}, separators=(",", ":")))
    print(f"{len(dots)} land dots of {n} → {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
