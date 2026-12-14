"""Tests of setup, migration, updates, errors and repairs."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.ensemble_plume.const import (
    CARD_REPOSITORY_URL,
    CONF_API_KEY,
    DOMAIN,
    ISSUE_CARD_MOVED,
    ISSUE_RATE_LIMITED,
)

from .conftest import URL, entry_for, make_answer, setup_entry

TMAX = "sensor.utrecht_maximum_temperature_tomorrow"


async def test_setup_and_unload(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """Set up, fetch with the right parameters, unload."""
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    _, url, _, _ = api.mock_calls[0]
    assert url.query["models"] == "ecmwf_ifs025"
    assert url.query["forecast_days"] == "15"
    assert url.query["timeformat"] == "unixtime"
    assert "wind_speed_100m" not in url.query["hourly"]
    assert hass.states.get(TMAX).state == "-0.5"
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A failing first fetch retries the setup later."""
    aioclient_mock.get(URL, status=502)
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_auth_failure_starts_reauth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A refused key starts the reauth flow."""
    aioclient_mock.get(
        "https://customer-ensemble-api.open-meteo.com/v1/ensemble", status=401
    )
    entry = await setup_entry(hass, {CONF_API_KEY: "bad"})
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]


async def test_rate_limit_issue(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    frozen: FrozenDateTimeFactory,
) -> None:
    """HTTP 429 raises a repair issue that goes away after a good fetch."""
    aioclient_mock.get(URL, json=make_answer())
    entry = await setup_entry(hass)
    registry = ir.async_get(hass)

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=429)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(TMAX).state == STATE_UNAVAILABLE
    assert registry.async_get_issue(DOMAIN, ISSUE_RATE_LIMITED) is not None

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, exc=TimeoutError())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(TMAX).state == STATE_UNAVAILABLE

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=make_answer())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(TMAX).state == "-0.5"
    assert registry.async_get_issue(DOMAIN, ISSUE_RATE_LIMITED) is None


async def test_midnight_moves_tomorrow(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """At midnight "tomorrow" is the next day, without a new fetch."""
    frozen.move_to("2026-12-13T21:30:00+00:00")
    await setup_entry(hass)
    calls = api.call_count
    # 00:00:05 in Amsterdam on 14 December
    frozen.move_to("2026-12-13T23:00:06+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert api.call_count == calls
    assert hass.states.get(TMAX).state == "12.5"


async def test_new_entry_no_card_issue(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """A new entry (1.2) is set up without the card-moved repair issue."""
    entry = await setup_entry(hass)
    assert (entry.version, entry.minor_version) == (1, 2)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CARD_MOVED) is None


async def test_migrate_from_bundled_card(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """An entry from 0.1.x (1.1) is migrated to 1.2 and gets the repair issue once."""
    entry = entry_for(version=(1, 1))
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.minor_version == 2
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CARD_MOVED)
    assert issue is not None
    assert issue.is_persistent and not issue.is_fixable
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.learn_more_url == CARD_REPOSITORY_URL
    assert issue.translation_placeholders == {"card_url": CARD_REPOSITORY_URL}


async def test_migrate_from_newer_version(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """An entry made by a newer major version is left alone (downgrade)."""
    entry = entry_for(version=(2, 1))
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CARD_MOVED) is None


async def test_client_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Transport errors become PlumeConnectionError."""
    from aiohttp import ClientError

    from custom_components.ensemble_plume.api import PlumeConnectionError
    from custom_components.ensemble_plume.coordinator import client_for

    aioclient_mock.get(URL, exc=ClientError())
    client = client_for(hass, None, None)
    try:
        await client.fetch(52.1, 5.1, ("temperature_2m",), 1, "UTC")
    except PlumeConnectionError as err:
        assert "ClientError" in str(err)
    else:  # pragma: no cover
        raise AssertionError("no error")
