"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.registry import ModelConfig

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry

from .conftest import MockArticle, MockUser


@pytest.mark.unit
class TestModelRegistryUpdate:
    """Tests for ModelRegistry update_model method."""

    def test_update_model_success(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test successful model update."""
        registry.register_model("User", sample_config)

        # Create updated config
        updated_config = ModelConfig(model_class=MockUser, table_name="new_users", admin_ui=False)
        registry.update_model("User", updated_config)

        retrieved = registry.get_model_config("User")
        assert retrieved is not None
        assert retrieved.table_name == "new_users"
        assert retrieved.admin_ui is False

    def test_update_model_not_exists(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test updating non-existent model raises KeyError."""
        with pytest.raises(KeyError, match="not registered"):
            registry.update_model("NonExistent", sample_config)

    def test_update_model_class_change(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test updating model with different model class."""
        registry.register_model("User", sample_config)

        # Update with different model class
        updated_config = ModelConfig(model_class=MockArticle, table_name="users")
        registry.update_model("User", updated_config)

        # Old class mapping should be removed
        assert registry.has_model_class(MockUser) is False
        assert registry.has_model_class(MockArticle) is True

        retrieved = registry.get_model_config("User")
        assert retrieved is not None
        assert retrieved.model_class == MockArticle
