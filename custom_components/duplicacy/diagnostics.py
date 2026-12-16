"""Diagnostics support for the Duplicacy Backup Monitor integration."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit, urlunsplit

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_URL, DOMAIN
from .coordinator import DuplicacyCoordinator


def _redact_url(url: str) -> str:
    """Strip any embedded userinfo (username:password@) from a URL."""
    parts = urlsplit(url)
    if parts.username is None and parts.password is None:
        return url
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = f"**REDACTED**@{host}"
    if parts.port is not None:
        netloc = f"{netloc}:{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator: DuplicacyCoordinator | None = hass.data.get(DOMAIN, {}).get(
        entry.entry_id
    )

    entry_data = dict(entry.data)
    if CONF_URL in entry_data and isinstance(entry_data[CONF_URL], str):
        entry_data[CONF_URL] = _redact_url(entry_data[CONF_URL])

    metrics: dict[str, dict[str, Any]] = {}
    if coordinator is not None and coordinator.data:
        metrics = {
            f"{snapshot_id}:{storage_target}": dict(values)
            for (snapshot_id, storage_target), values in coordinator.data.items()
        }

    return {
        "entry": {
            "data": entry_data,
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": (
                coordinator.last_update_success if coordinator is not None else None
            ),
            "update_interval_seconds": (
                coordinator.update_interval.total_seconds()
                if coordinator is not None and coordinator.update_interval is not None
                else None
            ),
            "device_count": len(metrics),
        },
        "metrics": metrics,
    }
