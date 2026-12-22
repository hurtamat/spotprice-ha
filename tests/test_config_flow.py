"""The setup form."""

from homeassistant.data_entry_flow import FlowResultType

from .conftest import BASE_URL, ZONE

ZONES = [{"code": ZONE, "name": "Czechia"}]


async def test_user_flow_creates_entry(hass, aioclient_mock):
    """Picking a zone the backend lists creates the entry on the default URL."""
    aioclient_mock.get(f"{BASE_URL}/api/zones", json=ZONES)
    aioclient_mock.get(f"{BASE_URL}/api/zones/resolve", json={"code": ZONE})

    result = await hass.config_entries.flow.async_init(
        "spotsteer", context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device_name": "Boiler", "zone_code": ZONE}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["base_url"] == BASE_URL
    assert result["data"]["zone_code"] == ZONE


async def test_unreachable_backend_reveals_url_field(hass, aioclient_mock):
    """A failed connection on submit shows an error and offers the address field."""
    aioclient_mock.get(f"{BASE_URL}/api/zones", json=ZONES)
    aioclient_mock.get(f"{BASE_URL}/api/zones/resolve", json={"code": ZONE})
    result = await hass.config_entries.flow.async_init(
        "spotsteer", context={"source": "user"}
    )

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE_URL}/api/zones", status=503)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device_name": "Boiler", "zone_code": ZONE}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert "base_url" in result["data_schema"].schema
