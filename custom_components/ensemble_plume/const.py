"""Constants for the Ensemble plume integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "ensemble_plume"

# Open-Meteo runs the ECMWF ensemble every 6 hours; a fetch every 3 hours
# picks up a new run soon after it arrives and keeps the load low.
UPDATE_INTERVAL: Final = timedelta(hours=3)

DEFAULT_BASE_URL: Final = "https://ensemble-api.open-meteo.com"
# Commercial users with an API key use the customer server.
CUSTOMER_BASE_URL: Final = "https://customer-ensemble-api.open-meteo.com"
MODEL: Final = "ecmwf_ifs025"
MAX_FORECAST_DAYS: Final = 15

ATTRIBUTION: Final = (
    "Weather data by Open-Meteo.com (CC BY 4.0), based on data and products "
    "of the European Centre for Medium-Range Weather Forecasts (ECMWF)"
)
ATTRIBUTION_URL: Final = "https://open-meteo.com/"

CONF_LOCATION: Final = "location"
CONF_ROUND_COORDINATES: Final = "round_coordinates"
CONF_FORECAST_DAYS: Final = "forecast_days"
CONF_API_KEY: Final = "api_key"
CONF_BASE_URL: Final = "base_url"
CONF_DUNKELFLAUTE: Final = "dunkelflaute"
CONF_DUNKELFLAUTE_THRESHOLD: Final = "dunkelflaute_threshold"
CONF_PRICE_ENTITY: Final = "price_entity"
CONF_PRICE_THRESHOLD: Final = "price_threshold"

DEFAULT_NAME: Final = "Ensemble plume"
DEFAULT_FORECAST_DAYS: Final = 15
DEFAULT_DUNKELFLAUTE_THRESHOLD: Final = 50

# Coordinates are rounded to this many decimals before they leave Home
# Assistant (0.1 degree is about 10 km, finer than the 25 km model grid).
ROUND_DECIMALS: Final = 1

ISSUE_RATE_LIMITED: Final = "rate_limited"
# Shown once after the update from 0.1.x: the card is no longer bundled.
ISSUE_CARD_MOVED: Final = "card_moved"
CARD_REPOSITORY_URL: Final = "https://github.com/the-cyberspace/ensemble-plume-card"
