"""State of the circulation pump's post-flush pause."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PoolFilterConfigEntry
from .entity import PoolFilterEntity

PARALLEL_UPDATES = 0

DESCRIPTION = BinarySensorEntityDescription(
    key="pump_paused", translation_key="pump_paused"
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolFilterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensor."""
    async_add_entities([PumpPausedSensor(entry.runtime_data, DESCRIPTION)])


class PumpPausedSensor(PoolFilterEntity, BinarySensorEntity):
    """On while the controller holds the circulation pump off."""

    @property
    def is_on(self) -> bool:
        """Return whether the pump is being held off."""
        return self.status.pump_off_active
