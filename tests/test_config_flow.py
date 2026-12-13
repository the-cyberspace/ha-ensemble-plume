"""Tests of the config, options, reconfigure and reauth flows."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.ensemble_plume.const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_DUNKELFLAUTE,
    CONF_DUNKELFLAUTE_THRESHOLD,
    CONF_FORECAST_DAYS,
    CONF_LOCATION,
    CONF_PRICE_ENTITY,
    CONF_PRICE_THRESHOLD,
    CONF_ROUND_COORDINATES,
    DOMAIN,
)

from .conftest import URL, entry_for, make_answer, setup_entry

CUSTOMER = "https://customer-ensemble-api.open-meteo.com/v1/ensemble"


def _user(
    lat: float = 52.0907, lon: float = 5.1214, rnd: bool = True
) -> dict[str, Any]:
    return {
        CONF_NAME: "Utrecht",
        CONF_LOCATION: {CONF_LATITUDE: lat, CONF_LONGITUDE: lon},
        CONF_ROUND_COORDINATES: rnd,
    }


async def test_user_flow(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """Coordinates are rounded and tested before the entry is made."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"] == {
        "terms_url": "https://open-meteo.com/en/terms"
    }
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _user())
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Utrecht"
    assert result["data"] == {
        CONF_LATITUDE: 52.1,
        CONF_LONGITUDE: 5.1,
        CONF_ROUND_COORDINATES: True,
    }
    assert result["options"][CONF_DUNKELFLAUTE] is False
    assert result["result"].unique_id == "52.1000,5.1000"
    # the test request: one variable, one day, rounded coordinates
    _, url, _, headers = api.mock_calls[0]
    assert url.query["latitude"] == "52.1000"
    assert url.query["hourly"] == "temperature_2m"
    assert url.query["forecast_days"] == "1"
    assert url.query["timezone"] == "Europe/Amsterdam"
    assert "apikey" not in url.query
    assert headers["User-Agent"].startswith("HomeAssistant-ensemble-plume")


async def test_user_flow_unrounded(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """Without rounding, 4 decimals are kept."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _user(rnd=False)
    )
    assert result["data"][CONF_LATITUDE] == 52.0907


@pytest.mark.parametrize(
    ("mock", "error"),
    [
        ({"status": 500}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"text": "not json"}, "invalid_response"),
        ({"json": {"hourly": {}}}, "invalid_response"),
        ({"status": 403}, "invalid_api_key"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock: dict[str, Any],
    error: str,
) -> None:
    """Errors are shown and the flow recovers."""
    aioclient_mock.get(URL, **mock)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _user())
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=make_answer(days=1))
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _user())
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_unexpected(hass: HomeAssistant) -> None:
    """An unexpected exception is logged and shown as unknown."""
    with patch(
        "custom_components.ensemble_plume.api.OpenMeteoEnsembleClient.fetch",
        side_effect=RuntimeError("boom"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], _user()
        )
    assert result["errors"] == {"base": "unknown"}


async def test_already_configured(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """The same rounded location can be added only once."""
    entry_for().add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _user(52.12, 5.08)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """Options are stored; empty optional fields are dropped."""
    entry = await setup_entry(hass)
    calls = api.call_count
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_FORECAST_DAYS: 7.0,
            CONF_DUNKELFLAUTE: True,
            CONF_DUNKELFLAUTE_THRESHOLD: 60.0,
            CONF_PRICE_ENTITY: "sensor.price",
            CONF_PRICE_THRESHOLD: 0.3,
            CONF_API_KEY: "",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_FORECAST_DAYS: 7,
        CONF_DUNKELFLAUTE: True,
        CONF_DUNKELFLAUTE_THRESHOLD: 60,
        CONF_PRICE_ENTITY: "sensor.price",
        CONF_PRICE_THRESHOLD: 0.3,
    }
    await hass.async_block_till_done()
    # no test request (key and server unchanged), one fetch after the reload
    assert api.call_count == calls + 1
    assert hass.states.get("binary_sensor.utrecht_dunkelflaute_today") is not None


async def test_options_api_key(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """A new API key is tested against the customer server."""
    entry = await setup_entry(hass)
    api.get(CUSTOMER, status=400, json={"error": True, "reason": "API key invalid"})
    base = {
        CONF_FORECAST_DAYS: 15,
        CONF_DUNKELFLAUTE: False,
        CONF_DUNKELFLAUTE_THRESHOLD: 50,
    }
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**base, CONF_API_KEY: "wrong"}
    )
    assert result["errors"] == {"base": "invalid_api_key"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**base, CONF_BASE_URL: "ftp://example.org"}
    )
    assert result["errors"] == {CONF_BASE_URL: "invalid_url"}
    api.get("http://192.0.2.10:8080/v1/ensemble", json=make_answer(days=1))
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**base, CONF_BASE_URL: "http://192.0.2.10:8080/"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_BASE_URL] == "http://192.0.2.10:8080/"
    await hass.async_block_till_done()


async def test_reconfigure(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """The location can be moved; another entry's location is refused."""
    entry = await setup_entry(hass)
    other = entry_for(entry_id="other", unique_id="52.4000,4.9000")
    other.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 52.37, CONF_LONGITUDE: 4.89},
            CONF_ROUND_COORDINATES: True,
        },
    )
    assert result["reason"] == "already_configured"

    result = await entry.start_reconfigure_flow(hass)
    api.clear_requests()
    api.get(URL, status=500)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 51.92, CONF_LONGITUDE: 4.48},
            CONF_ROUND_COORDINATES: True,
        },
    )
    assert result["errors"] == {"base": "cannot_connect"}
    api.clear_requests()
    api.get(URL, json=make_answer())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 51.92, CONF_LONGITUDE: 4.48},
            CONF_ROUND_COORDINATES: True,
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data[CONF_LATITUDE] == 51.9
    assert entry.unique_id == "51.9000,4.5000"


async def test_reconfigure_same_location(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """Keeping the location (other rounding) is allowed."""
    entry = await setup_entry(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 52.1, CONF_LONGITUDE: 5.1},
            CONF_ROUND_COORDINATES: False,
        },
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data[CONF_ROUND_COORDINATES] is False


async def test_reauth(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """A refused key can be replaced or removed."""
    entry = entry_for({CONF_API_KEY: "old"})
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    api.get(CUSTOMER, status=401)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "still-wrong"}
    )
    assert result["errors"] == {"base": "invalid_api_key"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert CONF_API_KEY not in entry.options

    entry2 = entry_for(entry_id="second", unique_id="x")
    entry2.add_to_hass(hass)
    api.clear_requests()
    api.get(CUSTOMER, json=make_answer())
    result = await entry2.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "new"}
    )
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry2.options[CONF_API_KEY] == "new"
    _, url, _, _ = api.mock_calls[0]
    assert url.query["apikey"] == "new"
