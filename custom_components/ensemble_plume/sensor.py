"""Sensors of the Ensemble plume integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfPrecipitationDepth,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .calc import PlumeResult
from .const import (
    ATTRIBUTION_URL,
    CONF_DUNKELFLAUTE_THRESHOLD,
    DEFAULT_DUNKELFLAUTE_THRESHOLD,
    MODEL,
)
from .coordinator import PlumeConfigEntry, PlumeCoordinator, PlumeData
from .entity import PlumeEntity

# Coordinator-based entities: no parallel updates needed.
PARALLEL_UPDATES = 0

ADVICE_NORMAL = "normal"
ADVICE_PREPARE = "prepare"
ADVICE_SAVE = "save"


def _tomorrow(result: PlumeResult) -> dict[str, Any] | None:
    return result.day(1, dt_util.now().date())


def _day_value(key: str, offset: int = 1) -> Callable[[PlumeData], Any]:
    def value(data: PlumeData) -> Any:
        day = data.result.day(offset, dt_util.now().date())
        return None if day is None else day.get(key)

    return value


def _band(low: str, high: str) -> Callable[[PlumeData], dict[str, Any]]:
    def attrs(data: PlumeData) -> dict[str, Any]:
        day = _tomorrow(data.result)
        if day is None:
            return {}
        return {"p10": day.get(low), "p90": day.get(high)}

    return attrs


def df_chances(data: PlumeData) -> list[int]:
    """Dunkelflaute chance of today, tomorrow and the day after."""
    today = dt_util.now().date()
    out = []
    for offset in range(3):
        day = data.result.day(offset, today)
        if day is not None and "df_chance" in day:
            out.append(int(day["df_chance"]))
    return out


def df_advice(data: PlumeData, threshold: int) -> str | None:
    """``save`` on a Dunkelflaute day, ``prepare`` the 2 days before it."""
    chances = df_chances(data)
    if not chances:
        return None
    if chances[0] >= threshold:
        return ADVICE_SAVE
    if any(c >= threshold for c in chances[1:]):
        return ADVICE_PREPARE
    return ADVICE_NORMAL


@dataclass(frozen=True, kw_only=True)
class PlumeSensorDescription(SensorEntityDescription):
    """Describes a plume sensor."""

    value_fn: Callable[[PlumeData], Any]
    attrs_fn: Callable[[PlumeData], dict[str, Any]] | None = None
    dunkelflaute: bool = False


def _chance(key: str, *, enabled: bool = True) -> PlumeSensorDescription:
    return PlumeSensorDescription(
        key=f"{key}_tomorrow",
        translation_key=f"{key}_tomorrow",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=enabled,
        value_fn=_day_value(key),
    )


SENSORS: tuple[PlumeSensorDescription, ...] = (
    PlumeSensorDescription(
        key="max_temperature_tomorrow",
        translation_key="max_temperature_tomorrow",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_day_value("tmax"),
        attrs_fn=_band("tmax_p10", "tmax_p90"),
    ),
    PlumeSensorDescription(
        key="min_temperature_tomorrow",
        translation_key="min_temperature_tomorrow",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_day_value("tmin"),
        attrs_fn=_band("tmin_p10", "tmin_p90"),
    ),
    PlumeSensorDescription(
        key="precipitation_tomorrow",
        translation_key="precipitation_tomorrow",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_day_value("precip"),
        attrs_fn=lambda data: {"p90": (_tomorrow(data.result) or {}).get("precip_p90")},
    ),
    PlumeSensorDescription(
        key="sunshine_tomorrow",
        translation_key="sunshine_tomorrow",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_day_value("sun"),
        attrs_fn=_band("sun_p10", "sun_p90"),
    ),
    _chance("rain_chance"),
    _chance("frost_chance"),
    _chance("snow_chance", enabled=False),
    _chance("storm_chance", enabled=False),
    _chance("thunder_chance", enabled=False),
    _chance("slippery_chance", enabled=False),
    PlumeSensorDescription(
        key="confident_until",
        translation_key="confident_until",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda data: data.result.confident_until,
    ),
    PlumeSensorDescription(
        key="first_frost",
        translation_key="first_frost",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda data: data.result.first_frost,
    ),
    PlumeSensorDescription(
        key="dunkelflaute_chance_today",
        translation_key="dunkelflaute_chance_today",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        dunkelflaute=True,
        value_fn=_day_value("df_chance", 0),
    ),
    PlumeSensorDescription(
        key="dunkelflaute_chance_tomorrow",
        translation_key="dunkelflaute_chance_tomorrow",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        dunkelflaute=True,
        value_fn=_day_value("df_chance", 1),
    ),
    PlumeSensorDescription(
        key="dunkelflaute_chance_next_3_days",
        translation_key="dunkelflaute_chance_next_3_days",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        dunkelflaute=True,
        value_fn=lambda data: max(df_chances(data), default=None),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlumeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of one location."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [PlumeForecastSensor(coordinator)]
    entities.extend(
        PlumeSensor(coordinator, description)
        for description in SENSORS
        if coordinator.dunkelflaute or not description.dunkelflaute
    )
    if coordinator.dunkelflaute:
        entities.append(PlumeAdviceSensor(coordinator))
    async_add_entities(entities)


class PlumeSensor(PlumeEntity, SensorEntity):
    """A value of the daily statistics."""

    entity_description: PlumeSensorDescription

    @property
    def native_value(self) -> float | int | date | None:
        """The value from the last fetch."""
        value: float | int | date | None = self.entity_description.value_fn(
            self.coordinator.data
        )
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Ensemble band, where the sensor has one."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)


class PlumeForecastSensor(PlumeEntity, SensorEntity):
    """Time of the last fetch; carries the tables for the card.

    The tables are large and change every fetch: they are kept out of the
    recorder.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({"days", "series"})

    def __init__(self, coordinator: PlumeCoordinator) -> None:
        """Set up the forecast sensor."""
        super().__init__(
            coordinator,
            SensorEntityDescription(key="forecast", translation_key="forecast"),
        )

    @property
    def native_value(self) -> datetime:
        """Time of the last successful fetch."""
        return self.coordinator.data.fetched_at

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Daily table and fan chart series for the card."""
        data = self.coordinator.data
        options = self.coordinator.config_entry.options
        return {
            "plume_version": 1,
            "model": MODEL,
            "members": data.result.members,
            "dunkelflaute": data.result.dunkelflaute,
            "dunkelflaute_threshold": options.get(
                CONF_DUNKELFLAUTE_THRESHOLD, DEFAULT_DUNKELFLAUTE_THRESHOLD
            ),
            "attribution_url": ATTRIBUTION_URL,
            "days": data.result.days,
            "series": data.result.series,
        }


class PlumeAdviceSensor(PlumeEntity, SensorEntity):
    """What to do around a Dunkelflaute (heuristic)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [ADVICE_NORMAL, ADVICE_PREPARE, ADVICE_SAVE]

    def __init__(self, coordinator: PlumeCoordinator) -> None:
        """Set up the advice sensor."""
        super().__init__(
            coordinator,
            SensorEntityDescription(
                key="dunkelflaute_advice", translation_key="dunkelflaute_advice"
            ),
        )

    @property
    def native_value(self) -> str | None:
        """normal, prepare or save."""
        threshold = int(
            self.coordinator.config_entry.options.get(
                CONF_DUNKELFLAUTE_THRESHOLD, DEFAULT_DUNKELFLAUTE_THRESHOLD
            )
        )
        return df_advice(self.coordinator.data, threshold)
