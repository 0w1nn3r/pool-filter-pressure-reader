"""Client for the pool filter controller's web interface."""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from typing import Any

import aiohttp

TIMEOUT = aiohttp.ClientTimeout(total=10)

# Asking for the connection to be closed stops a kept-alive socket from
# blocking the controller's one-client-at-a-time web server.
HEADERS = {"Connection": "close"}

FALLBACK_MAX_THRESHOLD = 4.0

_ROW = re.compile(
    r"<td>(\d{4}-\d\d-\d\d)</td>\s*<td>(\d\d:\d\d:\d\d)</td>\s*"
    r"<td>([\d.]+)</td>\s*<td>(\d+)</td>\s*<td>(\w*)</td>"
)
_GMT_OFFSET = re.compile(r"Current time:[^<]*\(GMT([+-]\d+)\)")
_INPUT = re.compile(r"<input\b[^>]*>")
_ATTR = re.compile(r"([\w-]+)\s*=\s*['\"]([^'\"]*)['\"]")
_VERSION = re.compile(r"/commit/([0-9a-f]{7,40})")


class PoolFilterError(Exception):
    """The controller could not be reached or gave an unusable answer."""


class PoolFilterRejected(PoolFilterError):
    """The controller answered, but refused the request."""


@dataclass(frozen=True, slots=True)
class Status:
    """One reading of /api."""

    pressure: float
    threshold: float
    duration: int
    pump_off_time: int
    enabled: bool
    active: bool
    pump_off_active: bool
    uptime: int | None
    next_scheduled: datetime | None
    next_scheduled_duration: int | None


@dataclass(frozen=True, slots=True)
class LogEntry:
    """One line of the backflush log."""

    when: datetime
    pressure: float
    duration: int
    type: str


@dataclass(frozen=True, slots=True)
class DeviceSettings:
    """Values found only on the settings page."""

    max_threshold: float
    firmware: str | None


def parse_status(data: dict[str, Any], tz: tzinfo) -> Status:
    """Turn the /api answer into a Status."""
    try:
        next_scheduled = None
        if (epoch := data.get("next_scheduled_backflush")) is not None:
            # The firmware adds its time zone offset before reporting this, so
            # it is local wall-clock time dressed up as a Unix timestamp.
            next_scheduled = datetime.fromtimestamp(epoch, UTC).replace(tzinfo=tz)
        return Status(
            pressure=float(data["pressure"]),
            threshold=float(data["backflush_threshold"]),
            duration=int(data["backflush_duration"]),
            pump_off_time=int(data["pump_off_time"]),
            enabled=bool(data["backflush_enabled"]),
            active=bool(data["backflush_active"]),
            pump_off_active=bool(data["pump_off_active"]),
            # "timestamp" replaces "uptime" until the clock has synced.
            uptime=data.get("uptime", data.get("timestamp")),
            next_scheduled=next_scheduled,
            next_scheduled_duration=data.get("next_scheduled_duration"),
        )
    except (AttributeError, KeyError, TypeError, ValueError) as err:
        raise PoolFilterError(f"Unexpected status from controller: {err!r}") from err


def parse_log(html: str, tz: tzinfo) -> LogEntry | None:
    """Return the newest entry of the log page, which lists newest first."""
    if not (row := _ROW.search(html)):
        return None
    # The page shows every entry in the offset in force now, even entries from
    # the other side of a clock change, so use the page's own offset.
    if offset := _GMT_OFFSET.search(html):
        tz = timezone(timedelta(hours=int(offset[1])))
    return LogEntry(
        when=datetime.fromisoformat(f"{row[1]}T{row[2]}").replace(tzinfo=tz),
        pressure=float(row[3]),
        duration=int(row[4]),
        type=row[5] or "Auto",
    )


def parse_settings(html: str) -> DeviceSettings:
    """Read the usable pressure range and firmware version.

    Readings never go above the last calibration point, so a threshold beyond
    it would never trigger even where the controller accepts it.
    """
    limits: list[float] = []
    calibration: list[float] = []
    for tag in _INPUT.findall(html):
        attrs = dict(_ATTR.findall(tag))
        key = attrs.get("name") or attrs.get("id") or ""
        try:
            value = float(attrs.get("value", ""))
        except ValueError:
            continue
        if key == "sensormax":
            limits.append(value)
        elif not key and attrs.get("max") == "30":
            # Calibration inputs are unnamed; the pressure ones go up to 30 bar.
            calibration.append(value)
    if calibration:
        limits.append(max(calibration))
    version = _VERSION.search(html)
    return DeviceSettings(
        max_threshold=min(limits, default=FALLBACK_MAX_THRESHOLD),
        firmware=version[1] if version else None,
    )


class PoolFilterClient:
    """Talks to the controller, one request at a time."""

    def __init__(self, session: aiohttp.ClientSession, host: str, tz: tzinfo) -> None:
        """Set up the client."""
        self._session = session
        self._tz = tz
        self._lock = asyncio.Lock()
        self.base_url = f"http://{host}"

    async def _request(
        self, method: str, path: str, data: dict[str, str] | None = None
    ) -> str:
        """Send one request. The caller holds the lock."""
        try:
            async with self._session.request(
                method,
                f"{self.base_url}{path}",
                data=data,
                headers=HEADERS,
                timeout=TIMEOUT,
                # Commands answer with a redirect to the large dashboard page.
                allow_redirects=False,
            ) as response:
                text = await response.text(errors="replace")
                status = response.status
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PoolFilterError(
                f"No answer from {self.base_url}: {err or type(err).__name__}"
            ) from err
        if status == 400:
            raise PoolFilterRejected(text.strip())
        if status >= 400:
            raise PoolFilterError(f"{path} answered with HTTP {status}")
        return text

    async def _status(self) -> Status:
        text = await self._request("GET", "/api")
        try:
            data = json.loads(text)
        except ValueError as err:
            raise PoolFilterError("The controller did not answer with JSON") from err
        return parse_status(data, self._tz)

    async def get_status(self) -> Status:
        """Read the current status."""
        async with self._lock:
            return await self._status()

    async def get_last_backflush(self) -> LogEntry | None:
        """Read the newest backflush log entry."""
        async with self._lock:
            return parse_log(await self._request("GET", "/log"), self._tz)

    async def get_settings(self) -> DeviceSettings:
        """Read limits and version from the settings page."""
        async with self._lock:
            return parse_settings(await self._request("GET", "/settings"))

    async def start_backflush(self) -> None:
        """Start a backflush. Never retried, so it cannot run twice."""
        async with self._lock:
            await self._request("POST", "/manualbackflush")

    async def stop_backflush(self) -> None:
        """Stop a running backflush."""
        async with self._lock:
            try:
                await self._request("POST", "/stopbackflush")
            except PoolFilterRejected:
                pass  # It had already finished.

    async def update_config(
        self,
        *,
        threshold: float | None = None,
        duration: int | None = None,
        pump_off_time: int | None = None,
        enabled: bool | None = None,
    ) -> None:
        """Change some settings and keep the others.

        The controller only accepts all four together, so the current values
        are read first, under the same lock, to avoid writing back stale ones.
        """
        async with self._lock:
            now = await self._status()
            new_threshold = now.threshold if threshold is None else threshold
            new_enabled = now.enabled if enabled is None else enabled
            await self._request(
                "POST",
                "/backflush",
                {
                    "threshold": f"{new_threshold:.2f}",
                    "duration": str(now.duration if duration is None else duration),
                    "pumpOffTime": str(
                        now.pump_off_time if pump_off_time is None else pump_off_time
                    ),
                    "enabled": "1" if new_enabled else "0",
                },
            )
