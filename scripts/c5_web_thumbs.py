"""Quality Lab thumbnails for the hosted website (feedback 2026-12-15, A-157).

The gallery files live in `data/c5/gallery/` (gitignored, bind-mounted, not in the API image),
so the hosted site had none. This writes a 256 px WebP of every gallery image and heatmap to
`apps/web/public/c5/gallery/<category>/<stem>.webp`, served by the website's CDN; the web's
`fileUrl` maps `gallery/…jpg|png` there. Re-run after `make c5` adds images:

    uv run --no-sync python scripts/c5_web_thumbs.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "c5" / "gallery"
OUT = ROOT / "apps" / "web" / "public" / "c5" / "gallery"
SIZE = (256, 256)


def main() -> None:
    if not SRC.is_dir():
        raise SystemExit(f"no gallery at {SRC}: run the C5 pipeline first")
    made = kept = 0
    for f in sorted(SRC.rglob("*")):
        if f.suffix not in (".jpg", ".png") or not f.is_file():
            continue
        target = OUT / f.parent.name / f"{f.stem}.webp"
        if target.exists() and target.stat().st_mtime >= f.stat().st_mtime:
            kept += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(f) as im:
            heat = f.stem.endswith("_heat")
            im.thumbnail(SIZE)
            img = im if heat else im.convert("RGB")  # heatmaps keep their alpha
            img.save(target, "WEBP", quality=60 if heat else 72, method=6)
        made += 1
    size = sum(p.stat().st_size for p in OUT.rglob("*.webp"))
    print(f"thumbnails: {made} written, {kept} up to date, {size / 1e6:.1f} MB in {OUT}")


if __name__ == "__main__":
    main()
