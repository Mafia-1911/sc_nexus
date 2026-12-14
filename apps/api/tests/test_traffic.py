"""Route Planner traffic (A-106): Bangladesh-only tile proxy, C3's modelled zones."""

from __future__ import annotations

from cportal_api.routers.traffic import _in_bangladesh, modelled


def test_tiles_are_served_for_bangladesh_only() -> None:
    assert _in_bangladesh(12, 3076, 1770)  # Dhaka
    assert not _in_bangladesh(12, 0, 0)
    assert not _in_bangladesh(8, 128, 85)  # London


def test_modelled_zones_follow_the_hour_profile_and_the_ban() -> None:
    rush = modelled(hour=17).data
    night = modelled(hour=2).data
    zone = {f["properties"]["zone"]: f["properties"] for f in rush["geojson"]["features"]}
    assert zone["dhaka"]["factor"] < 0.6 and zone["truck_ban"]["active"] is True
    night_zone = {f["properties"]["zone"]: f["properties"] for f in night["geojson"]["features"]}
    assert night_zone["dhaka"]["factor"] == 1.0 and night_zone["truck_ban"]["active"] is False
    assert "estimates" in rush["source"]


def test_road_speeds_merge_segments_by_band() -> None:
    """A-158: consecutive segments in one speed band become one line, with its mean speed."""
    from cportal_api.routers.traffic import _band, _runs

    assert [_band(v) for v in (55, 40, 30, 25, 15, 12, 5)] == [
        "free", "free", "moderate", "moderate", "heavy", "heavy", "severe",
    ]  # fmt: skip
    coords = [[90.0 + i * 0.01, 23.7] for i in range(6)]
    speeds = [15.0, 14.0, 5.0, 5.0, None]  # m/s: 54, 50, 18, 18 km/h, unknown
    dist = [1000.0, 1000.0, 500.0, 500.0, 1000.0]
    feats = _runs(coords, speeds, dist)
    assert [f["properties"]["band"] for f in feats] == ["free", "heavy"]
    assert feats[0]["properties"]["km"] == 2.0 and feats[1]["properties"]["km"] == 1.0
    assert abs(feats[1]["properties"]["speed_kmh"] - 18.0) < 0.01
    assert feats[0]["geometry"]["coordinates"][0] == [90.0, 23.7]
