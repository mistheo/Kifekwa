"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

import pytest

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig

from .conftest import MockUser


@pytest.mark.unit
class TestModelConfig:
    """Tests for ModelConfig dataclass."""

    def test_model_config_minimal(self) -> None:
        """Test ModelConfig with minimal required fields."""
        config = ModelConfig(model_class=MockUser, table_name="users")
        assert config.model_class == MockUser
        assert config.table_name == "users"
        assert config.endpoints == {}
        assert config.soft_delete is True
        assert config.admin_ui is False
        assert config.searchable_fields == []
        assert config.filterable_fields == []
        assert config.sortable_fields == []
        assert config.field_visibility is None
        assert config.validators == {}
        assert config.metadata == {}

    def test_model_config_full(self, sample_config: ModelConfig) -> None:
        """Test ModelConfig with all fields populated."""
        assert sample_config.model_class == MockUser
        assert sample_config.table_name == "users"
        assert len(sample_config.endpoints) == 5
        assert sample_config.soft_delete is True
        assert sample_config.admin_ui is True
        assert len(sample_config.searchable_fields) == 2
        assert len(sample_config.filterable_fields) == 2
        assert len(sample_config.sortable_fields) == 2

    def test_is_endpoint_enabled_true(self, sample_config: ModelConfig) -> None:
        """Test is_endpoint_enabled returns True for enabled endpoints."""
        assert sample_config.is_endpoint_enabled(CRUDOperation.CREATE) is True
        assert sample_config.is_endpoint_enabled(CRUDOperation.READ) is True

    def test_is_endpoint_enabled_false(self) -> None:
        """Test is_endpoint_enabled returns False for disabled endpoints."""
        config = ModelConfig(
            model_class=MockUser,
            table_name="users",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=False),
            },
        )
        assert config.is_endpoint_enabled(CRUDOperation.CREATE) is False

    def test_is_endpoint_enabled_not_configured(self) -> None:
        """Test is_endpoint_enabled returns False for non-configured operations."""
        # Create config without any endpoints
        config = ModelConfig(model_class=MockUser, table_name="users")
        assert config.is_endpoint_enabled(CRUDOperation.CREATE) is False

    def test_get_endpoint_config_exists(self, sample_config: ModelConfig) -> None:
        """Test get_endpoint_config returns config for existing endpoint."""
        config = sample_config.get_endpoint_config(CRUDOperation.CREATE)
        assert config is not None
        assert config.auth_level == AuthLevel.PUBLIC

    def test_get_endpoint_config_not_exists(self) -> None:
        """Test get_endpoint_config returns None for non-existent endpoint."""
        # Create config without endpoints
        config = ModelConfig(model_class=MockUser, table_name="users")
        result = config.get_endpoint_config(CRUDOperation.CREATE)
        assert result is None

    def test_get_auth_level_exists(self, sample_config: ModelConfig) -> None:
        """Test get_auth_level returns auth level for existing endpoint."""
        auth_level = sample_config.get_auth_level(CRUDOperation.UPDATE)
        assert auth_level == AuthLevel.OWNER

    def test_get_auth_level_not_exists(self) -> None:
        """Test get_auth_level returns None for non-existent endpoint."""
        config = ModelConfig(model_class=MockUser, table_name="users")
        auth_level = config.get_auth_level(CRUDOperation.CREATE)
        assert auth_level is None

    def test_model_config_immutable(self, sample_config: ModelConfig) -> None:
        """Test that ModelConfig is immutable (frozen)."""
        with pytest.raises(AttributeError):
            sample_config.table_name = "new_users"
