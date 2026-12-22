"""The SpotSteer integration."""

import logging

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.start import async_at_started

from .const import (
    CARD_SOURCE_PATH,
    CARD_URL,
    DOMAIN,
    PLATFORMS,
    STARTUP_MESSAGE,
    VERSION,
)
from .coordinator import SpotSteerCoordinator

_LOGGER: logging.Logger = logging.getLogger(__package__)

# Set up from the UI only; async_setup exists just to serve the card.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Serve the bundled Lovelace card, once per Home Assistant start."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, hass.config.path(CARD_SOURCE_PATH), True)]
    )
    # The version query busts the browser cache on update.
    frontend.add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    _LOGGER.debug("Registered %s", CARD_URL)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SpotSteer from a config entry."""
    _LOGGER.debug("async_setup_entry")

    if hass.data.get(DOMAIN) is None:
        hass.data.setdefault(DOMAIN, {})
        _LOGGER.info(STARTUP_MESSAGE)

    coordinator = SpotSteerCoordinator(hass, entry)
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # The config entities restore their values as they are added, so the first
    # fetch happens once the platforms are up rather than before them.
    await coordinator.async_refresh()

    # The controlled switch may not exist yet during a cold start. Fires at once if HA is up.
    async def _apply_when_started(_hass: HomeAssistant) -> None:
        await coordinator.async_apply_control()

    entry.async_on_unload(async_at_started(hass, _apply_when_started))

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Handle removal of an entry."""
    _LOGGER.debug("async_unload_entry")
    coordinator: SpotSteerCoordinator = hass.data[DOMAIN][entry.entry_id]
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        coordinator.unsubscribe_listeners()
        hass.data[DOMAIN].pop(entry.entry_id)
    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after the options change. Home Assistant runs the unload callbacks in between."""
    await hass.config_entries.async_reload(entry.entry_id)
