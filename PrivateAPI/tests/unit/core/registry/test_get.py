"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.core.registry import ModelConfig, ModelRegistry

from .conftest import MockArticle, MockUser


@pytest.mark.unit
class TestModelRegistryGet:
    """Tests for ModelRegistry get methods."""

    def test_get_model_config_exists(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test retrieving existing model config."""
        registry.register_model("User", sample_config)
        retrieved = registry.get_model_config("User")

        assert retrieved is not None
        assert retrieved.model_class == MockUser
        assert retrieved.table_name == "users"

    def test_get_model_config_not_exists(self, registry: ModelRegistry) -> None:
        """Test retrieving non-existent model returns None."""
        result = registry.get_model_config("NonExistent")
        assert result is None

    def test_get_model_config_by_class_exists(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test retrieving model config by class."""
        registry.register_model("User", sample_config)
        retrieved = registry.get_model_config_by_class(MockUser)

        assert retrieved is not None
        assert retrieved.table_name == "users"

    def test_get_model_config_by_class_not_exists(self, registry: ModelRegistry) -> None:
        """Test retrieving by non-existent class returns None."""
        result = registry.get_model_config_by_class(MockArticle)
        assert result is None
