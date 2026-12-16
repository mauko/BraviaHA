"""Picture mode, power saving, picture off and sound output entities (fake TV)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry
import pytest

# Import first so patch() can find the module.
import custom_components.braviatv  # noqa: F401

from ..test_extras import PICTURE_RESULT

TV = "sony_xr_65a80j"


def make_client() -> MagicMock:
    client = MagicMock()
    client.mac = "AA:BB:CC:DD:EE:FF"
    client.connect = AsyncMock()
    client.get_power_status = AsyncMock(return_value="active")
    client.get_system_info = AsyncMock(
        return_value={"model": "XR-65A80J", "serial": "123", "generation": "5.6.0",
                      "macAddr": "AA:BB:CC:DD:EE:FF"}
    )
    client.get_external_status = AsyncMock(return_value=[])
    client.get_app_list = AsyncMock(return_value=[])
    client.get_content_list_all = AsyncMock(return_value=[])
    client.get_volume_info = AsyncMock(return_value={"volume": 60, "mute": False})
    client.get_playing_info = AsyncMock(return_value={})
    client.get_power_saving_mode = AsyncMock(return_value="off")
    client.get_picture_setting = AsyncMock(return_value=PICTURE_RESULT)
    client.get_sound_settings = AsyncMock(return_value="audioSystem")
    client.set_power_saving_mode = AsyncMock(return_value=True)
    client.set_picture_setting = AsyncMock(return_value={"result": [], "id": 1})
    return client


async def setup(hass: HomeAssistant, client: MagicMock) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain="braviatv",
        unique_id="very_unique_string",
        title="Sony XR-65A80J",
        minor_version=2,
        data={
            "host": "10.1.2.200",
            "mac": "AA:BB:CC:DD:EE:FF",
            "pin": "1234",
            "use_psk": True,
        },
    )
    entry.add_to_hass(hass)
    with patch("custom_components.braviatv.BraviaClient", return_value=client):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def entity_id(hass: HomeAssistant, platform: str, suffix: str) -> str:
    ids = [e for e in hass.states.async_entity_ids(platform) if e.endswith(suffix)]
    assert len(ids) == 1, (suffix, hass.states.async_entity_ids(platform))
    return ids[0]


async def call(hass, domain, service, eid, **data):
    await hass.services.async_call(domain, service, {"entity_id": eid, **data}, blocking=True)


async def test_states(hass: HomeAssistant):
    client = make_client()
    await setup(hass, client)
    mode = hass.states.get(entity_id(hass, "select", "picture_mode"))
    assert mode.state == "Cinema"
    assert mode.attributes["options"] == [
        "Vivid", "Standard", "Cinema", "Custom", "Dolby Vision Bright"
    ]
    assert mode.attributes["brightness"] == "30"
    assert mode.attributes["raw_value"] == "cinema"
    assert hass.states.get(entity_id(hass, "select", "power_saving_mode")).state == "Off"
    assert hass.states.get(entity_id(hass, "switch", "picture_off")).state == "off"
    sound = hass.states.get(entity_id(hass, "sensor", "sound_output"))
    assert sound.state == "audio_system"
    assert sound.attributes["raw_value"] == "audioSystem"


async def test_picture_off_round_trip(hass: HomeAssistant):
    client = make_client()
    client.get_power_saving_mode.return_value = "low"
    await setup(hass, client)
    switch = entity_id(hass, "switch", "picture_off")
    assert hass.states.get(switch).state == "off"

    await call(hass, "switch", "turn_on", switch)
    client.set_power_saving_mode.assert_awaited_with("pictureOff")

    # The TV reports picture off; turning the switch off goes back to "low".
    client.get_power_saving_mode.return_value = "pictureOff"
    coordinator = hass.config_entries.async_entries("braviatv")[0].runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "on"
    await call(hass, "switch", "turn_off", switch)
    client.set_power_saving_mode.assert_awaited_with("low")


async def test_set_picture_mode_and_power_saving(hass: HomeAssistant):
    client = make_client()
    await setup(hass, client)
    await call(hass, "select", "select_option", entity_id(hass, "select", "picture_mode"),
               option="Dolby Vision Bright")
    client.set_picture_setting.assert_awaited_with("pictureMode", "dolbyVisionBright")
    await call(hass, "select", "select_option", entity_id(hass, "select", "power_saving_mode"),
               option="Picture off")
    client.set_power_saving_mode.assert_awaited_with("pictureOff")


async def test_refused_commands_raise(hass: HomeAssistant):
    client = make_client()
    client.set_power_saving_mode.return_value = False
    client.set_picture_setting.return_value = {"error": [15, "unsupported"], "id": 1}
    await setup(hass, client)
    with pytest.raises(HomeAssistantError):
        await call(hass, "switch", "turn_on", entity_id(hass, "switch", "picture_off"))
    with pytest.raises(HomeAssistantError):
        await call(hass, "select", "select_option", entity_id(hass, "select", "picture_mode"),
                   option="Vivid")


async def test_unsupported_calls_make_entities_unavailable(hass: HomeAssistant):
    client = make_client()
    client.get_power_saving_mode.return_value = ""
    client.get_picture_setting.return_value = []
    client.get_sound_settings.side_effect = IndexError
    await setup(hass, client)
    for platform, suffix in (("select", "picture_mode"), ("select", "power_saving_mode"),
                             ("switch", "picture_off")):
        assert hass.states.get(entity_id(hass, platform, suffix)).state == "unavailable"
    assert hass.states.get(entity_id(hass, "sensor", "sound_output")).state == "unknown"
    # The media player still works.
    assert hass.states.get(entity_id(hass, "media_player", "")).state == "on"


async def test_tv_off(hass: HomeAssistant):
    client = make_client()
    client.get_power_status.return_value = "standby"
    await setup(hass, client)
    assert hass.states.get(entity_id(hass, "select", "picture_mode")).state == "unavailable"
    client.get_picture_setting.assert_not_awaited()
