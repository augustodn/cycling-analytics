"""Synthetic vector tests for Zone time distribution and Polarized 3-Zone model."""

from dataclasses import dataclass

from cycling.analytics.zones import (
    calculate_hr_zone_distribution,
    calculate_zone_seconds,
)


@dataclass
class DummyParams:
    ftp_w: float = 200.0
    lthr_bpm: float = 160.0
    power_three_zone_fractions: tuple = (0.75, 1.0)
    hr_three_zone_fractions: tuple = (0.82, 1.0)
    power_zone_fractions: tuple = (0.55, 0.75, 0.90, 1.05, 1.20)
    hr_zone_bounds: tuple = (130, 145, 158, 170)


def test_polarized_3zone_power_basis():
    # FTP = 200W -> Z1: <150W, Z2: 150-200W, Z3: >=200W
    samples = [
        {"elapsed_s": i, "active": True, "power_w": w, "hr_bpm": 130}
        for i, w in enumerate([100, 140, 160, 180, 210, 250])
    ]
    res = calculate_zone_seconds(samples, DummyParams())
    tz = res.three_zone
    assert tz["basis"] == "power"
    # Z1: 100, 140 -> 2s; Z2: 160, 180 -> 2s; Z3: 210, 250 -> 2s
    assert tz["seconds"] == [2, 2, 2]
    assert tz["percentages"] == [
        33.333333333333336,
        33.333333333333336,
        33.333333333333336,
    ]
    assert tz["unknown_seconds"] == 0


def test_polarized_3zone_hr_fallback():
    # LTHR = 160 -> Z1: <131.2, Z2: 131.2-160, Z3: >=160
    samples = [
        {"elapsed_s": i, "active": True, "power_w": None, "hr_bpm": h}
        for i, h in enumerate([120, 140, 170])
    ]
    res = calculate_zone_seconds(samples, DummyParams())
    tz = res.three_zone
    assert tz["basis"] == "hr"
    assert tz["seconds"] == [1, 1, 1]


def test_zones_without_parameters():
    samples = [{"elapsed_s": 0, "active": True, "power_w": 200}]
    res = calculate_zone_seconds(samples, None)
    assert res.three_zone["basis"] == "unavailable"
    assert res.three_zone["unknown_seconds"] == 1


def test_hr_distribution_assigns_zone_boundaries():
    samples = [
        {"elapsed_s": index, "active": True, "hr_bpm": hr}
        for index, hr in enumerate([122, 123, 135, 136, 146, 147, 156, 157, 160, 161, 165, 166])
    ]

    result = calculate_hr_zone_distribution(samples)

    assert result["seconds"] == [1, 2, 2, 2, 2, 2, 1]
    assert result["unknown_seconds"] == 0
    assert [zone["label"] for zone in result["zones"]] == [
        "1 Recovery",
        "2 Aerobic",
        "3 Tempo",
        "4 SubThreshold",
        "5a Threshold",
        "5b High Intensity",
        "5c Anaerobic",
    ]


def test_hr_distribution_uses_each_athletes_declared_boundaries():
    samples = [
        {"elapsed_s": index, "active": True, "hr_bpm": hr}
        for index, hr in enumerate([126, 127, 140, 141, 146, 147, 157, 158, 159])
    ]

    result = calculate_hr_zone_distribution(
        samples, DummyParams(hr_zone_bounds=(127, 141, 147, 158))
    )

    assert result["seconds"] == [1, 2, 2, 2, 2]
    assert [zone["label"] for zone in result["zones"]] == [
        "HR Z1",
        "HR Z2",
        "HR Z3",
        "HR Z4",
        "HR Z5",
    ]
    assert result["zones"][0]["hr_range"] == "≤ 126 bpm"
    assert result["zones"][-1]["hr_range"] == "> 157 bpm"


def test_hr_distribution_fractional_boundaries():
    from math import nextafter, inf

    bounds = (123, 136, 147, 157, 161, 166)
    values = [value for bound in bounds for value in (bound - 1, nextafter(bound - 1, inf))]
    samples = [{"elapsed_s": i, "active": True, "hr_bpm": value} for i, value in enumerate(values)]
    for parameters in (None, DummyParams(hr_zone_bounds=bounds)):
        assert calculate_hr_zone_distribution(samples, parameters)["seconds"] == [1, 2, 2, 2, 2, 2, 1]
