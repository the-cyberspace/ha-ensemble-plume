"""Config flow for the Ensemble plume integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import probatio as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .api import PlumeAuthError, PlumeConnectionError, PlumeError
from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_DUNKELFLAUTE,
    CONF_DUNKELFLAUTE_THRESHOLD,
    CONF_FORECAST_DAYS,
    CONF_LOCATION,
    CONF_PRICE_ENTITY,
    CONF_PRICE_THRESHOLD,
    CONF_ROUND_COORDINATES,
    DEFAULT_DUNKELFLAUTE_THRESHOLD,
    DEFAULT_FORECAST_DAYS,
    DEFAULT_NAME,
    DOMAIN,
    MAX_FORECAST_DAYS,
    MODEL,
    ROUND_DECIMALS,
)
from .coordinator import PlumeConfigEntry, client_for

_LOGGER = logging.getLogger(__name__)


def _coordinates(user_input: Mapping[str, Any]) -> tuple[float, float]:
    location = user_input[CONF_LOCATION]
    lat, lon = float(location[CONF_LATITUDE]), float(location[CONF_LONGITUDE])
    if user_input.get(CONF_ROUND_COORDINATES, True):
        return round(lat, ROUND_DECIMALS), round(lon, ROUND_DECIMALS)
    return round(lat, 4), round(lon, 4)


def _unique_id(lat: float, lon: float) -> str:
    return f"{lat:.4f},{lon:.4f}"


async def _test(
    hass: HomeAssistant,
    lat: float,
    lon: float,
    api_key: str | None = None,
    base_url: str | None = None,
) -> str | None:
    """Fetch one day of one variable; return an error key or None."""
    client = client_for(hass, api_key, base_url)
    try:
        await client.fetch(
            lat, lon, ("temperature_2m",), 1, str(hass.config.time_zone), MODEL
        )
    except PlumeAuthError:
        return "invalid_api_key"
    except PlumeConnectionError:
        return "cannot_connect"
    except PlumeError:
        return "invalid_response"
    except Exception:
        _LOGGER.exception("Unexpected error while testing the Open-Meteo API")
        return "unknown"
    return None


def _location_schema(
    hass: HomeAssistant, lat: float | None = None, lon: float | None = None
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_LOCATION,
                default={
                    CONF_LATITUDE: hass.config.latitude if lat is None else lat,
                    CONF_LONGITUDE: hass.config.longitude if lon is None else lon,
                },
            ): selector.LocationSelector(selector.LocationSelectorConfig(radius=False)),
            vol.Required(CONF_ROUND_COORDINATES, default=True): bool,
        }
    )


class EnsemblePlumeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a location."""

    VERSION = 1
    # 1.2 (integration 0.2.0): the card moved to its own repository
    MINOR_VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: PlumeConfigEntry) -> PlumeOptionsFlow:
        """The options flow."""
        return PlumeOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a name and a location."""
        errors: dict[str, str] = {}
        if user_input is not None:
            lat, lon = _coordinates(user_input)
            await self.async_set_unique_id(_unique_id(lat, lon))
            self._abort_if_unique_id_configured()
            if (error := await _test(self.hass, lat, lon)) is None:
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={
                        CONF_LATITUDE: lat,
                        CONF_LONGITUDE: lon,
                        CONF_ROUND_COORDINATES: user_input[CONF_ROUND_COORDINATES],
                    },
                    options={
                        CONF_FORECAST_DAYS: DEFAULT_FORECAST_DAYS,
                        CONF_DUNKELFLAUTE: False,
                        CONF_DUNKELFLAUTE_THRESHOLD: DEFAULT_DUNKELFLAUTE_THRESHOLD,
                    },
                )
            errors["base"] = error
        schema = vol.Schema(
            {vol.Required(CONF_NAME, default=DEFAULT_NAME): str}
        ).extend(_location_schema(self.hass).schema)
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={"terms_url": "https://open-meteo.com/en/terms"},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Move the location."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            lat, lon = _coordinates(user_input)
            await self.async_set_unique_id(_unique_id(lat, lon))
            self._abort_if_unique_id_mismatch_or_configured(entry)
            if (
                error := await _test(
                    self.hass,
                    lat,
                    lon,
                    entry.options.get(CONF_API_KEY),
                    entry.options.get(CONF_BASE_URL),
                )
            ) is None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=_unique_id(lat, lon),
                    data={
                        CONF_LATITUDE: lat,
                        CONF_LONGITUDE: lon,
                        CONF_ROUND_COORDINATES: user_input[CONF_ROUND_COORDINATES],
                    },
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_location_schema(
                self.hass, entry.data[CONF_LATITUDE], entry.data[CONF_LONGITUDE]
            ),
            errors=errors,
        )

    def _abort_if_unique_id_mismatch_or_configured(
        self, entry: PlumeConfigEntry
    ) -> None:
        """Allow the entry's own unique ID, refuse one of another entry."""
        if self.unique_id != entry.unique_id:
            self._abort_if_unique_id_configured()

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """The API key was refused."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new API key (empty: use the free API)."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input.get(CONF_API_KEY) or None
            if (
                error := await _test(
                    self.hass,
                    entry.data[CONF_LATITUDE],
                    entry.data[CONF_LONGITUDE],
                    api_key,
                    entry.options.get(CONF_BASE_URL),
                )
            ) is None:
                options = {k: v for k, v in entry.options.items() if k != CONF_API_KEY}
                if api_key:
                    options[CONF_API_KEY] = api_key
                return self.async_update_reload_and_abort(entry, options=options)
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_API_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    )
                }
            ),
            errors=errors,
        )


OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(
            CONF_FORECAST_DAYS, default=DEFAULT_FORECAST_DAYS
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=MAX_FORECAST_DAYS,
                step=1,
                mode=selector.NumberSelectorMode.SLIDER,
            )
        ),
        vol.Required(CONF_DUNKELFLAUTE, default=False): bool,
        vol.Required(
            CONF_DUNKELFLAUTE_THRESHOLD, default=DEFAULT_DUNKELFLAUTE_THRESHOLD
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=10,
                max=90,
                step=5,
                unit_of_measurement="%",
                mode=selector.NumberSelectorMode.SLIDER,
            )
        ),
        vol.Optional(CONF_PRICE_ENTITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["sensor", "input_number", "number"])
        ),
        vol.Optional(CONF_PRICE_THRESHOLD): selector.NumberSelector(
            selector.NumberSelectorConfig(
                step="any", mode=selector.NumberSelectorMode.BOX
            )
        ),
        vol.Optional(CONF_API_KEY): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
        vol.Optional(CONF_BASE_URL): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
        ),
    }
)


class PlumeOptionsFlow(OptionsFlowWithReload):
    """Forecast length, Dunkelflaute option, API key and server."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options."""
        errors: dict[str, str] = {}
        entry = self.config_entry
        if user_input is not None:
            options = {k: v for k, v in user_input.items() if v not in (None, "")}
            options[CONF_FORECAST_DAYS] = int(options[CONF_FORECAST_DAYS])
            options[CONF_DUNKELFLAUTE_THRESHOLD] = int(
                options[CONF_DUNKELFLAUTE_THRESHOLD]
            )
            base_url = options.get(CONF_BASE_URL)
            if base_url and not base_url.startswith(("http://", "https://")):
                errors[CONF_BASE_URL] = "invalid_url"
            elif (
                options.get(CONF_API_KEY) != entry.options.get(CONF_API_KEY)
                or base_url != entry.options.get(CONF_BASE_URL)
            ) and (
                error := await _test(
                    self.hass,
                    entry.data[CONF_LATITUDE],
                    entry.data[CONF_LONGITUDE],
                    options.get(CONF_API_KEY),
                    base_url,
                )
            ) is not None:
                errors["base"] = error
            if not errors:
                return self.async_create_entry(data=options)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, user_input if user_input is not None else entry.options
            ),
            errors=errors,
        )
