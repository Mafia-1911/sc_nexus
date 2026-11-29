"""F-5 carbon statement (A-153): distances and factor choice, without a database."""

from __future__ import annotations

from cportal_nexus.carbon import config, factor_key, geodesic_km, sea_km

CGP, SIN, RTM = (91.80, 22.30), (103.85, 1.26), (4.05, 51.95)


def test_sea_route_is_longer_than_the_straight_line_and_goes_round_the_land() -> None:
    straight = geodesic_km(SIN, RTM)
    by_sea = sea_km(SIN, RTM)
    assert 10_000 < straight < 11_000
    assert 14_000 < by_sea < 17_000  # via Suez: about 1.45 × the straight line
    assert 2_400 < geodesic_km(CGP, SIN) < 2_900


def test_factor_follows_mode_cargo_and_feeder_ports() -> None:
    assert factor_key("road", "reefer_2_8c", ("BD", "BD")) == "reefer"
    assert factor_key("road", "dry_container", ("BD", "BD")) == "road"
    assert factor_key("sea", "dry_container", ("BD", "SG")) == "feeder"
    assert factor_key("sea", "dry_container", ("SG", "NL")) == "sea"
    assert factor_key("rail", "dry_container", ("BD", "BD")) == "rail"
    assert set(config()["factors"]) >= {"road", "reefer", "rail", "barge", "feeder", "sea"}
