"""Setup screen for the Pool Filter Backflush integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .api import PoolFilterClient, PoolFilterError
from .const import DEFAULT_HOST, DOMAIN


def _clean_host(value: str) -> str:
    """Accept a pasted web address as well as a bare IP."""
    return value.strip().removeprefix("http://").split("/")[0]


class PoolFilterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the controller's address."""

    VERSION = 1

    async def _async_step(
        self, step_id: str, user_input: dict[str, Any] | None, default: str
    ) -> tuple[str | None, ConfigFlowResult | None]:
        """Return a checked host, or the form to show."""
        errors: dict[str, str] = {}
        if user_input is not None:
            default = host = _clean_host(user_input[CONF_HOST])
            client = PoolFilterClient(
                async_get_clientsession(self.hass),
                host,
                dt_util.get_default_time_zone(),
            )
            try:
                await client.get_status()
            except PoolFilterError:
                errors["base"] = "cannot_connect"
            else:
                return host, None
        return None, self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Required(CONF_HOST, default=default): str}),
            errors=errors,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a controller."""
        host, form = await self._async_step("user", user_input, DEFAULT_HOST)
        if form:
            return form
        self._async_abort_entries_match({CONF_HOST: host})
        return self.async_create_entry(title="Pool filter", data={CONF_HOST: host})

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of an existing controller."""
        entry = self._get_reconfigure_entry()
        host, form = await self._async_step(
            "reconfigure", user_input, entry.data[CONF_HOST]
        )
        if form:
            return form
        return self.async_update_reload_and_abort(entry, data={CONF_HOST: host})
