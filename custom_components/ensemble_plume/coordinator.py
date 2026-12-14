"""Data update coordinator for the Ensemble plume integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    BASE_VARIABLES,
    DUNKELFLAUTE_VARIABLES,
    OpenMeteoEnsembleClient,
    PlumeAuthError,
    PlumeError,
    PlumeRateLimitError,
)
from .calc import PlumeResult, summarize
from .const import (
    CONF_DUNKELFLAUTE,
    CONF_FORECAST_DAYS,
    CUSTOMER_BASE_URL,
    DEFAULT_BASE_URL,
    DEFAULT_FORECAST_DAYS,
    DOMAIN,
    ISSUE_RATE_LIMITED,
    MODEL,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type PlumeConfigEntry = ConfigEntry[PlumeCoordinator]

USER_AGENT = "HomeAssistant-ensemble-plume (+https://github.com/the-cyberspace/ha-ensemble-plume)"


def base_url_for(api_key: str | None, base_url: str | None) -> str:
    """The server to use: own URL, else the customer server with a key."""
    if base_url:
        return base_url
    return CUSTOMER_BASE_URL if api_key else DEFAULT_BASE_URL


def client_for(
    hass: HomeAssistant, api_key: str | None, base_url: str | None
) -> OpenMeteoEnsembleClient:
    """A client with the shared session of Home Assistant."""
    return OpenMeteoEnsembleClient(
        async_get_clientsession(hass),
        base_url_for(api_key, base_url),
        api_key,
        USER_AGENT,
    )


@dataclass(slots=True)
class PlumeData:
    """The result of one fetch."""

    result: PlumeResult
    fetched_at: datetime
    # Grid cell that Open-Meteo used (the model grid, not the request).
    grid_latitude: float
    grid_longitude: float


class PlumeCoordinator(DataUpdateCoordinator[PlumeData]):
    """Fetches the ensemble every 3 hours and computes the statistics."""

    config_entry: PlumeConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PlumeConfigEntry,
        client: OpenMeteoEnsembleClient,
    ) -> None:
        """Set up the coordinator for one location."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        # Shown as the software version of the service device (set in setup).
        self.integration_version: str | None = None

    @property
    def latitude(self) -> float:
        """Latitude sent to the API (already rounded when chosen)."""
        return float(self.config_entry.data[CONF_LATITUDE])

    @property
    def longitude(self) -> float:
        """Longitude sent to the API (already rounded when chosen)."""
        return float(self.config_entry.data[CONF_LONGITUDE])

    @property
    def dunkelflaute(self) -> bool:
        """True when the Dunkelflaute option is on."""
        return bool(self.config_entry.options.get(CONF_DUNKELFLAUTE, False))

    @property
    def variables(self) -> tuple[str, ...]:
        """The variables to request."""
        if self.dunkelflaute:
            return BASE_VARIABLES + DUNKELFLAUTE_VARIABLES
        return BASE_VARIABLES

    async def _async_update_data(self) -> PlumeData:
        forecast_days = int(
            self.config_entry.options.get(CONF_FORECAST_DAYS, DEFAULT_FORECAST_DAYS)
        )
        try:
            ensemble = await self.client.fetch(
                self.latitude,
                self.longitude,
                self.variables,
                forecast_days,
                str(self.hass.config.time_zone),
                MODEL,
            )
        except PlumeAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="auth_failed"
            ) from err
        except PlumeRateLimitError as err:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_RATE_LIMITED,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_RATE_LIMITED,
                learn_more_url="https://open-meteo.com/en/terms",
            )
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="rate_limited"
            ) from err
        except PlumeError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        ir.async_delete_issue(self.hass, DOMAIN, ISSUE_RATE_LIMITED)
        result = await self.hass.async_add_executor_job(
            summarize,
            ensemble,
            dt_util.get_default_time_zone(),
            self.latitude,
            self.dunkelflaute,
        )
        return PlumeData(
            result=result,
            fetched_at=dt_util.utcnow(),
            grid_latitude=ensemble.latitude,
            grid_longitude=ensemble.longitude,
        )

    def summary(self) -> dict[str, Any]:
        """Short description of the last result, for diagnostics."""
        data: PlumeData | None = self.data
        if data is None:
            return {}
        result = data.result
        return {
            "fetched_at": data.fetched_at.isoformat(),
            "members": result.members,
            "days": len(result.days),
            "first_day": result.days[0]["date"] if result.days else None,
            "dunkelflaute": result.dunkelflaute,
            "confident_until": str(result.confident_until),
        }
