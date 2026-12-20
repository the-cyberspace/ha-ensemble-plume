"""Serve the dashboard card that comes with the integration.

The card is one JavaScript module in ``www/`` next to this file. The
integration serves it from its own static path and keeps one dashboard
resource for it while at least one entry is loaded, so users do not have to
install the card or add a resource themselves.

The resource is found again by the path of its URL, so a reload, a second
entry or an update never adds a second resource: an update only changes the
``?v=`` query. Only the storage mode of the dashboards has resources that an
integration can change; in YAML mode the user adds the resource by hand.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Any

from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.core import HomeAssistant
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILE = Path(__file__).parent / "www" / "ensemble-plume-card.js"
# No path segment may be called "static": the service worker of Home
# Assistant caches those for good and ignores the version query.
CARD_PATH = f"/{DOMAIN}/ensemble-plume-card.js"


@dataclass
class CardData:
    """The served card, once per run of Home Assistant."""

    url: str
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


DATA_CARD: HassKey[CardData] = HassKey(f"{DOMAIN}_card")


def _file_hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()[:8]


async def async_serve_card(hass: HomeAssistant) -> None:
    """Serve the card module from the static path of the integration."""
    if DATA_CARD in hass.data or "http" not in hass.config.components:
        return
    version = await hass.async_add_executor_job(_file_hash, CARD_FILE)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_PATH, str(CARD_FILE), cache_headers=True)]
    )
    hass.data[DATA_CARD] = CardData(url=f"{CARD_PATH}?v={version}")


def _resources(hass: HomeAssistant) -> ResourceStorageCollection | None:
    """The dashboard resources, when an integration may change them."""
    if (lovelace := hass.data.get(LOVELACE_DATA)) is None:
        return None
    resources = lovelace.resources
    if not isinstance(resources, ResourceStorageCollection):
        _LOGGER.info(
            "Dashboards use YAML mode: add %s as a module resource yourself",
            CARD_PATH,
        )
        return None
    return resources


def _ours(resources: ResourceStorageCollection) -> list[dict[str, Any]]:
    """The resources that load this card, whatever their version query."""
    return [
        item
        for item in resources.async_items()
        if str(item.get("url", "")).split("?", 1)[0] == CARD_PATH
    ]


async def _loaded(resources: ResourceStorageCollection) -> None:
    if not resources.loaded:
        await resources.async_load()
        resources.loaded = True


async def async_add_card_resource(hass: HomeAssistant) -> None:
    """Make sure exactly one dashboard resource loads the current card."""
    if (card := hass.data.get(DATA_CARD)) is None or (
        resources := _resources(hass)
    ) is None:
        return
    async with card.lock:
        await _loaded(resources)
        ours = _ours(resources)
        if not ours:
            await resources.async_create_item({"res_type": "module", "url": card.url})
            return
        first, *extra = ours
        if first["url"] != card.url:
            await resources.async_update_item(first["id"], {"url": card.url})
        # A second copy, for example added by hand, would load the card twice.
        for item in extra:
            await resources.async_delete_item(item["id"])


async def async_remove_card_resource(hass: HomeAssistant) -> None:
    """Remove the dashboard resource of the card."""
    if (card := hass.data.get(DATA_CARD)) is None or (
        resources := _resources(hass)
    ) is None:
        return
    async with card.lock:
        await _loaded(resources)
        for item in _ours(resources):
            await resources.async_delete_item(item["id"])
