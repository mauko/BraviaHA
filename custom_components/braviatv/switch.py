"""Switch for Bravia TV: picture off (screen off while the TV keeps playing)."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BraviaTVConfigEntry, BraviaTVCoordinator
from .entity import BraviaTVEntity
from .extras import PICTURE_OFF

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: BraviaTVConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Bravia TV switch."""
    unique_id = config_entry.unique_id
    assert unique_id is not None
    async_add_entities([BraviaTVPictureOffSwitch(config_entry.runtime_data, unique_id)])


class BraviaTVPictureOffSwitch(BraviaTVEntity, SwitchEntity):
    """On = the screen is off (power saving mode "pictureOff"), sound keeps going.

    Turning it off goes back to the power saving mode in use before.
    """

    _attr_translation_key = "picture_off"

    def __init__(self, coordinator: BraviaTVCoordinator, unique_id: str) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, unique_id)
        self._attr_unique_id = f"{unique_id}_picture_off"
        self._previous_mode = "off"

    @property
    @override
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.is_on
            and self.coordinator.power_saving_mode is not None
        )

    @property
    @override
    def is_on(self) -> bool | None:
        mode = self.coordinator.power_saving_mode
        if mode is None:
            return None
        if mode != PICTURE_OFF:
            self._previous_mode = mode
        return mode == PICTURE_OFF

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_power_saving_mode(PICTURE_OFF)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_power_saving_mode(self._previous_mode)
