"""Tests for the Duplicacy diagnostics module."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from custom_components.duplicacy.const import CONF_SCAN_INTERVAL, CONF_URL, DOMAIN
from custom_components.duplicacy.diagnostics import (
    _redact_url,
    async_get_config_entry_diagnostics,
)

from .conftest import MOCK_METRICS_PARSED


class TestRedactUrl:
    """Tests for _redact_url."""

    def test_plain_url_unchanged(self) -> None:
        assert _redact_url("http://localhost:9750") == "http://localhost:9750"

    def test_redacts_username_and_password(self) -> None:
        assert (
            _redact_url("https://admin:secret@backup.example.com:9750/prefix")
            == "https://**REDACTED**@backup.example.com:9750/prefix"
        )

    def test_redacts_username_only_without_port(self) -> None:
        assert (
            _redact_url("https://token@backup.example.com")
            == "https://**REDACTED**@backup.example.com"
        )

    def test_redacts_ipv6_host(self) -> None:
        assert (
            _redact_url("http://user:pass@[::1]:9750")
            == "http://**REDACTED**@[::1]:9750"
        )


class TestAsyncGetConfigEntryDiagnostics:
    """Tests for async_get_config_entry_diagnostics."""

    @pytest.mark.asyncio
    async def test_returns_redacted_diagnostics_with_metrics(self) -> None:
        coordinator = MagicMock()
        coordinator.last_update_success = True
        coordinator.update_interval = timedelta(seconds=30)
        coordinator.data = MOCK_METRICS_PARSED

        hass = MagicMock()
        hass.data = {DOMAIN: {"entry1": coordinator}}

        entry = MagicMock()
        entry.entry_id = "entry1"
        entry.data = {CONF_URL: "http://user:pass@myhost:9750"}
        entry.options = {CONF_SCAN_INTERVAL: 60}

        result = await async_get_config_entry_diagnostics(hass, entry)

        assert result["entry"]["data"][CONF_URL] == "http://**REDACTED**@myhost:9750"
        assert result["entry"]["options"] == {CONF_SCAN_INTERVAL: 60}
        assert result["coordinator"]["last_update_success"] is True
        assert result["coordinator"]["update_interval_seconds"] == 30.0
        assert result["coordinator"]["device_count"] == 1
        assert "documents:b2" in result["metrics"]

    @pytest.mark.asyncio
    async def test_handles_missing_coordinator(self) -> None:
        hass = MagicMock()
        hass.data = {}

        entry = MagicMock()
        entry.entry_id = "entry1"
        entry.data = {CONF_URL: "http://localhost:9750"}
        entry.options = {}

        result = await async_get_config_entry_diagnostics(hass, entry)

        assert result["entry"]["data"][CONF_URL] == "http://localhost:9750"
        assert result["coordinator"]["last_update_success"] is None
        assert result["coordinator"]["update_interval_seconds"] is None
        assert result["coordinator"]["device_count"] == 0
        assert result["metrics"] == {}
