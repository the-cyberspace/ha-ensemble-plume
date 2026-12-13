"""Diagnostics for the Ensemble plume integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant

from .const import CONF_API_KEY, CONF_BASE_URL, CONF_PRICE_ENTITY
from .coordinator import PlumeConfigEntry

TO_REDACT = {
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_PRICE_ENTITY,
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PlumeConfigEntry
) -> dict[str, Any]:
    """Settings (location and key redacted) and a summary of the last fetch."""
    coordinator = entry.runtime_data
    return {
        "data": async_redact_data(dict(entry.data), TO_REDACT),
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "variables": list(coordinator.variables),
        "last_update_success": coordinator.last_update_success,
        "result": coordinator.summary(),
    }
