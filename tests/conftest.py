"""Shared fixtures for the Ensemble plume tests.

The API answers are synthetic: generated here with known member values,
so the expected statistics can be worked out by hand.
"""

from __future__ import annotations

from collections.abc import Callable, Generator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import PropertyMock, patch
from zoneinfo import ZoneInfo

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.ensemble_plume.api import BASE_VARIABLES, DUNKELFLAUTE_VARIABLES
from custom_components.ensemble_plume.const import (
    CONF_DUNKELFLAUTE,
    CONF_DUNKELFLAUTE_THRESHOLD,
    CONF_FORECAST_DAYS,
    CONF_ROUND_COORDINATES,
    DOMAIN,
)

URL = "https://ensemble-api.open-meteo.com/v1/ensemble"
TZ = "Europe/Amsterdam"
# Generic demo location (Utrecht), already rounded.
LAT, LON = 52.1, 5.1
# 11:00 in Amsterdam on Sunday 13 December 2026.
NOW = datetime(2026, 12, 13, 10, 0, tzinfo=UTC)
MEMBERS = 51


def value(var: str, k: int, day: int, hour: int) -> float:
    """Synthetic value of member ``k`` on forecast day ``day`` at ``hour``.

    Day 0 (today): mild and certain. Day 1 (tomorrow): member k has a
    constant -3 + 0.1 k degrees, so 30 of 51 members are below 0. Later
    days: spread grows. Rain only on day 1 for members 0..25 (1 mm/h for
    2 hours at hour 3, when they are below 0 for k < 20).
    """
    if var == "temperature_2m":
        if day == 0:
            return 8.0 + 0.01 * k
        if day == 1:
            return -3.0 + 0.1 * k
        return 10.0 + 0.05 * k * day
    if var == "precipitation":
        return 1.0 if day == 1 and k <= 25 and hour in (3, 4) else 0.0
    if var == "wind_gusts_10m":
        return 80.0 if day == 2 and k < 10 else 30.0
    if var == "snowfall":
        return 0.5 if day == 1 and k < 5 and hour == 3 else 0.0
    if var == "sunshine_duration":
        return 3600.0 if 9 <= hour < 13 else 0.0
    if var == "cape":
        return 600.0 if day == 3 and k < 51 and hour == 15 else 0.0
    if var == "soil_temperature_0_to_7cm":
        return 2.0
    if var == "weather_code":
        return 61.0 if day == 1 and k <= 25 else 3.0
    if var == "wind_speed_100m":
        # Dunkelflaute on day 0 for all members, on day 2 for half
        if day == 0 or (day == 2 and k < 26):
            return 10.0
        return 40.0
    if var == "shortwave_radiation":
        return 20.0 if 9 <= hour < 15 else 0.0
    raise KeyError(var)


def make_answer(
    variables: tuple[str, ...] = BASE_VARIABLES,
    days: int = 15,
    members: int = MEMBERS,
    patch_value: Callable[[str, int, int, int], float | None] | None = None,
) -> dict[str, Any]:
    """An answer like the Ensemble API's, in unixtime, local days."""
    tz = ZoneInfo(TZ)
    start = datetime(2026, 12, 13, tzinfo=tz)
    times = [start + timedelta(hours=h) for h in range(24 * days)]
    hourly: dict[str, Any] = {"time": [int(t.timestamp()) for t in times]}
    fn = patch_value or value
    for var in variables:
        for k in range(members):
            key = var if k == 0 else f"{var}_member{k:02d}"
            hourly[key] = [fn(var, k, h // 24, h % 24) for h in range(len(times))]
    return {
        "latitude": 52.0,
        "longitude": 5.0,
        "elevation": 5.0,
        "utc_offset_seconds": 3600,
        "timezone": TZ,
        "hourly": hourly,
    }


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> Generator[None]:
    """Enable loading of the custom component in every test."""
    yield


@pytest.fixture(autouse=True)
async def _time_zone(hass: HomeAssistant) -> None:
    """Run the tests in a European time zone."""
    await hass.config.async_set_time_zone(TZ)
    hass.config.latitude = 52.0907
    hass.config.longitude = 5.1214


@pytest.fixture
def frozen(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    """Freeze the time at NOW."""
    freezer.move_to(NOW)
    return freezer


@pytest.fixture
def all_entities_enabled() -> Generator[None]:
    """Also set up the entities that are disabled by default."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock(return_value=True),
    ):
        yield


@pytest.fixture
def api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """The base answer and the Dunkelflaute answer."""
    aioclient_mock.get(
        URL,
        params={"hourly": ",".join(BASE_VARIABLES + DUNKELFLAUTE_VARIABLES)},
        json=make_answer(BASE_VARIABLES + DUNKELFLAUTE_VARIABLES),
    )
    aioclient_mock.get(URL, json=make_answer())
    return aioclient_mock


def entry_for(
    options: dict[str, Any] | None = None,
    entry_id: str = "01JENSEMBLEPLUMETEST000000",
    unique_id: str = f"{LAT:.4f},{LON:.4f}",
    version: tuple[int, int] = (1, 2),
) -> MockConfigEntry:
    """A config entry for the demo location (default: made by this version)."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=version[0],
        minor_version=version[1],
        title="Utrecht",
        unique_id=unique_id,
        data={CONF_LATITUDE: LAT, CONF_LONGITUDE: LON, CONF_ROUND_COORDINATES: True},
        options={
            CONF_FORECAST_DAYS: 15,
            CONF_DUNKELFLAUTE: False,
            CONF_DUNKELFLAUTE_THRESHOLD: 50,
            **(options or {}),
        },
        entry_id=entry_id,
    )


async def setup_entry(
    hass: HomeAssistant, options: dict[str, Any] | None = None
) -> MockConfigEntry:
    """Add and set up an entry."""
    entry = entry_for(options)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
