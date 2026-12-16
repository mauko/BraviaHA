"""Fixtures for Home Assistant tests (need pytest-homeassistant-custom-component)."""

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ from the repo root."""
    yield


@pytest.fixture(autouse=True)
def no_ssdp():
    """Keep the ssdp dependency from opening sockets."""
    from unittest.mock import AsyncMock, MagicMock, patch

    with (
        patch("homeassistant.components.ssdp.async_setup", AsyncMock(return_value=True)),
        patch(
            "homeassistant.components.ssdp.async_register_callback",
            AsyncMock(return_value=MagicMock()),
        ),
    ):
        yield
