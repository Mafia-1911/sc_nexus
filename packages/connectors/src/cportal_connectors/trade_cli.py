"""`python -m cportal_connectors.trade_cli fetch`: real data for C1's trade network (A-162).

Fetches UN Comtrade mirror flows with Bangladesh (DS-TRADE-01: what partners report shipping to
it and buying from it) and the partners' World Bank LPI (DS-TRADE-03) into the replay samples,
archiving every raw response in data/raw. `uv run ingest --replay DS-TRADE-01 DS-TRADE-03` then
loads them into `trade_flow` and `country_indicator` (idempotent upserts).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from cportal_core.paths import config_dir, raw_dir, samples_dir

from cportal_connectors.base import TokenBucket
from cportal_connectors.sources.ds_trade_01_comtrade import (
    BGD_M49,
    FILES,
    INPUT_GROUPS,
    OUTPUT_GROUPS,
    PREVIEW,
)
from cportal_connectors.sources.ds_trade_03_worldbank import BASE as WORLD_BANK

USER_AGENT = "Cportal/0.1.0 (Supply Chain Nexus research prototype)"
YEARS = (2024, 2023)
PREVIEW_CAP = 500  # rows per preview call
RETRY_STATUS = {429, 502, 503, 504}
LPI = "LP.LPI.OVRL.XQ"
ISO3 = re.compile(r"^[A-Z]{3}$")


def archive_dir(ds_id: str, day: str) -> Path:
    """data/raw/<DS-ID>/<day>, or a sibling `<day>-host` when that folder belongs to another user
    (the Docker worker creates it as root)."""
    for folder in (raw_dir(ds_id) / day, raw_dir(ds_id) / f"{day}-host"):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / ".write-test"
            probe.write_bytes(b"")
            probe.unlink()
            return folder
        except PermissionError:
            continue
    raise PermissionError(f"no writable raw folder for {ds_id}")


def fetch_json(
    client: httpx.Client,
    bucket: TokenBucket,
    url: str,
    params: dict[str, Any],
    archive: Path,
    name: str,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """Polite GET (rate-limited, two retries on 429/5xx), archived verbatim in the raw zone."""
    for attempt in range(3):
        bucket.acquire()
        response = client.get(url, params=params)
        if response.status_code in RETRY_STATUS and attempt < 2:
            try:
                wait = float(response.headers.get("retry-after", ""))
            except ValueError:
                wait = 2.0 ** (attempt + 2)
            sleep(min(max(wait, 1.0), 30.0))
            continue
        response.raise_for_status()
        stamp = datetime.now(UTC).strftime("%H%M%S")
        (archive / f"{stamp}_{name}.json").write_bytes(response.content)
        return response.json()
    raise RuntimeError(f"{name}: gave up after retries")


def mirror_rows(
    get: Callable[[dict[str, Any], str], Any], flow: str, groups: Sequence[str], year: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """All reporters' `flow` with Bangladesh for the code groups in one year. A call that hits the
    preview cap is split into single codes, so no rows are silently cut."""
    rows: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []
    queue = list(groups)
    while queue:
        codes = queue.pop(0)
        params = {
            "partnerCode": BGD_M49,
            "flowCode": flow,
            "period": str(year),
            "cmdCode": codes,
            "includeDesc": "true",
        }
        doc = get(params, f"{flow}_{year}_{codes.replace(',', '-')}")
        data = (doc or {}).get("data") or []
        if len(data) >= PREVIEW_CAP:
            if "," not in codes:
                raise RuntimeError(f"{codes} {year}: {len(data)} rows, at the preview cap")
            queue[:0] = codes.split(",")
            continue
        rows += data
        calls.append({"params": params, "rows": len(data)})
    return rows, calls


def write_sample(ds_id: str, stem: str, doc: Any, request: dict[str, Any]) -> Path:
    """A replay sample and its `.request.json` (compact JSON: the samples are committed)."""
    folder = samples_dir(ds_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.json"
    path.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    (folder / f"{stem}.request.json").write_text(json.dumps(request, indent=2), encoding="utf-8")
    return path


def countries(reporters: Any) -> tuple[dict[str, str], list[int]]:
    """ISO3 → Comtrade name for single countries (current entries only: the reference keeps
    expired ones such as "India (...1974)" under the same ISO3), and the M49 codes of groups."""
    names: dict[str, str] = {}
    groups: list[int] = []
    for r in (reporters or {}).get("results") or []:
        if r.get("isGroup"):
            groups.append(int(r["reporterCode"]))
            continue
        if r.get("entryExpiredDate"):
            continue
        iso = r.get("reporterCodeIsoAlpha3")
        if isinstance(iso, str) and len(iso) == 3:
            names[iso] = str(r.get("text") or r.get("reporterDesc") or iso)
    return names, sorted(groups)


def fetch(args: argparse.Namespace) -> int:
    captured = datetime.now(UTC)
    archive = archive_dir("DS-TRADE-01", captured.strftime("%Y-%m-%d"))
    bucket = TokenBucket.every(args.min_interval)
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    with httpx.Client(headers=headers, timeout=90.0, follow_redirects=True) as client:
        reporters = fetch_json(client, bucket, f"{FILES}/Reporters.json", {}, archive, "reporters")
        names, groups = countries(reporters)
        out = config_dir() / "c1_countries.json"
        out.write_text(json.dumps(dict(sorted(names.items())), indent=0) + "\n", encoding="utf-8")
        print(f"countries: {len(names)} names → {out.relative_to(config_dir().parent)}")

        def get(params: dict[str, Any], name: str) -> Any:
            return fetch_json(client, bucket, PREVIEW, params, archive, name)

        partners: dict[str, float] = {}
        for stem, flow, code_groups in (
            ("mirror_inputs_to_bgd", "X", INPUT_GROUPS),
            ("mirror_outputs_from_bgd", "M", OUTPUT_GROUPS),
        ):
            rows: list[dict[str, Any]] = []
            calls: list[dict[str, Any]] = []
            for year in YEARS:
                got, made = mirror_rows(get, flow, code_groups, year)
                rows += got
                calls += made
            for r in rows:
                iso = r.get("reporterISO")
                if isinstance(iso, str) and r.get("reporterCode") not in groups:
                    partners[iso] = partners.get(iso, 0.0) + float(r.get("primaryValue") or 0)
            note = (
                "Merged keyless preview calls (≤ 500 rows, one year each); rows unchanged. "
                f"Partner-reported {'exports to' if flow == 'X' else 'imports from'} Bangladesh."
            )
            path = write_sample(
                "DS-TRADE-01",
                stem,
                {"data": rows, "groups": groups},
                {
                    "method": "GET",
                    "url": PREVIEW,
                    "calls": calls,
                    "headers": {"user-agent": USER_AGENT},
                    "captured_at": captured.isoformat(),
                    "status": 200,
                    "transformed": True,
                    "note": note,
                },
            )
            print(f"{stem}: {len(rows)} rows in {len(calls)} calls → {path.name}")

        top = [iso for iso, _ in sorted(partners.items(), key=lambda kv: -kv[1])]
        codes = [iso for iso in top if ISO3.match(iso)][: args.lpi_countries]
        lpi_params = {"format": "json", "date": "2007:2026", "per_page": 2000}
        url = f"{WORLD_BANK}/country/{';'.join(codes)}/indicator/{LPI}"
        lpi_archive = archive_dir("DS-TRADE-03", captured.strftime("%Y-%m-%d"))
        doc = fetch_json(client, bucket, url, lpi_params, lpi_archive, "lpi_partners")
        rows_lpi = doc[1] if isinstance(doc, list) and len(doc) > 1 and doc[1] else []
        write_sample(
            "DS-TRADE-03",
            "lpi_partners",
            doc,
            {
                "method": "GET",
                "url": url,
                "params": lpi_params,
                "headers": {"user-agent": USER_AGENT},
                "captured_at": captured.isoformat(),
                "status": 200,
                "transformed": False,
                "note": f"LPI overall for the {len(codes)} largest trade partners of Bangladesh",
            },
        )
        with_value = sum(1 for r in rows_lpi if r.get("value") is not None)
        print(f"lpi_partners: {len(codes)} countries, {with_value} values → lpi_partners.json")
    print("next: uv run ingest --replay DS-TRADE-01 DS-TRADE-03")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trade_cli", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="Comtrade mirror flows + partner LPI into the samples")
    f.add_argument("--min-interval", type=float, default=3.0, help="seconds between calls")
    f.add_argument("--lpi-countries", type=int, default=40)
    args = parser.parse_args(argv)
    return {"fetch": fetch}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
