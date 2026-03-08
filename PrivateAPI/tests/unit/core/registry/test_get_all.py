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
class TestModelRegistryGetAll:
    """Tests for ModelRegistry get_all methods."""

    def test_get_all_models_empty(self, registry: ModelRegistry) -> None:
        """Test get_all_models with empty registry."""
        models = registry.get_all_models()
        assert models == []

    def test_get_all_models_populated(self, registry: ModelRegistry) -> None:
        """Test get_all_models with populated registry."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        article_config = ModelConfig(model_class=MockArticle, table_name="articles")

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)

        models = registry.get_all_models()
        assert len(models) == 2
        assert "User" in models
        assert "Article" in models

    def test_get_all_configs_empty(self, registry: ModelRegistry) -> None:
        """Test get_all_configs with empty registry."""
        configs = registry.get_all_configs()
        assert configs == {}

    def test_get_all_configs_populated(self, registry: ModelRegistry) -> None:
        """Test get_all_configs with populated registry."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        article_config = ModelConfig(model_class=MockArticle, table_name="articles")

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)

        configs = registry.get_all_configs()
        assert len(configs) == 2
        assert "User" in configs
        assert "Article" in configs
        assert configs["User"].table_name == "users"
        assert configs["Article"].table_name == "articles"

    def test_get_all_configs_returns_copy(self, registry: ModelRegistry) -> None:
        """Test that get_all_configs returns a copy, not reference."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        registry.register_model("User", user_config)

        configs1 = registry.get_all_configs()
        configs2 = registry.get_all_configs()

        assert configs1 is not configs2  # Different dict objects
