"""Readings from the controller."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfPressure, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PoolFilterConfigEntry, PoolFilterData
from .entity import PoolFilterEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PoolFilterSensorDescription(SensorEntityDescription):
    """Describes a sensor and where its value comes from."""

    value_fn: Callable[[PoolFilterData], float | int | datetime | None]
    attributes_fn: Callable[[PoolFilterData], dict[str, Any] | None] = lambda _: None


def _last_backflush_attributes(data: PoolFilterData) -> dict[str, Any] | None:
    if (entry := data.last_backflush) is None:
        return None
    return {
        "trigger": entry.type.lower(),
        "pressure": entry.pressure,
        "duration": entry.duration,
    }


SENSORS = (
    PoolFilterSensorDescription(
        key="pressure",
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPressure.BAR,
        suggested_display_precision=2,
        value_fn=lambda data: data.status.pressure,
    ),
    PoolFilterSensorDescription(
        key="last_backflush",
        translation_key="last_backflush",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.last_backflush and data.last_backflush.when,
        attributes_fn=_last_backflush_attributes,
    ),
    PoolFilterSensorDescription(
        key="next_backflush",
        translation_key="next_backflush",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.status.next_scheduled,
        attributes_fn=lambda data: (
            {"duration": data.status.next_scheduled_duration}
            if data.status.next_scheduled
            else None
        ),
    ),
    PoolFilterSensorDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.status.uptime,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PoolFilterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    async_add_entities(
        PoolFilterSensor(entry.runtime_data, description) for description in SENSORS
    )


class PoolFilterSensor(PoolFilterEntity, SensorEntity):
    """A reading from the controller."""

    entity_description: PoolFilterSensorDescription

    @property
    def native_value(self) -> float | int | datetime | None:
        """Return the reading."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra detail."""
        return self.entity_description.attributes_fn(self.coordinator.data)
