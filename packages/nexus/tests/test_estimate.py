"""Shipment estimate (A-159): the listed ship's berth window drives the gateway spread."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
from cportal_nexus.door_eta import Leg, Priors, simulate
from cportal_nexus.estimate import _berth_window

NOW = datetime(2026, 12, 15, tzinfo=UTC)
CALM = Priors(
    leg_sigma={"road": 1e-6, "sea": 1e-6}, container_dwell_h=(96.0, 96.0001), samples=4000
)


def test_berth_window_keeps_the_ships_own_spread() -> None:
    (q,) = _berth_window(NOW, NOW + timedelta(hours=48))
    assert q["p90"] - q["p50"] == 48.0
    assert q["p10"] < q["p50"] < q["p90"]
    (flat,) = _berth_window(NOW, None)
    assert flat["p50"] == flat["p90"] == 1.0


def test_door_spread_follows_the_berth_window() -> None:
    """With calm legs and dwell, door spread (P90 minus P50) ≈ the ship's berth spread."""
    berth = NOW + timedelta(hours=24)
    release = berth + timedelta(hours=96)
    legs = [
        Leg(1, "sea", None, "BDCGP", berth - timedelta(hours=1), berth),
        Leg(2, "road", "BDCGP", "gazipur", release, release + timedelta(hours=10)),
    ]
    out = simulate(legs, NOW, None, CALM, _berth_window(berth, berth + timedelta(hours=48)), seed=1)
    spread = (out.p90 - out.p50).total_seconds() / 3600
    assert 40 < spread < 56
    assert abs((out.p50 - (release + timedelta(hours=10))).total_seconds()) / 3600 < 2
    assert np.isfinite(spread)
