"""The Ensemble plume integration (ECMWF ensemble via Open-Meteo)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CONF_API_KEY, CONF_BASE_URL, DOMAIN
from .coordinator import PlumeConfigEntry, PlumeCoordinator, client_for
from .frontend import (
    async_add_card_resource,
    async_remove_card_resource,
    async_serve_card,
)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card, once for all entries."""
    # 0.2.x asked users to install the card separately; it is bundled again.
    ir.async_delete_issue(hass, DOMAIN, "card_moved")
    await async_serve_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Set up one location from a config entry."""
    client = client_for(
        hass, entry.options.get(CONF_API_KEY), entry.options.get(CONF_BASE_URL)
    )
    coordinator = PlumeCoordinator(hass, entry, client)
    # The device shows the version of this integration as its software version.
    integration = await async_get_integration(hass, DOMAIN)
    coordinator.integration_version = (
        str(integration.version) if integration.version else None
    )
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
    await async_add_card_resource(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Unload a config entry; the last one also takes the card resource away."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    others = [
        other
        for other in hass.config_entries.async_loaded_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]
    if not others:
        await async_remove_card_resource(hass)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> None:
    """Remove the card resource with the last entry, also one that never loaded."""
    others = [
        other
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]
    if not others:
        await async_remove_card_resource(hass)
