"""Tests of the diagnostics."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.ensemble_plume.const import CONF_API_KEY

from .conftest import setup_entry


async def test_diagnostics(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """Location and key are redacted."""
    from .conftest import make_answer

    aioclient_mock.get(
        "https://customer-ensemble-api.open-meteo.com/v1/ensemble", json=make_answer()
    )
    entry = await setup_entry(hass, {CONF_API_KEY: "secret"})
    diag = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diag["data"]["latitude"] == "**REDACTED**"
    assert diag["data"]["longitude"] == "**REDACTED**"
    assert diag["options"][CONF_API_KEY] == "**REDACTED**"
    assert diag["result"]["members"] == 51
    assert diag["result"]["days"] == 15
    assert "secret" not in str(diag)
    assert "52.1" not in str(diag)


async def test_summary_without_data(hass: HomeAssistant) -> None:
    """No data yet: empty summary."""
    from unittest.mock import MagicMock

    from custom_components.ensemble_plume.coordinator import PlumeCoordinator

    coordinator = PlumeCoordinator.__new__(PlumeCoordinator)
    coordinator.data = None  # type: ignore[assignment]
    assert coordinator.summary() == {}
    assert MagicMock
