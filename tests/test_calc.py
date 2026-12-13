"""Tests of the statistics."""

from __future__ import annotations

from datetime import date
from zoneinfo import ZoneInfo

import pytest

from custom_components.ensemble_plume.api import (
    BASE_VARIABLES,
    DUNKELFLAUTE_VARIABLES,
    PlumeResponseError,
    parse_ensemble,
)
from custom_components.ensemble_plume.calc import (
    chance,
    clear_sky_kwh,
    percentile,
    summarize,
)

from .conftest import TZ, make_answer

VARS = BASE_VARIABLES + DUNKELFLAUTE_VARIABLES


def test_percentile_and_chance() -> None:
    """Linear interpolation and shares."""
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
    assert percentile([5], 0.9) == 5
    assert chance([True, False, False, True]) == 50
    assert chance([]) == 0


def test_clear_sky() -> None:
    """Matches the clear-day table used for 52 degrees N."""
    assert clear_sky_kwh(52, date(2026, 12, 15)) == pytest.approx(1.3, abs=0.1)
    assert clear_sky_kwh(52, date(2026, 6, 15)) == pytest.approx(8.2, abs=0.2)
    # polar night: no sun, no division by zero later on
    assert clear_sky_kwh(80, date(2026, 12, 21)) == 0


def test_summarize() -> None:
    """Daily statistics from the synthetic members."""
    data = parse_ensemble(make_answer(VARS), VARS)
    assert data.members == 51
    result = summarize(data, ZoneInfo(TZ), 52.1, True)
    assert result.dunkelflaute
    assert len(result.days) == 15
    today, tomorrow, day2, day3 = result.days[:4]
    assert today["date"] == "2026-12-13"
    assert today["spread"] == 0.4
    assert tomorrow["tmin"] == -0.5
    assert tomorrow["frost_chance"] == 59
    assert tomorrow["precip"] == 2.0
    assert tomorrow["rain_chance"] == 51
    assert tomorrow["slippery_chance"] == 51
    assert tomorrow["snow_chance"] == 10
    assert tomorrow["sun"] == 4.0
    assert tomorrow["weather_code"] == 61
    assert tomorrow["spread"] == 4.0
    assert day2["storm_chance"] == 20
    assert day3["thunder_chance"] == 100
    assert today["df_chance"] == 100
    assert tomorrow["df_chance"] == 0
    assert day2["df_chance"] == 51
    assert result.confident_until == date(2026, 12, 13)
    assert result.first_frost == date(2026, 12, 14)
    temp = result.series["temperature"]
    assert temp["step_h"] == 3
    assert len(temp["p50"]) == 15 * 8
    assert len(result.series["precipitation"]["p50"]) == 15 * 4
    assert result.day(1, date(2026, 12, 13)) is tomorrow
    assert result.day(20, date(2026, 12, 13)) is None


def test_summarize_without_dunkelflaute() -> None:
    """No Dunkelflaute keys without the option or the variables."""
    data = parse_ensemble(make_answer(), BASE_VARIABLES)
    result = summarize(data, ZoneInfo(TZ), 52.1, True)
    assert not result.dunkelflaute
    assert "df_chance" not in result.days[0]


def test_summarize_gaps() -> None:
    """Missing values: partial days and members are skipped."""

    def gappy(var: str, k: int, day: int, hour: int) -> float | None:
        from .conftest import value

        if day == 0 and hour < 6:
            return None  # first day only partly there: still 18 h of data
        if var == "temperature_2m" and day == 2 and k < 40:
            return None  # too few members on day 2
        if var in ("weather_code", "soil_temperature_0_to_7cm") and day == 3:
            return None
        if var == "wind_speed_100m" and day == 4:
            return None
        return value(var, k, day, hour)

    data = parse_ensemble(make_answer(VARS, days=6, patch_value=gappy), VARS)
    result = summarize(data, ZoneInfo(TZ), 52.1, True)
    dates = [d["date"] for d in result.days]
    assert "2026-12-15" not in dates  # day 2: too few members
    assert dates[0] == "2026-12-13"  # 18 hours of temperature, 24 time steps
    day3 = next(d for d in result.days if d["date"] == "2026-12-16")
    assert day3["weather_code"] == 3  # no codes on a dry day: cloudy
    day4 = next(d for d in result.days if d["date"] == "2026-12-17")
    assert "df_chance" not in day4
    # first fan values are missing (fewer than half of the members)
    assert result.series["temperature"]["p50"][0] is None


def test_partial_edge_day_dropped() -> None:
    """A day with fewer than 20 hours is left out."""
    answer = make_answer(days=2)
    answer["hourly"] = {k: v[:30] for k, v in answer["hourly"].items()}
    data = parse_ensemble(answer, BASE_VARIABLES)
    result = summarize(data, ZoneInfo(TZ), 52.1, False)
    assert [d["date"] for d in result.days] == ["2026-12-13"]


@pytest.mark.parametrize(
    "answer",
    [
        [],
        {"hourly": []},
        {"hourly": {"time": ["2026-12-13T00:00"]}},
        {"hourly": {"time": []}},
        {"hourly": {"time": [1, 2], "temperature_2m": [1]}},
    ],
)
def test_parse_errors(answer: object) -> None:
    """Unexpected shapes raise PlumeResponseError."""
    with pytest.raises(PlumeResponseError):
        parse_ensemble(answer, ("temperature_2m",))


def test_parse_values() -> None:
    """Members are sorted, non-numbers become None, no members means 0."""
    data = parse_ensemble(
        {
            "hourly": {
                "time": [0, 3600],
                "t_member02": [3, 4],
                "t": [1, "x"],
                "t_member01": [2, True],
            }
        },
        ("t",),
    )
    assert data.values["t"] == ((1.0, None), (2.0, None), (3.0, 4.0))
    assert data.latitude == 0.0
    assert data.elevation is None
    empty = parse_ensemble({"hourly": {"time": [0]}}, ())
    assert empty.members == 0


def test_day_code() -> None:
    """One hour of drizzle does not make a rainy day."""
    from custom_components.ensemble_plume.calc import _day_code

    assert _day_code([3.0] * 23 + [51.0]) == 3
    assert _day_code([3.0] * 20 + [61.0] * 4) == 61
    assert _day_code([1.0, 2.0, 51.0]) == 51  # nothing lasts 3 hours
    assert _day_code([None, None]) == 0
    assert _day_code([3.0] * 20 + [61.0] * 4, wet=False) == 3
    assert _day_code([51.0] * 24, wet=False) == 3
