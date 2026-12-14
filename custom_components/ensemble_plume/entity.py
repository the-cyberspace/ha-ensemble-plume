"""Base entity for the Ensemble plume integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN, MODEL
from .coordinator import PlumeCoordinator


class PlumeEntity(CoordinatorEntity[PlumeCoordinator]):
    """An entity of one plume location (one service device per entry)."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(
        self, coordinator: PlumeCoordinator, description: EntityDescription
    ) -> None:
        """Set up the entity and its service device."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Open-Meteo",
            model="ECMWF IFS ensemble, 51 members",
            model_id=MODEL,
            sw_version=coordinator.integration_version,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://open-meteo.com/en/docs/ensemble-api",
        )
