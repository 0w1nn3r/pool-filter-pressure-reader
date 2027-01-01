"""Polling for the Pool Filter Backflush integration."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    DeviceSettings,
    LogEntry,
    PoolFilterClient,
    PoolFilterError,
    Status,
)
from .const import ACTIVE_INTERVAL, DOMAIN, IDLE_INTERVAL, LOG_INTERVAL, LOGGER

type PoolFilterConfigEntry = ConfigEntry[PoolFilterCoordinator]


@dataclass(frozen=True, slots=True)
class PoolFilterData:
    """Everything the entities need."""

    status: Status
    last_backflush: LogEntry | None


class PoolFilterCoordinator(DataUpdateCoordinator[PoolFilterData]):
    """Fetches status often and the backflush log only when it may have changed."""

    config_entry: PoolFilterConfigEntry
    settings: DeviceSettings

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PoolFilterConfigEntry,
        client: PoolFilterClient,
    ) -> None:
        """Set up the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=IDLE_INTERVAL,
        )
        self.client = client
        self._log_read_at: datetime | None = None
        self._last_backflush: LogEntry | None = None

    async def _async_setup(self) -> None:
        """Read what does not change while running."""
        try:
            self.settings = await self.client.get_settings()
        except PoolFilterError as err:
            raise UpdateFailed(str(err)) from err

    async def _async_update_data(self) -> PoolFilterData:
        try:
            status = await self.client.get_status()
        except PoolFilterError as err:
            # Something may be logged while the controller is out of reach.
            self._log_read_at = None
            raise UpdateFailed(str(err)) from err

        was_active = self.data is not None and self.data.status.active
        now = dt_util.utcnow()
        if (
            self._log_read_at is None
            or status.active != was_active
            or now - self._log_read_at >= LOG_INTERVAL
        ):
            try:
                self._last_backflush = await self.client.get_last_backflush()
                self._log_read_at = now
            except PoolFilterError as err:
                # Live status still works, so keep the old entry and try again.
                self._log_read_at = None
                LOGGER.debug("Could not read the backflush log: %s", err)

        self.update_interval = ACTIVE_INTERVAL if status.active else IDLE_INTERVAL
        return PoolFilterData(status, self._last_backflush)

    async def async_command(self, command: Awaitable[None]) -> None:
        """Run a command, then show its effect."""
        try:
            await command
        except PoolFilterError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        # The controller acts on a command in its next loop, not at once.
        await asyncio.sleep(0.5)
        await self.async_refresh()
