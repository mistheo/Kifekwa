"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

import pytest

from app.core.enums.auth import AuthLevel
from app.core.registry import EndpointConfig


@pytest.mark.unit
class TestEndpointConfig:
    """Tests for EndpointConfig dataclass."""

    def test_endpoint_config_defaults(self) -> None:
        """Test EndpointConfig default values."""
        config = EndpointConfig()
        assert config.enabled is True
        assert config.auth_level == AuthLevel.AUTHENTICATED
        assert config.custom_permission is None
        assert config.rate_limit is None

    def test_endpoint_config_custom_values(self) -> None:
        """Test EndpointConfig with custom values."""

        def custom_permission() -> bool:
            return True

        config = EndpointConfig(
            enabled=False,
            auth_level=AuthLevel.CUSTOM,
            custom_permission=custom_permission,
            rate_limit=100,
        )
        assert config.enabled is False
        assert config.auth_level == AuthLevel.CUSTOM
        assert config.custom_permission == custom_permission
        assert config.rate_limit == 100

    def test_endpoint_config_immutable(self) -> None:
        """Test that EndpointConfig is immutable (frozen)."""
        config = EndpointConfig(enabled=True)
        with pytest.raises(AttributeError):
            config.enabled = False
