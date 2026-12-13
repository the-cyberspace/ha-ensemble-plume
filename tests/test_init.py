"""Tests of setup, updates, errors, repairs and the card registration."""

from __future__ import annotations

import re
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.ensemble_plume import frontend
from custom_components.ensemble_plume.const import (
    CONF_API_KEY,
    DOMAIN,
    ISSUE_RATE_LIMITED,
)
from custom_components.ensemble_plume.frontend import CARD_URL, DATA_CARD_URL

from .conftest import URL, make_answer, setup_entry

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
    await setup_entry(hass)
    registry = ir.async_get(hass)

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=429)
    frozen.tick(timedelta(hours=3, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(TMAX).state == STATE_UNAVAILABLE
    assert registry.async_get_issue(DOMAIN, ISSUE_RATE_LIMITED) is not None

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, exc=TimeoutError())
    frozen.tick(timedelta(hours=3, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(TMAX).state == STATE_UNAVAILABLE

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=make_answer())
    frozen.tick(timedelta(hours=3, seconds=1))
    async_fire_time_changed(hass)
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


async def test_card_served(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """The card is served by the integration and loaded on every page, once."""
    hass.config.components.add("frontend")
    http = MagicMock(async_register_static_paths=AsyncMock())
    with (
        patch.object(hass, "http", http),
        patch.object(frontend, "add_extra_js_url") as add_js,
    ):
        await setup_entry(hass)
        await frontend.async_register_card(hass)
    (paths,) = http.async_register_static_paths.await_args.args
    (path,) = paths
    assert path.url_path == CARD_URL == "/ensemble_plume/ensemble-plume-card.js"
    assert path.cache_headers is True
    add_js.assert_called_once()
    (_, url) = add_js.call_args.args
    assert re.fullmatch(r"/ensemble_plume/ensemble-plume-card\.js\?v=[0-9a-f]{8}", url)
    assert hass.data[DATA_CARD_URL] == url
    text = frontend.CARD_FILE.read_text(encoding="utf-8")
    assert "https://open-meteo.com/" in text
    assert "fetch(" not in text  # the card makes no requests of its own


async def test_no_frontend(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """Without the frontend nothing is registered."""
    await setup_entry(hass)
    assert DATA_CARD_URL not in hass.data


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
