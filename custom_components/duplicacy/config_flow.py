"""Config flow for the Duplicacy Backup Monitor integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DuplicacyApiClient, DuplicacyConnectionError
from .const import (
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_URL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)


def _normalize_url(raw: str) -> str:
    """Trim whitespace and trailing slashes from an exporter URL."""
    return raw.strip().rstrip("/")


class DuplicacyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Duplicacy Backup Monitor."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return DuplicacyOptionsFlow(config_entry)

    async def _async_validate_url(self, url: str) -> str | None:
        """Validate connectivity to the exporter; return an error key or None."""
        try:
            session = async_get_clientsession(self.hass)
            client = DuplicacyApiClient(url, session)
            healthy = await client.check_health()
        except DuplicacyConnectionError:
            return "cannot_connect"
        except Exception:  # noqa: BLE001
            return "unknown"
        if not healthy:
            return "cannot_connect"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = _normalize_url(user_input[CONF_URL])

            await self.async_set_unique_id(url)
            self._abort_if_unique_id_configured()

            error = await self._async_validate_url(url)
            if error is not None:
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title=f"Duplicacy ({url})",
                    data={CONF_URL: url},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_URL, default=DEFAULT_URL): str}
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguring the exporter URL without recreating the entry."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        assert entry is not None
        errors: dict[str, str] = {}
        current_url = entry.data.get(CONF_URL, DEFAULT_URL)

        if user_input is not None:
            url = _normalize_url(user_input[CONF_URL])

            if url != entry.unique_id:
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()

            error = await self._async_validate_url(url)
            if error is not None:
                errors["base"] = error
            else:
                self.hass.config_entries.async_update_entry(
                    entry,
                    unique_id=url,
                    title=f"Duplicacy ({url})",
                    data={**entry.data, CONF_URL: url},
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {vol.Required(CONF_URL, default=current_url): str}
            ),
            errors=errors,
        )


class DuplicacyOptionsFlow(OptionsFlow):
    """Handle options for Duplicacy Backup Monitor."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the integration options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_interval = self._config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=current_interval,
                    ): vol.All(
                        vol.Coerce(int),
                        vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                    ),
                }
            ),
        )
