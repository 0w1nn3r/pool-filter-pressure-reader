"""Adjustable backflush settings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import EntityCategory, UnitOfPressure, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Status
from .const import DOMAIN
from .coordinator import PoolFilterConfigEntry, PoolFilterCoordinator
from .entity import PoolFilterEntity

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class PoolFilterNumberDescription(NumberEntityDescription):
    """Describes a setting."""

    value_fn: Callable[[Status], float]


THRESHOLD = PoolFilterNumberDescription(
    key="threshold",
    translation_key="threshold",
    device_class=NumberDeviceClass.PRESSURE,
    native_unit_of_measurement=UnitOfPressure.BAR,
    native_min_value=0.2,
    native_step=0.05,
    mode=NumberMode.BOX,
    entity_category=EntityCategory.CONFIG,
    value_fn=lambda status: status.threshold,
)
DURATION = PoolFilterNumberDescription(
    key="duration",
    translation_key="duration",
    device_class=NumberDeviceClass.DURATION,
    native_unit_of_measurement=UnitOfTime.SECONDS,
    # The web page takes 3 s, but the controller does not save less than 5 s.
    native_min_value=5,
    native_max_value=300,
    native_step=1,
    mode=NumberMode.BOX,
    entity_category=EntityCategory.CONFIG,
    value_fn=lambda status: status.duration,
)
PUMP_OFF_TIME = PoolFilterNumberDescription(
    key="pump_off_time",
    translation_key="pump_off_time",
    device_class=NumberDeviceClass.DURATION,
    native_unit_of_measurement=UnitOfTime.MINUTES,
    native_min_value=0,
    native_max_value=120,
    native_step=1,
    mode=NumberMode.BOX,
    entity_category=EntityCategory.CONFIG,
    value_fn=lambda status: status.pump_off_time,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolFilterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the settings."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ThresholdNumber(coordinator),
            PoolFilterNumber(coordinator, DURATION),
            PoolFilterNumber(coordinator, PUMP_OFF_TIME),
        ]
    )


class PoolFilterNumber(PoolFilterEntity, NumberEntity):
    """A setting held by the controller, in whole units."""

    entity_description: PoolFilterNumberDescription

    @property
    def native_value(self) -> float:
        """Return the setting."""
        return self.entity_description.value_fn(self.status)

    async def async_set_native_value(self, value: float) -> None:
        """Change the setting."""
        await self.coordinator.async_command(
            self.coordinator.client.update_config(
                **{self.entity_description.key: round(value)}
            )
        )


class ThresholdNumber(PoolFilterNumber):
    """The pressure at which a backflush starts."""

    def __init__(self, coordinator: PoolFilterCoordinator) -> None:
        """Limit the threshold to pressures the sensor can report."""
        super().__init__(coordinator, THRESHOLD)
        self._attr_native_max_value = coordinator.settings.max_threshold

    async def async_set_native_value(self, value: float) -> None:
        """Change the threshold, unless that would start a backflush now."""
        if self.status.enabled and value <= self.status.pressure:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="threshold_too_low",
                translation_placeholders={
                    "threshold": f"{value:.2f}",
                    "pressure": f"{self.status.pressure:.2f}",
                },
            )
        await self.coordinator.async_command(
            self.coordinator.client.update_config(threshold=value)
        )
