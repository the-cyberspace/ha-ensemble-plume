"""The Ensemble plume integration (ECMWF ensemble via Open-Meteo)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_change
from homeassistant.loader import async_get_integration

from .const import (
    CARD_REPOSITORY_URL,
    CONF_API_KEY,
    CONF_BASE_URL,
    DOMAIN,
    ISSUE_CARD_MOVED,
)
from .coordinator import PlumeConfigEntry, PlumeCoordinator, client_for

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_migrate_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Migrate an entry made by an older version.

    1.1 -> 1.2 (integration 0.2.0): the dashboard card is no longer bundled
    and loaded by the integration. Tell existing users once, with a repair
    issue, to install the card from its own repository. The data and options
    do not change.
    """
    # Home Assistant itself refuses entries of a newer major version (downgrade).
    if entry.minor_version < 2:
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_CARD_MOVED,
            is_fixable=False,
            is_persistent=True,
            learn_more_url=CARD_REPOSITORY_URL,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_CARD_MOVED,
            translation_placeholders={"card_url": CARD_REPOSITORY_URL},
        )
        hass.config_entries.async_update_entry(entry, minor_version=2)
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
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PlumeConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
