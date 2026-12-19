"""C1 trade network (A-162): pure functions over mirror rows, no database."""

from __future__ import annotations

import pytest
from cportal_c1 import trade
from cportal_c1.trade import TradeRow, TradeWhatIfIn

ROWS = [
    # Knitted fabric (60): China dominates, India small; China reported 2024 and 2023.
    TradeRow("CHN", "60", 2024, "export", 900.0),
    TradeRow("CHN", "60", 2023, "export", 500.0),
    TradeRow("IND", "60", 2024, "export", 100.0),
    # Cotton (52): India and China, Brazil only reported 2023 (fallback year).
    TradeRow("IND", "52", 2024, "export", 400.0),
    TradeRow("CHN", "52", 2024, "export", 300.0),
    TradeRow("BRA", "52", 2023, "export", 300.0),
    # Antibiotics (2941).
    TradeRow("IND", "2941", 2024, "export", 60.0),
    TradeRow("CHN", "2941", 2024, "export", 40.0),
    # Not a tracked input: ignored.
    TradeRow("CHN", "8517", 2024, "export", 10_000.0),
    # Buyers of Bangladesh's goods (their imports from it).
    TradeRow("DEU", "61", 2024, "import", 3650.0),
    TradeRow("USA", "62", 2024, "import", 7300.0),
    TradeRow("USA", "61", 2024, "import", 1000.0),
    TradeRow("LKA", "3004", 2024, "import", 36.5),
]


def test_latest_uses_each_partners_newest_year() -> None:
    used = trade.latest(ROWS)
    chn60 = [r for r in used if r.reporter == "CHN" and r.hs == "60"]
    assert [r.year for r in chn60] == [2024]
    assert any(r.reporter == "BRA" and r.year == 2023 for r in used)


def test_concentration_hhi_and_shares() -> None:
    hhi, top1, top3 = trade.concentration({"A": 50.0, "B": 50.0})
    assert hhi == 5000.0 and top1 == 0.5 and top3 == 1.0
    assert trade.concentration({"A": 1.0}) == (10_000.0, 1.0, 1.0)
    assert trade.concentration({}) == (0.0, 0.0, 0.0)


def test_build_flags_single_country_inputs_and_keeps_mapping_links_valueless() -> None:
    net = trade.build(ROWS)
    by_hs = {c.hs: c for c in net.concentration}
    assert set(by_hs) == {"60", "52", "2941"}
    assert by_hs["60"].single_country and by_hs["60"].top1_share == pytest.approx(0.9)
    assert not by_hs["52"].single_country  # 40 % India, 30 % China, 30 % Brazil
    assert by_hs["52"].total_usd == pytest.approx(1000.0)
    assert net.totals["inputs_usd"] == pytest.approx(1000.0 + 1000.0 + 100.0)
    assert net.totals["exports_usd"] == pytest.approx(3650.0 + 7300.0 + 1000.0 + 36.5)
    uses = [link for link in net.links if link.kind == "uses"]
    assert uses and all(link.value_usd is None for link in uses)
    assert all(link.value_usd and link.value_usd > 0 for link in net.links if link.kind == "flow")
    # Every link joins nodes that exist.
    ids = {n.id for n in net.nodes}
    assert all(link.source in ids and link.target in ids for link in net.links)
    assert net.markets[0].iso3 == "USA" and net.sectors[0].hs == "62"
    assert net.coverage.years == {"2023": 1, "2024": 5}


def test_build_groups_small_suppliers_as_other() -> None:
    rows = [TradeRow(f"C{i:02d}", "52", 2024, "export", 100.0 - i) for i in range(12)]
    net = trade.build(rows)
    kinds = [n.id for n in net.nodes if n.kind == "supplier"]
    assert len(kinds) == trade.TOP_SUPPLIERS + 1 and kinds[-1] == "s:other"


def test_what_if_is_pro_rata_and_names_alternatives() -> None:
    out = trade.what_if(ROWS, TradeWhatIfIn(country="chn", pct=50, days=73))
    assert out.country == "CHN"
    fabric = next(h for h in out.inputs if h.hs == "60")
    assert fabric.lost_usd == pytest.approx(900.0 * 0.5 * 73 / 365)
    assert fabric.country_share == pytest.approx(0.9)
    assert [a.iso3 for a in fabric.alternatives] == ["IND"]
    assert fabric.alternatives[0].share == pytest.approx(0.1)  # of the whole input
    assert out.lost_usd == pytest.approx(sum(h.lost_usd for h in out.inputs))
    knit = next(s for s in out.sectors if s.hs == "61")
    assert knit.exports_in_window_usd == pytest.approx((3650.0 + 1000.0) * 73 / 365)
    assert "60" in knit.inputs_hit


def test_what_if_unknown_supplier_raises() -> None:
    with pytest.raises(LookupError):
        trade.what_if(ROWS, TradeWhatIfIn(country="ZZZ", pct=100, days=10))
