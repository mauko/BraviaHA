"""Select entities for Bravia TV: picture mode and power saving mode."""

from typing import Any, override

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BraviaTVConfigEntry, BraviaTVCoordinator
from .entity import BraviaTVEntity
from .extras import (
    PICTURE_MODE,
    POWER_SAVING_CODES,
    POWER_SAVING_MODES,
    humanize,
    picture_attributes,
    picture_mode_options,
)

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: BraviaTVConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Bravia TV select entities."""
    coordinator = config_entry.runtime_data
    unique_id = config_entry.unique_id
    assert unique_id is not None
    async_add_entities(
        [
            BraviaTVPictureModeSelect(coordinator, unique_id),
            BraviaTVPowerSavingSelect(coordinator, unique_id),
        ]
    )


class BraviaTVPictureModeSelect(BraviaTVEntity, SelectEntity):
    """Picture mode (video/getPictureQualitySettings).

    The options are the modes the TV offers for the current input and signal
    (Dolby Vision modes only show up while Dolby Vision plays).
    """

    _attr_translation_key = "picture_mode"

    def __init__(self, coordinator: BraviaTVCoordinator, unique_id: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, unique_id)
        self._attr_unique_id = f"{unique_id}_picture_mode"

    @property
    @override
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.is_on
            and PICTURE_MODE in self.coordinator.picture_settings
        )

    @property
    @override
    def options(self) -> list[str]:
        return list(picture_mode_options(self.coordinator.picture_settings))

    @property
    @override
    def current_option(self) -> str | None:
        mode = self.coordinator.picture_settings.get(PICTURE_MODE)
        if mode is None or mode.value is None:
            return None
        return humanize(mode.value)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        mode = self.coordinator.picture_settings.get(PICTURE_MODE)
        attrs: dict[str, Any] = {"raw_value": mode.value if mode else None}
        attrs.update(picture_attributes(self.coordinator.picture_settings))
        return attrs

    @override
    async def async_select_option(self, option: str) -> None:
        value = picture_mode_options(self.coordinator.picture_settings)[option]
        await self.coordinator.async_set_picture_mode(value)


class BraviaTVPowerSavingSelect(BraviaTVEntity, SelectEntity):
    """Power saving mode (system/getPowerSavingMode), including picture off."""

    _attr_translation_key = "power_saving_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = list(POWER_SAVING_MODES.values())

    def __init__(self, coordinator: BraviaTVCoordinator, unique_id: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, unique_id)
        self._attr_unique_id = f"{unique_id}_power_saving_mode"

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
    def current_option(self) -> str | None:
        mode = self.coordinator.power_saving_mode
        return None if mode is None else POWER_SAVING_MODES.get(mode, mode)

    @override
    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_power_saving_mode(POWER_SAVING_CODES[option])
