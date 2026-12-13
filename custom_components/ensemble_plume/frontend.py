"""Serve the dashboard card that comes with the integration.

The card is one JavaScript module next to this file. Home Assistant loads
it on every page (``add_extra_js_url``), so users do not have to add a
dashboard resource.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

CARD_FILE = Path(__file__).parent / "frontend" / "ensemble-plume-card.js"
# No path segment may be called "static": the service worker of Home
# Assistant caches those for good and ignores the version query.
CARD_URL = f"/{DOMAIN}/ensemble-plume-card.js"
DATA_CARD_URL: HassKey[str] = HassKey(f"{DOMAIN}_card_url")


def _file_hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()[:8]


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card module and load it on every page, once per run."""
    if DATA_CARD_URL in hass.data or "frontend" not in hass.config.components:
        return
    version = await hass.async_add_executor_job(_file_hash, CARD_FILE)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=True)]
    )
    url = f"{CARD_URL}?v={version}"
    add_extra_js_url(hass, url)
    hass.data[DATA_CARD_URL] = url
