"""Shared fixtures."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

# Imported up front: Home Assistant puts its test config dir first on sys.path, and that dir
# carries its own custom_components package, which would otherwise shadow ours.
import custom_components.spotsteer  # noqa: F401

BASE_URL = "https://api.spotsteer.eu"
SCHEDULE_URL = f"{BASE_URL}/api/homeassistant/schedule"
PLAN = {"zone_name": "CZ", "scheduled": False, "blocks": [], "curve": []}
ZONE = "10YCZ-CEPS-----N"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/spotsteer."""
    yield


@pytest.fixture(autouse=True)
def stub_web_dependencies(hass):
    """The manifest depends on http and frontend, for the card; tests run neither."""
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.update({"http", "frontend"})
    with patch("homeassistant.components.frontend.add_extra_js_url"):
        yield


@pytest.fixture(name="mock_bluetooth_adapters")
def mock_bluetooth_adapters():
    """The harness's own Bluetooth fixture patches a name newer habluetooth no longer has."""
    yield


@pytest.fixture
def config_entry(hass):
    """A SpotSteer entry, added but not set up."""
    entry = MockConfigEntry(
        domain="spotsteer",
        title="Boiler",
        data={"device_name": "Boiler", "base_url": BASE_URL, "zone_code": ZONE},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def setup_entry(hass, config_entry):
    """Set up config_entry and return its coordinator."""

    async def _setup():
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
        return hass.data["spotsteer"][config_entry.entry_id]

    return _setup
