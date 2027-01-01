"""The Pool Filter Backflush integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .api import PoolFilterClient
from .coordinator import PoolFilterConfigEntry, PoolFilterCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.VALVE,
]


async def async_setup_entry(hass: HomeAssistant, entry: PoolFilterConfigEntry) -> bool:
    """Set up the controller."""
    client = PoolFilterClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        dt_util.get_default_time_zone(),
    )
    coordinator = PoolFilterCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PoolFilterConfigEntry) -> bool:
    """Unload the controller."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
