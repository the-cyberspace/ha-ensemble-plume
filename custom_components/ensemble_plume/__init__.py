"""The Ensemble plume integration (ECMWF ensemble via Open-Meteo)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .const import CONF_API_KEY, CONF_BASE_URL, DOMAIN
from .coordinator import PlumeConfigEntry, PlumeCoordinator, client_for
from .frontend import async_register_card

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card, once for all entries."""
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Set up one location from a config entry."""
    client = client_for(
        hass, entry.options.get(CONF_API_KEY), entry.options.get(CONF_BASE_URL)
    )
    coordinator = PlumeCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    @callback
    def _new_day(now: datetime) -> None:
        # "Tomorrow" moves on at midnight, between two fetches.
        coordinator.async_update_listeners()

    entry.async_on_unload(
        async_track_time_change(hass, _new_day, hour=0, minute=0, second=5)
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
