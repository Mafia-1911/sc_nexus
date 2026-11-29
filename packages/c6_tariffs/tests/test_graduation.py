"""LDC graduation cliff (A-150): ranges after each market's preference ends, never a guess."""

from __future__ import annotations

import datetime as dt

import pytest
from cportal_c6 import graduation
from cportal_c6.schemas import CellOut


def _cell(hs6: str, market: str, eff: float | None, base: float | None, add: float = 0.0,
          resolved: bool = True, ceiling: bool = False) -> CellOut:  # fmt: skip
    return CellOut(
        market=market, hs6=hs6, origin="BGD", effective_pct_min=eff, effective_pct_max=eff,
        is_resolved=resolved, is_stale=False, is_ceiling=ceiling, base_pct=base,
        preference_pct=0.0, additional_pct=add, n_lines=1, note_ids=[], sources=[],
        data_mode="replay",
    )  # fmt: skip


def _spec(market: str) -> dict:
    return graduation.config()["markets"][market]


def test_eu_garments_lose_eba_for_a_standard_gsp_range() -> None:
    assert graduation.after(_cell("610910", "EUN", 0.0, 12.0), _spec("EUN")) == (9.6, 12.0)


def test_eu_non_textiles_range_from_free_to_mfn() -> None:
    assert graduation.after(_cell("960200", "EUN", 0.0, 5.0), _spec("EUN")) == (0.0, 5.0)


def test_uk_range_is_free_to_mfn_plus_surcharges() -> None:
    assert graduation.after(_cell("610910", "GBR", 0.0, 12.0, add=2.0), _spec("GBR")) == (2.0, 14.0)


def test_us_is_unchanged_and_no_data_markets_stay_an_upper_bound() -> None:
    assert graduation.after(_cell("610910", "USA", 26.5, 16.5, add=10.0), _spec("USA")) == (
        26.5,
        26.5,
    )
    assert graduation.after(_cell("610910", "CAN", 18.0, 18.0, ceiling=True), _spec("CAN")) == (
        None,
        18.0,
    )


def test_unknown_mfn_gives_an_unknown_range() -> None:
    assert graduation.after(_cell("610910", "EUN", None, None, resolved=False), _spec("EUN")) == (
        None,
        None,
    )


def test_dates_follow_the_2026_deferral() -> None:
    cfg = graduation.config()
    assert cfg["graduation"] == dt.date(2029, 11, 24)
    assert cfg["markets"]["EUN"]["preference_until"] == dt.date(2032, 11, 24)


@pytest.mark.parametrize(
    ("iso2", "market"), [("NL", "EUN"), ("GB", "GBR"), ("US", "USA"), ("LK", None)]
)
def test_buyer_country_to_market(iso2: str, market: str | None) -> None:
    assert graduation.market_of(iso2) == market
