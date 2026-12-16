"""Sensor for Bravia TV: where the TV sends its sound."""

from typing import override

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BraviaTVConfigEntry, BraviaTVCoordinator
from .entity import BraviaTVEntity
from .extras import SOUND_OUTPUT_STATES

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: BraviaTVConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Bravia TV sensor."""
    unique_id = config_entry.unique_id
    assert unique_id is not None
    async_add_entities([BraviaTVSoundOutputSensor(config_entry.runtime_data, unique_id)])


class BraviaTVSoundOutputSensor(BraviaTVEntity, SensorEntity):
    """Sound output (audio/getSoundSettings outputTerminal).

    "hdmi" / "audioSystem" = an AV receiver over (e)ARC; "speaker" = the TV's own speakers.
    """

    _attr_translation_key = "sound_output"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(SOUND_OUTPUT_STATES.values())

    def __init__(self, coordinator: BraviaTVCoordinator, unique_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, unique_id)
        self._attr_unique_id = f"{unique_id}_sound_output"

    @property
    @override
    def available(self) -> bool:
        return super().available and self.coordinator.is_on

    @property
    @override
    def native_value(self) -> str | None:
        return SOUND_OUTPUT_STATES.get(self.coordinator.sound_output or "")

    @property
    @override
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"raw_value": self.coordinator.sound_output}
