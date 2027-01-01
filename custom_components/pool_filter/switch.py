"""Master enable for backflushing."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PoolFilterConfigEntry
from .entity import PoolFilterEntity

PARALLEL_UPDATES = 1

DESCRIPTION = SwitchEntityDescription(
    key="backflush_enabled",
    translation_key="backflush_enabled",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolFilterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switch."""
    async_add_entities([BackflushEnabledSwitch(entry.runtime_data, DESCRIPTION)])


class BackflushEnabledSwitch(PoolFilterEntity, SwitchEntity):
    """Allows or blocks automatic, scheduled and manual backflushes."""

    @property
    def is_on(self) -> bool:
        """Return whether backflushing is allowed."""
        return self.status.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Allow backflushing."""
        await self.coordinator.async_command(
            self.coordinator.client.update_config(enabled=True)
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Block backflushing."""
        await self.coordinator.async_command(
            self.coordinator.client.update_config(enabled=False)
        )
