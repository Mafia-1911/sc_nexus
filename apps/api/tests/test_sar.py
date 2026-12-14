"""F-2: a SAR pass splits into AIS-matched (a flag) and unmatched (empty flag) detections."""

from __future__ import annotations

from datetime import UTC, datetime

from cportal_api.routers.ports import _sar_pass

DAY = datetime(2026, 10, 17, tzinfo=UTC)


def test_flagged_detections_are_matched_and_empty_flags_are_dark() -> None:
    rows = [
        {"flag": "PAN", "detections": 14},
        {"flag": "", "detections": 43},
        {"flag": "BGD", "detections": 15},
        {"flag": "MHL", "detections": 7},
    ]
    p = _sar_pass(DAY, 79, rows)
    assert (p.total, p.matched, p.dark) == (79, 36, 43)
    assert [f.flag for f in p.top_flags] == ["BGD", "PAN", "MHL"]


def test_rows_without_any_flag_carry_no_matching() -> None:
    """The synthetic world stores flag None: no split is shown rather than 100 % dark."""
    p = _sar_pass(DAY, 33, [{"flag": None, "detections": 33}])
    assert p.total == 33 and p.matched is None and p.dark is None and p.top_flags == []
