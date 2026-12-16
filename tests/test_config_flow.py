"""Tests for the Duplicacy config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from custom_components.duplicacy.api import DuplicacyApiClient, DuplicacyConnectionError
from custom_components.duplicacy.config_flow import (
    DuplicacyConfigFlow,
    DuplicacyOptionsFlow,
)
from custom_components.duplicacy.const import (
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_URL,
    DOMAIN,
)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

def test_domain_constant() -> None:
    """Test the domain is correctly defined."""
    assert DOMAIN == "duplicacy"


def test_default_url() -> None:
    """Test the default URL."""
    assert DEFAULT_URL == "http://localhost:9750"


def test_conf_url_constant() -> None:
    """Test the CONF_URL constant."""
    assert CONF_URL == "url"


# ---------------------------------------------------------------------------
# Config flow version
# ---------------------------------------------------------------------------

def test_config_flow_version() -> None:
    """Test config flow version is 1."""
    assert DuplicacyConfigFlow.VERSION == 1


# ---------------------------------------------------------------------------
# DuplicacyConfigFlow.async_step_user
# ---------------------------------------------------------------------------

class TestAsyncStepUser:
    """Tests for the user config flow step."""

    @pytest.mark.asyncio
    async def test_shows_form_when_no_input(self) -> None:
        """Test that form is shown when user_input is None."""
        flow = DuplicacyConfigFlow()

        result = await flow.async_step_user(user_input=None)

        assert result["type"] == "form"
        assert result["step_id"] == "user"
        assert result["errors"] == {}

    @pytest.mark.asyncio
    async def test_creates_entry_on_successful_health_check(self) -> None:
        """Test entry is created when health check succeeds."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://example.com:9750/"}
            )

        assert result["type"] == "create_entry"
        assert result["data"][CONF_URL] == "http://example.com:9750"
        assert "Duplicacy" in result["title"]

    @pytest.mark.asyncio
    async def test_shows_error_on_connection_failure(self) -> None:
        """Test form is re-shown with error when connection fails."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(
            side_effect=DuplicacyConnectionError("unreachable")
        )

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://bad:9750"}
            )

        assert result["type"] == "form"
        assert result["errors"]["base"] == "cannot_connect"

    @pytest.mark.asyncio
    async def test_shows_error_on_unexpected_exception(self) -> None:
        """Test form is re-shown with 'unknown' error on unexpected exception."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(side_effect=RuntimeError("boom"))

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://bad:9750"}
            )

        assert result["type"] == "form"
        assert result["errors"]["base"] == "unknown"

    @pytest.mark.asyncio
    async def test_strips_trailing_slash_from_url(self) -> None:
        """Test URL trailing slash is stripped before unique_id and entry."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        # Track the unique_id that gets set
        captured_uid = []
        original_set_uid = flow.async_set_unique_id
        async def capture_uid(uid):
            captured_uid.append(uid)
            return await original_set_uid(uid)
        flow.async_set_unique_id = capture_uid

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://host:9750/"}
            )

        # unique_id should be the stripped URL
        assert captured_uid[0] == "http://host:9750"
        # Entry data should also have stripped URL
        assert result["data"][CONF_URL] == "http://host:9750"

    @pytest.mark.asyncio
    async def test_entry_title_contains_url(self) -> None:
        """Test the entry title includes the URL."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://myhost:9750"}
            )

        assert result["title"] == "Duplicacy (http://myhost:9750)"

    @pytest.mark.asyncio
    async def test_shows_error_when_health_check_returns_false(self) -> None:
        """Test non-200 health check (False) shows cannot_connect instead of creating entry."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=False)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "http://wrong-service:8123"}
            )

        assert result["type"] == "form"
        assert result["errors"]["base"] == "cannot_connect"

    @pytest.mark.asyncio
    async def test_trims_whitespace_around_url(self) -> None:
        """Test leading/trailing whitespace around URL is trimmed."""
        flow = DuplicacyConfigFlow()
        flow.hass = MagicMock()

        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_user(
                user_input={CONF_URL: "  http://host:9750/  "}
            )

        assert result["type"] == "create_entry"
        assert result["data"][CONF_URL] == "http://host:9750"


class TestAsyncStepReconfigure:
    """Tests for the reconfigure config flow step."""

    def _make_flow(self, current_url="http://old:9750"):
        flow = DuplicacyConfigFlow()
        entry = MagicMock()
        entry.entry_id = "entry_1"
        entry.unique_id = current_url
        entry.data = {CONF_URL: current_url}
        flow.context = {"entry_id": "entry_1"}
        flow.hass = MagicMock()
        flow.hass.config_entries.async_get_entry = MagicMock(return_value=entry)
        flow.hass.config_entries.async_update_entry = MagicMock()
        flow.hass.config_entries.async_reload = AsyncMock()
        return flow, entry

    @pytest.mark.asyncio
    async def test_shows_form_with_current_url(self) -> None:
        """Test reconfigure form is shown when user_input is None."""
        flow, _ = self._make_flow()
        result = await flow.async_step_reconfigure(user_input=None)
        assert result["type"] == "form"
        assert result["step_id"] == "reconfigure"
        assert result["errors"] == {}

    @pytest.mark.asyncio
    async def test_updates_url_and_reloads_on_success(self) -> None:
        """Test reconfigure updates entry data, unique_id, title and reloads."""
        flow, entry = self._make_flow("http://old:9750")
        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_reconfigure(
                user_input={CONF_URL: "http://new:9750/"}
            )

        assert result["type"] == "abort"
        assert result["reason"] == "reconfigure_successful"
        flow.hass.config_entries.async_update_entry.assert_called_once_with(
            entry,
            unique_id="http://new:9750",
            title="Duplicacy (http://new:9750)",
            data={CONF_URL: "http://new:9750"},
        )
        flow.hass.config_entries.async_reload.assert_awaited_once_with("entry_1")

    @pytest.mark.asyncio
    async def test_reconfigure_same_url_skips_unique_id_conflict(self) -> None:
        """Test re-submitting the same URL succeeds without unique_id conflict."""
        flow, _ = self._make_flow("http://same:9750")
        flow.async_set_unique_id = AsyncMock()
        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=True)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_reconfigure(
                user_input={CONF_URL: "http://same:9750"}
            )

        assert result["type"] == "abort"
        assert result["reason"] == "reconfigure_successful"
        flow.async_set_unique_id.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_reconfigure_shows_error_on_unhealthy_target(self) -> None:
        """Test reconfigure shows error when new URL fails health check."""
        flow, _ = self._make_flow("http://old:9750")
        mock_client = MagicMock()
        mock_client.check_health = AsyncMock(return_value=False)

        with patch(
            "custom_components.duplicacy.config_flow.async_get_clientsession",
            return_value=MagicMock(),
        ), patch(
            "custom_components.duplicacy.config_flow.DuplicacyApiClient",
            return_value=mock_client,
        ):
            result = await flow.async_step_reconfigure(
                user_input={CONF_URL: "http://bad:9750"}
            )

        assert result["type"] == "form"
        assert result["step_id"] == "reconfigure"
        assert result["errors"]["base"] == "cannot_connect"


class TestOptionsFlow:
    """Tests for DuplicacyOptionsFlow."""

    def test_get_options_flow_returns_handler(self) -> None:
        """Test async_get_options_flow returns a DuplicacyOptionsFlow."""
        entry = MagicMock()
        entry.options = {}
        handler = DuplicacyConfigFlow.async_get_options_flow(entry)
        assert isinstance(handler, DuplicacyOptionsFlow)

    @pytest.mark.asyncio
    async def test_options_shows_form_with_default(self) -> None:
        """Test options flow shows init form when user_input is None."""
        entry = MagicMock()
        entry.options = {}
        flow = DuplicacyOptionsFlow(entry)

        result = await flow.async_step_init(user_input=None)

        assert result["type"] == "form"
        assert result["step_id"] == "init"
        validated = result["data_schema"]({})
        assert validated[CONF_SCAN_INTERVAL] == DEFAULT_SCAN_INTERVAL

    @pytest.mark.asyncio
    async def test_options_saves_scan_interval(self) -> None:
        """Test options flow creates entry with submitted scan_interval."""
        entry = MagicMock()
        entry.options = {CONF_SCAN_INTERVAL: 60}
        flow = DuplicacyOptionsFlow(entry)

        result = await flow.async_step_init(user_input={CONF_SCAN_INTERVAL: 120})

        assert result["type"] == "create_entry"
        assert result["data"] == {CONF_SCAN_INTERVAL: 120}


# ---------------------------------------------------------------------------
# URL handling (via DuplicacyApiClient)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_url_trailing_slash_stripped_in_client() -> None:
    """Test that trailing slashes are stripped in the API client."""
    async with aiohttp.ClientSession() as session:
        client = DuplicacyApiClient("http://duplicacy:9750/", session)
        assert client._url == "http://duplicacy:9750"


@pytest.mark.asyncio
async def test_connection_error_detection() -> None:
    """Test that unreachable servers are detected."""
    async with aiohttp.ClientSession() as session:
        client = DuplicacyApiClient("http://127.0.0.1:1", session)
        with pytest.raises(DuplicacyConnectionError):
            await client.check_health()
