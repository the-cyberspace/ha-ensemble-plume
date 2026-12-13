"""Binary sensor of the Ensemble plume integration (Dunkelflaute option)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    CONF_DUNKELFLAUTE_THRESHOLD,
    CONF_PRICE_ENTITY,
    CONF_PRICE_THRESHOLD,
    DEFAULT_DUNKELFLAUTE_THRESHOLD,
)
from .coordinator import PlumeConfigEntry, PlumeCoordinator
from .entity import PlumeEntity
from .sensor import df_chances

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlumeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Dunkelflaute binary sensor when the option is on."""
    coordinator = entry.runtime_data
    if coordinator.dunkelflaute:
        async_add_entities([DunkelflauteBinarySensor(coordinator)])


class DunkelflauteBinarySensor(PlumeEntity, BinarySensorEntity):
    """On when today is likely a Dunkelflaute day (heuristic).

    With a price entity, it is only on while the price is at or above the
    price threshold as well.
    """

    def __init__(self, coordinator: PlumeCoordinator) -> None:
        """Set up the binary sensor."""
        super().__init__(
            coordinator,
            BinarySensorEntityDescription(
                key="dunkelflaute", translation_key="dunkelflaute"
            ),
        )
        options = coordinator.config_entry.options
        self._threshold = int(
            options.get(CONF_DUNKELFLAUTE_THRESHOLD, DEFAULT_DUNKELFLAUTE_THRESHOLD)
        )
        self._price_entity: str | None = options.get(CONF_PRICE_ENTITY) or None
        self._price_threshold: float | None = options.get(CONF_PRICE_THRESHOLD)

    async def async_added_to_hass(self) -> None:
        """Follow the price entity, if one is set."""
        await super().async_added_to_hass()
        if self._price_entity:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [self._price_entity], self._price_changed
                )
            )

    @callback
    def _price_changed(self, event: Event[EventStateChangedData]) -> None:
        self.async_write_ha_state()

    def _price(self) -> float | None:
        state = self.hass.states.get(str(self._price_entity))
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None
        try:
            return float(state.state)
        except ValueError:
            return None

    @property
    def is_on(self) -> bool | None:
        """Today's chance at or above the threshold (and price high, if set)."""
        chances = df_chances(self.coordinator.data)
        if not chances:
            return None
        forecast = chances[0] >= self._threshold
        if not self._price_entity or self._price_threshold is None:
            return forecast
        price = self._price()
        if price is None:
            return forecast
        return forecast and price >= self._price_threshold

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Inputs of the decision."""
        chances = df_chances(self.coordinator.data)
        attrs: dict[str, Any] = {
            "chance_today": chances[0] if chances else None,
            "threshold": self._threshold,
            "method": "heuristic",
        }
        if self._price_entity:
            attrs["price"] = self._price()
            attrs["price_threshold"] = self._price_threshold
        return attrs
