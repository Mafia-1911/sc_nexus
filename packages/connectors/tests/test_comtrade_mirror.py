"""DS-TRADE-01 mirror parser (A-162): totals only, groups and odd rows skipped."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from cportal_connectors.canonical import ParseContext
from cportal_connectors.sources.ds_trade_01_comtrade import parse_mirror
from cportal_connectors.trade_cli import countries, mirror_rows
from cportal_core.enums import DataMode
from cportal_core.schemas.records import TradeFlowRecord


def _row(**kw: object) -> dict[str, object]:
    base: dict[str, object] = {
        "reporterCode": 156,
        "reporterISO": "CHN",
        "partnerISO": "BGD",
        "flowCode": "X",
        "cmdCode": "60",
        "period": "2024",
        "primaryValue": 1.5e9,
        "netWgt": 0,
        "partner2Code": 0,
        "motCode": 0,
        "customsCode": "C00",
    }
    return base | kw


def test_parse_mirror_keeps_totals_and_maps_flows() -> None:
    doc = {
        "groups": [97],
        "data": [
            _row(),
            _row(reporterISO="DEU", reporterCode=276, flowCode="M", cmdCode="61"),
            _row(reporterCode=97, reporterISO="EUR"),  # a country group
            _row(motCode=2100),  # a mode-of-transport breakdown, not the total
            _row(partnerISO="IND"),  # not Bangladesh
            _row(flowCode="RX"),  # re-exports: not used
        ],
    }
    ctx = ParseContext(
        "DS-TRADE-01", DataMode.REPLAY, fetched_at=datetime(2026, 12, 15, tzinfo=UTC)
    )
    out = [r for r in parse_mirror(json.dumps(doc).encode(), ctx) if isinstance(r, TradeFlowRecord)]
    assert [(r.reporter_iso3, r.flow, r.hs_code) for r in out] == [
        ("CHN", "export", "60"),
        ("DEU", "import", "61"),
    ]
    first = out[0]
    assert first.is_mirror and first.year == 2024 and first.value_usd == 1.5e9
    assert first.net_wgt_kg is None
    assert first.available_at == datetime(2026, 12, 15, tzinfo=UTC)


def test_countries_skip_expired_entries_and_collect_groups() -> None:
    ref = {
        "results": [
            {"reporterCode": 356, "text": "India (...1974)", "reporterCodeIsoAlpha3": "IND",
             "entryExpiredDate": "1974-12-31T00:00:00", "isGroup": False},
            {"reporterCode": 699, "text": "India", "reporterCodeIsoAlpha3": "IND",
             "isGroup": False},
            {"reporterCode": 97, "text": "EU", "reporterCodeIsoAlpha3": "EUR", "isGroup": True},
        ]
    }  # fmt: skip
    names, groups = countries(ref)
    assert names == {"IND": "India"} and groups == [97]


def test_mirror_rows_split_a_call_at_the_preview_cap() -> None:
    calls: list[str] = []

    def get(params: dict[str, object], name: str) -> dict[str, object]:
        codes = str(params["cmdCode"])
        calls.append(codes)
        rows = 500 if "," in codes else 3
        return {"data": [{"cmdCode": codes}] * rows}

    rows, made = mirror_rows(get, "X", ["52,60"], 2024)
    assert calls == ["52,60", "52", "60"]
    assert len(rows) == 6 and [c["rows"] for c in made] == [3, 3]
