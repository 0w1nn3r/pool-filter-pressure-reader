"""Shared base for the integration's entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Status
from .const import DOMAIN
from .coordinator import PoolFilterCoordinator


class PoolFilterEntity(CoordinatorEntity[PoolFilterCoordinator]):
    """An entity on the pool filter device."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PoolFilterCoordinator, description: EntityDescription
    ) -> None:
        """Set up the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Pool filter",
            manufacturer="0w1nn3r",
            model="Pool filter pressure reader (ESP8266)",
            sw_version=coordinator.settings.firmware,
            configuration_url=coordinator.client.base_url,
        )

    @property
    def status(self) -> Status:
        """Return the latest status."""
        return self.coordinator.data.status
