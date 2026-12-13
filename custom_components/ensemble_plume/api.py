"""Client for the Ensemble API of Open-Meteo.

Kept free of Home Assistant imports. One endpoint is used:
``GET <base>/v1/ensemble`` with ``models=ecmwf_ifs025`` returns the hourly
values of the control run and the 50 perturbed members of the ECMWF IFS
ensemble (0.25 degree, 15 days). Members are named ``<variable>_memberNN``.

Terms (https://open-meteo.com/en/terms): the free API is for non-commercial
use only, with limits per IP address. Commercial users pass an API key and
use the customer server. The data is licensed CC BY 4.0.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 60

BASE_VARIABLES: tuple[str, ...] = (
    "temperature_2m",
    "precipitation",
    "wind_gusts_10m",
    "snowfall",
    "sunshine_duration",
    "cape",
    "soil_temperature_0_to_7cm",
    "weather_code",
)
DUNKELFLAUTE_VARIABLES: tuple[str, ...] = ("wind_speed_100m", "shortwave_radiation")


class PlumeError(Exception):
    """Base class for all client errors."""


class PlumeConnectionError(PlumeError):
    """API unreachable, timed out or answered with a server error."""


class PlumeRateLimitError(PlumeConnectionError):
    """The API answered HTTP 429 (limit per IP address or per API key)."""


class PlumeAuthError(PlumeError):
    """The API key was refused."""


class PlumeResponseError(PlumeError):
    """The answer does not look like an Open-Meteo ensemble answer."""


@dataclass(frozen=True, slots=True)
class EnsembleData:
    """Hourly values of all members.

    ``values[variable]`` is a list with one list per member (control run
    first), parallel to ``times``. Missing values are None.
    """

    times: tuple[datetime, ...]
    values: Mapping[str, tuple[tuple[float | None, ...], ...]]
    latitude: float
    longitude: float
    elevation: float | None

    @property
    def members(self) -> int:
        """Number of members of the first variable."""
        for series in self.values.values():
            return len(series)
        return 0


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def parse_ensemble(data: Any, variables: Sequence[str]) -> EnsembleData:
    """Turn the JSON answer into EnsembleData.

    Raises ``PlumeResponseError`` when the time axis or a requested
    variable is missing.
    """
    if not isinstance(data, Mapping):
        raise PlumeResponseError("Answer is not an object")
    hourly = data.get("hourly")
    if not isinstance(hourly, Mapping):
        raise PlumeResponseError("Answer has no hourly block")
    raw_times = hourly.get("time")
    if (
        not isinstance(raw_times, list)
        or not raw_times
        or not all(isinstance(t, int) and not isinstance(t, bool) for t in raw_times)
    ):
        raise PlumeResponseError("Answer has no unix time axis")
    times = tuple(datetime.fromtimestamp(t, UTC) for t in raw_times)
    values: dict[str, tuple[tuple[float | None, ...], ...]] = {}
    for variable in variables:
        keys = [
            variable,
            *sorted(key for key in hourly if key.startswith(f"{variable}_member")),
        ]
        members = []
        for key in keys:
            series = hourly.get(key)
            if not isinstance(series, list) or len(series) != len(times):
                continue
            members.append(tuple(_number(value) for value in series))
        if not members:
            raise PlumeResponseError(f"Answer has no values for {variable}")
        values[variable] = tuple(members)
    return EnsembleData(
        times=times,
        values=values,
        latitude=_number(data.get("latitude")) or 0.0,
        longitude=_number(data.get("longitude")) or 0.0,
        elevation=_number(data.get("elevation")),
    )


def _reason(body: Any) -> str:
    if isinstance(body, Mapping) and isinstance(body.get("reason"), str):
        return str(body["reason"])[:200]
    return ""


class OpenMeteoEnsembleClient:
    """Fetches the ECMWF ensemble for one location."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        api_key: str | None = None,
        user_agent: str = "HomeAssistant-ensemble-plume",
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """Use ``session`` for all requests."""
        self._session = session
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key or None
        self._headers = {"User-Agent": user_agent, "Accept-Encoding": "gzip"}
        self._timeout = aiohttp.ClientTimeout(total=timeout)

    @property
    def url(self) -> str:
        """The endpoint, without parameters."""
        return f"{self._base_url}/v1/ensemble"

    async def fetch(
        self,
        latitude: float,
        longitude: float,
        variables: Sequence[str],
        forecast_days: int,
        time_zone: str,
        model: str = "ecmwf_ifs025",
    ) -> EnsembleData:
        """Fetch the hourly members of ``variables``."""
        params: dict[str, str] = {
            "latitude": f"{latitude:.4f}",
            "longitude": f"{longitude:.4f}",
            "hourly": ",".join(variables),
            "models": model,
            "forecast_days": str(forecast_days),
            "timeformat": "unixtime",
            "timezone": time_zone,
        }
        if self._api_key:
            params["apikey"] = self._api_key
        return parse_ensemble(await self._get(params), variables)

    async def _get(self, params: dict[str, str]) -> Any:
        # The log and the errors name the bare URL: the parameters hold the
        # location and the API key.
        started = time.monotonic()
        try:
            async with self._session.get(
                self.url, params=params, headers=self._headers, timeout=self._timeout
            ) as response:
                _LOGGER.debug(
                    "GET %s answered HTTP %s in %.2f s",
                    self.url,
                    response.status,
                    time.monotonic() - started,
                )
                try:
                    body = await response.json(content_type=None)
                except ValueError:
                    body = None
                if response.status == 429:
                    raise PlumeRateLimitError(f"GET {self.url} answered HTTP 429")
                reason = _reason(body)
                if response.status in (401, 403) or (
                    self._api_key and response.status == 400 and "key" in reason.lower()
                ):
                    raise PlumeAuthError(
                        f"GET {self.url} refused the API key: {reason}"
                    )
                if response.status >= 400:
                    raise PlumeConnectionError(
                        f"GET {self.url} answered HTTP {response.status} {reason}".strip()
                    )
                if body is None:
                    raise PlumeResponseError("Answer is not valid JSON")
                return body
        except TimeoutError as err:
            raise PlumeConnectionError(f"GET {self.url} timed out") from err
        except aiohttp.ClientError as err:
            raise PlumeConnectionError(
                f"GET {self.url} failed: {type(err).__name__}"
            ) from err
