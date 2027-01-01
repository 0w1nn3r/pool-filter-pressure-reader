"""The backflush solenoid."""

from __future__ import annotations

from typing import Any

from homeassistant.components.valve import (
    ValveDeviceClass,
    ValveEntity,
    ValveEntityDescription,
    ValveEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import PoolFilterConfigEntry
from .entity import PoolFilterEntity

PARALLEL_UPDATES = 1

DESCRIPTION = ValveEntityDescription(
    key="backflush",
    translation_key="backflush",
    device_class=ValveDeviceClass.WATER,
    reports_position=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolFilterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the valve."""
    async_add_entities([BackflushValve(entry.runtime_data, DESCRIPTION)])


class BackflushValve(PoolFilterEntity, ValveEntity):
    """Open starts a timed backflush; the controller closes it by itself."""

    _attr_supported_features = ValveEntityFeature.OPEN | ValveEntityFeature.CLOSE

    @property
    def is_closed(self) -> bool:
        """Return whether no backflush is running."""
        return not self.status.active

    async def async_open_valve(self, **kwargs: Any) -> None:
        """Start a backflush of the configured duration."""
        if not self.status.enabled:
            # The controller would accept the request and then ignore it.
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="backflush_disabled"
            )
        await self.coordinator.async_command(self.coordinator.client.start_backflush())

    async def async_close_valve(self, **kwargs: Any) -> None:
        """Stop the backflush early."""
        await self.coordinator.async_command(self.coordinator.client.stop_backflush())
