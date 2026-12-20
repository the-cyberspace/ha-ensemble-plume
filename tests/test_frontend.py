"""Tests of the bundled card: static path and dashboard resource."""

from __future__ import annotations

import re
from http import HTTPStatus
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.ensemble_plume import async_unload_entry, frontend
from custom_components.ensemble_plume.const import DOMAIN
from custom_components.ensemble_plume.frontend import CARD_PATH, DATA_CARD

from .conftest import URL, entry_for, setup_entry

CARD_URL = re.compile(r"/ensemble_plume/ensemble-plume-card\.js\?v=[0-9a-f]{8}")
OTHER = {"res_type": "module", "url": "/local/community/other-card/other-card.js"}


def _items(hass: HomeAssistant) -> list[dict[str, Any]]:
    return list(hass.data[LOVELACE_DATA].resources.async_items())


def _card_items(hass: HomeAssistant) -> list[dict[str, Any]]:
    return [i for i in _items(hass) if i["url"].startswith(CARD_PATH)]


@pytest.fixture
async def dashboards(hass: HomeAssistant) -> None:
    """HTTP and the dashboards in storage mode, like a default install."""
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "lovelace", {})


@pytest.mark.usefixtures("dashboards")
async def test_card_served_and_registered(
    hass: HomeAssistant,
    api: AiohttpClientMocker,
    hass_client: ClientSessionGenerator,
) -> None:
    """One install serves the card and adds exactly one dashboard resource."""
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    (item,) = _card_items(hass)
    assert item["type"] == "module"
    assert CARD_URL.fullmatch(item["url"])
    assert item["url"] == hass.data[DATA_CARD].url

    client = await hass_client()
    response = await client.get(item["url"])
    assert response.status == HTTPStatus.OK
    text = await response.text()
    assert "if (customElements.get(TAG)) return;" in text
    assert "https://open-meteo.com/" in text
    assert "fetch(" not in text  # the card makes no requests of its own


@pytest.mark.usefixtures("dashboards")
async def test_reload_and_entries_keep_one_resource(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """Reloads and a second entry never add a second resource."""
    first = await setup_entry(hass)
    assert await hass.config_entries.async_reload(first.entry_id)
    await hass.async_block_till_done()
    assert len(_card_items(hass)) == 1

    second = entry_for(entry_id="01JENSEMBLEPLUMETEST000001", unique_id="52.0,5.0")
    second.add_to_hass(hass)
    assert await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()
    assert len(_card_items(hass)) == 1

    # The resource stays while one entry is still loaded ...
    assert await hass.config_entries.async_unload(first.entry_id)
    assert len(_card_items(hass)) == 1
    # ... and goes with the last one (unload, disable or delete).
    assert await hass.config_entries.async_unload(second.entry_id)
    assert _card_items(hass) == []


@pytest.mark.usefixtures("dashboards")
async def test_old_and_double_resources_updated(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """An older version query is updated, a double entry removed, others kept."""
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_create_item({"res_type": "module", "url": OTHER["url"]})
    for _ in range(2):
        await resources.async_create_item(
            {"res_type": "module", "url": f"{CARD_PATH}?v=0123abcd"}
        )
    await setup_entry(hass)
    (item,) = _card_items(hass)
    assert item["url"] == hass.data[DATA_CARD].url
    assert OTHER["url"] in [i["url"] for i in _items(hass)]


@pytest.mark.usefixtures("dashboards")
async def test_remove_entry_that_never_loaded(
    hass: HomeAssistant, api: AiohttpClientMocker, aioclient_mock: AiohttpClientMocker
) -> None:
    """Deleting the last entry removes the resource, also when it did not load."""
    entry = await setup_entry(hass)
    assert len(_card_items(hass)) == 1
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=502)
    # The reload reports False: the entry did not load again.
    assert not await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    # A failed setup leaves the resource of the previous run.
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_create_item({"res_type": "module", "url": CARD_PATH})
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _card_items(hass) == []


@pytest.mark.usefixtures("dashboards")
async def test_remove_entry_keeps_resource_for_others(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """Deleting one of two entries keeps the resource for the other."""
    await setup_entry(hass)
    second = entry_for(entry_id="01JENSEMBLEPLUMETEST000001", unique_id="52.0,5.0")
    second.add_to_hass(hass)
    assert await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()
    await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert len(_card_items(hass)) == 1


async def test_yaml_mode(
    hass: HomeAssistant, api: AiohttpClientMocker, caplog: pytest.LogCaptureFixture
) -> None:
    """In YAML mode the card is served, but the resource is up to the user."""
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(
        hass, "lovelace", {"lovelace": {"resource_mode": "yaml"}}
    )
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert DATA_CARD in hass.data
    assert "add /ensemble_plume/ensemble-plume-card.js as a module" in caplog.text
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_without_dashboards(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """Without the dashboards integration the card is only served."""
    assert await async_setup_component(hass, "http", {})
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert DATA_CARD in hass.data
    assert LOVELACE_DATA not in hass.data
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_without_http(hass: HomeAssistant, api: AiohttpClientMocker) -> None:
    """Without HTTP nothing is served or registered."""
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert DATA_CARD not in hass.data
    await frontend.async_add_card_resource(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_old_card_moved_issue_removed(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """The repair of 0.2.x (install the card separately) goes away."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        "card_moved",
        is_fixable=False,
        is_persistent=True,
        severity=ir.IssueSeverity.WARNING,
        translation_key="card_moved",
    )
    await setup_entry(hass)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "card_moved") is None


@pytest.mark.usefixtures("dashboards")
async def test_failed_unload_keeps_resource(
    hass: HomeAssistant, api: AiohttpClientMocker
) -> None:
    """When the platforms do not unload, the card resource stays."""
    entry = await setup_entry(hass)
    with patch.object(
        hass.config_entries, "async_unload_platforms", return_value=False
    ):
        assert not await async_unload_entry(hass, entry)
    assert len(_card_items(hass)) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
