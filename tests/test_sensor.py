"""Tests of the sensors and the Dunkelflaute binary sensor."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.ensemble_plume.const import (
    CONF_DUNKELFLAUTE,
    CONF_PRICE_ENTITY,
    CONF_PRICE_THRESHOLD,
)
from custom_components.ensemble_plume.sensor import (
    PlumeForecastSensor,
    df_advice,
)

from .conftest import setup_entry

P = "sensor.utrecht_"


@pytest.mark.usefixtures("all_entities_enabled")
async def test_sensors(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """States and attributes from the synthetic members."""
    await setup_entry(hass)
    expected = {
        "maximum_temperature_tomorrow": "-0.5",
        "minimum_temperature_tomorrow": "-0.5",
        "precipitation_tomorrow": "2.0",
        "sunshine_tomorrow": "4.0",
        "chance_of_rain_tomorrow": "51",
        "chance_of_frost_tomorrow": "59",
        "chance_of_snow_tomorrow": "10",
        "chance_of_storm_gusts_tomorrow": "0",
        "thunderstorm_risk_tomorrow": "0",
        "chance_of_slippery_roads_tomorrow": "51",
        "confident_until": "2026-12-13",
        "first_frost_day": "2026-12-14",
        "plume_updated": "2026-12-13T10:00:00+00:00",
    }
    for key, state in expected.items():
        assert hass.states.get(P + key).state == state, key
    tmax = hass.states.get(P + "maximum_temperature_tomorrow")
    assert tmax.attributes["p10"] == -2.5
    assert tmax.attributes["p90"] == 1.5
    assert tmax.attributes["unit_of_measurement"] == "°C"
    assert "Open-Meteo" in tmax.attributes["attribution"]
    assert hass.states.get(P + "precipitation_tomorrow").attributes["p90"] == 2.0
    forecast = hass.states.get(P + "plume_updated")
    assert forecast.attributes["members"] == 51
    assert forecast.attributes["dunkelflaute"] is False
    assert len(forecast.attributes["days"]) == 15
    assert set(forecast.attributes["series"]) == {
        "temperature",
        "precipitation",
        "gusts",
    }
    assert hass.states.get("binary_sensor.utrecht_dunkelflaute_today") is None
    assert PlumeForecastSensor._unrecorded_attributes == frozenset({"days", "series"})


async def test_disabled_by_default(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """The less common chances start disabled; the forecast is diagnostic."""
    await setup_entry(hass)
    registry = er.async_get(hass)
    snow = registry.async_get(P + "chance_of_snow_tomorrow")
    assert snow.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registry.async_get(P + "plume_updated").entity_category == "diagnostic"
    device_id = registry.async_get(P + "plume_updated").device_id
    assert device_id is not None
    # The service device shows the integration version as its software version.
    device = dr.async_get(hass).async_get(device_id)
    manifest = json.loads(
        (
            Path(__file__).parent.parent
            / "custom_components"
            / "ensemble_plume"
            / "manifest.json"
        ).read_text(encoding="utf-8")
    )
    assert device.sw_version == manifest["version"]
    assert device.model == "ECMWF IFS ensemble, 51 members"


async def test_dunkelflaute(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """Chances, advice and binary sensor."""
    await setup_entry(hass, {CONF_DUNKELFLAUTE: True})
    assert hass.states.get(P + "dunkelflaute_chance_today").state == "100"
    assert hass.states.get(P + "dunkelflaute_chance_tomorrow").state == "0"
    assert hass.states.get(P + "dunkelflaute_chance_next_3_days").state == "100"
    assert hass.states.get(P + "dunkelflaute_advice").state == "save"
    binary = hass.states.get("binary_sensor.utrecht_dunkelflaute_today")
    assert binary.state == STATE_ON
    assert binary.attributes["method"] == "heuristic"
    assert binary.attributes["chance_today"] == 100
    assert "price" not in binary.attributes
    assert hass.states.get(P + "plume_updated").attributes["dunkelflaute"] is True


async def test_dunkelflaute_price(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """With a price entity, the binary sensor follows the price."""
    hass.states.async_set("sensor.price", "0.20")
    await setup_entry(
        hass,
        {
            CONF_DUNKELFLAUTE: True,
            CONF_PRICE_ENTITY: "sensor.price",
            CONF_PRICE_THRESHOLD: 0.30,
        },
    )
    entity = "binary_sensor.utrecht_dunkelflaute_today"
    assert hass.states.get(entity).state == STATE_OFF
    assert hass.states.get(entity).attributes["price"] == 0.2
    hass.states.async_set("sensor.price", "0.35")
    await hass.async_block_till_done()
    assert hass.states.get(entity).state == STATE_ON
    # unknown or unreadable price: the forecast alone decides
    for value in ("unavailable", "n/a"):
        hass.states.async_set("sensor.price", value)
        await hass.async_block_till_done()
        assert hass.states.get(entity).state == STATE_ON
    hass.states.async_remove("sensor.price")
    await hass.async_block_till_done()
    assert hass.states.get(entity).attributes["price"] is None


async def test_advice_and_missing_days(
    hass: HomeAssistant, api: AiohttpClientMocker, frozen: FrozenDateTimeFactory
) -> None:
    """Advice logic and states outside the forecast."""
    entry = await setup_entry(hass, {CONF_DUNKELFLAUTE: True})
    data = entry.runtime_data.data
    assert df_advice(data, 101) == "normal"
    # move "today" to 14 December: day 2 (15 December) is 51 %
    frozen.move_to("2026-12-14T10:00:00+00:00")
    assert df_advice(data, 50) == "prepare"
    # far beyond the forecast: no values
    frozen.move_to("2027-02-01T10:00:00+00:00")
    assert df_advice(data, 50) is None
    entry.runtime_data.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(P + "maximum_temperature_tomorrow").state == STATE_UNKNOWN
    assert hass.states.get(P + "dunkelflaute_advice").state == STATE_UNKNOWN
    assert hass.states.get(P + "dunkelflaute_chance_next_3_days").state == STATE_UNKNOWN
    assert (
        hass.states.get("binary_sensor.utrecht_dunkelflaute_today").state
        == STATE_UNKNOWN
    )
    assert (
        hass.states.get(P + "maximum_temperature_tomorrow").attributes.get("p10")
        is None
    )
