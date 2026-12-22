"""Setup, error handling and reloads."""

import asyncio
from unittest.mock import patch

import pytest
from homeassistant.helpers import device_registry as dr

from custom_components import spotsteer
from custom_components.spotsteer.api import SpotSteerApiClient
from custom_components.spotsteer.const import VERSION

from .conftest import PLAN, SCHEDULE_URL


async def test_setup_fetches_plan(hass, aioclient_mock, setup_entry):
    """A good answer leaves the coordinator healthy and the entities available."""
    aioclient_mock.post(SCHEDULE_URL, json=PLAN)
    coordinator = await setup_entry()

    assert coordinator.last_update_success
    assert hass.states.get("binary_sensor.boiler_running").state == "off"


@pytest.mark.parametrize("status", [401, 403, 429, 500])
async def test_backend_error_is_a_failed_update(
    hass, aioclient_mock, setup_entry, status
):
    """The API has no credentials, so no status may start a reauth flow."""
    aioclient_mock.post(SCHEDULE_URL, status=status, json=PLAN)
    coordinator = await setup_entry()

    assert not coordinator.last_update_success
    assert hass.config_entries.flow.async_progress() == []


async def test_options_change_reloads_once(hass, config_entry, setup_entry):
    """Each change reloads exactly once, however many changes came before it."""

    async def slow_schedule(self, **kwargs):
        # A real request yields to the event loop, which is when stale listeners piled up.
        await asyncio.sleep(0.01)
        return PLAN

    with patch.object(SpotSteerApiClient, "async_get_schedule", slow_schedule):
        await setup_entry()
        with patch(
            "custom_components.spotsteer.async_setup_entry",
            wraps=spotsteer.async_setup_entry,
        ) as setups:
            for zone in ("A", "B", "C"):
                setups.reset_mock()
                hass.config_entries.async_update_entry(
                    config_entry, options={"zone_code": zone}
                )
                await hass.async_block_till_done()
                assert setups.call_count == 1
                assert len(config_entry.update_listeners) == 1


async def test_device_keeps_user_name(hass, aioclient_mock, config_entry, setup_entry):
    """A name the user gives the device survives a reload."""
    aioclient_mock.post(SCHEDULE_URL, json=PLAN)
    await setup_entry()

    registry = dr.async_get(hass)
    device = dr.async_entries_for_config_entry(registry, config_entry.entry_id)[0]
    assert device.sw_version == VERSION
    registry.async_update_device(device.id, name_by_user="Hot water")

    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    assert registry.async_get(device.id).name_by_user == "Hot water"
