"""
Unit tests for @crud_model integration with ModelRegistry.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.registry import ModelRegistry

from .conftest import MockDocument


@pytest.mark.unit
class TestCrudModelRegistry:
    """Tests for @crud_model integration with ModelRegistry."""

    def test_model_registered_by_class_name(self, registry: ModelRegistry) -> None:
        """Test that model is registered using its class name."""

        @crud_model(table_name="products")
        class Product(MockDocument):
            """Product model."""

        assert registry.has_model("Product")
        assert not registry.has_model("product")
        assert not registry.has_model("products")

    def test_model_accessible_by_class(self, registry: ModelRegistry) -> None:
        """Test that model config can be retrieved by class."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config_by_class(Item)
        assert config is not None
        assert config.model_class == Item
        assert config.table_name == "items"

    def test_registry_singleton_behavior(self, registry: ModelRegistry) -> None:
        """Test that ModelRegistry is a singleton."""

        @crud_model(table_name="users")
        class User(MockDocument):
            """User model."""

        # Get another registry instance
        registry2 = ModelRegistry()

        # Should be the same instance
        assert registry is registry2
        assert registry2.has_model("User")

    def test_registry_contains_model_count(self, registry: ModelRegistry) -> None:
        """Test registry __len__ and __contains__ methods."""

        @crud_model(table_name="model1")
        class Model1(MockDocument):
            """Model 1."""

        @crud_model(table_name="model2")
        class Model2(MockDocument):
            """Model 2."""

        @crud_model(table_name="model3")
        class Model3(MockDocument):
            """Model 3."""

        assert len(registry) == 3
        assert "Model1" in registry
        assert "Model2" in registry
        assert "Model3" in registry
        assert "NonExistent" not in registry

    def test_registry_get_all_models(self, registry: ModelRegistry) -> None:
        """Test getting all registered model names."""

        @crud_model(table_name="user")
        class User(MockDocument):
            """User."""

        @crud_model(table_name="article")
        class Article(MockDocument):
            """Article."""

        all_models = registry.get_all_models()
        assert len(all_models) == 2
        assert "User" in all_models
        assert "Article" in all_models

    def test_registry_get_all_configs(self, registry: ModelRegistry) -> None:
        """Test getting all model configurations."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item."""

        @crud_model(table_name="logs")
        class Log(MockDocument):
            """Log."""

        all_configs = registry.get_all_configs()
        assert len(all_configs) == 2
        assert "Item" in all_configs
        assert "Log" in all_configs
        assert all_configs["Item"].table_name == "items"
        assert all_configs["Log"].table_name == "logs"

    def test_model_class_reverse_lookup(self, registry: ModelRegistry) -> None:
        """Test that model classes can be looked up in registry."""

        @crud_model(table_name="products")
        class Product(MockDocument):
            """Product model."""

        assert registry.has_model_class(Product)

        # Non-registered class
        class NotRegistered(MockDocument):
            """Not registered."""

        assert not registry.has_model_class(NotRegistered)
