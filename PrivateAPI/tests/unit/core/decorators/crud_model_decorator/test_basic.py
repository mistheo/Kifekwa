"""
Unit tests for basic @crud_model decorator functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.decorators.model import crud_model

from .conftest import MockDocument

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry


@pytest.mark.unit
class TestCrudModelBasic:
    """Tests for basic @crud_model decorator functionality."""

    def test_decorator_returns_class_unchanged(self, registry: ModelRegistry) -> None:
        """Test that decorator returns the original class unchanged."""

        @crud_model(table_name="test_items")
        class TestItem(MockDocument):
            """Test model."""

            name: str

        # Class should be unchanged (not wrapped)
        assert TestItem.__name__ == "TestItem"
        assert issubclass(TestItem, MockDocument)

    def test_decorator_registers_model(self, registry: ModelRegistry) -> None:
        """Test that decorator automatically registers model in registry."""

        @crud_model(table_name="users")
        class User(MockDocument):
            """User model."""

            username: str

        assert registry.has_model("User")
        config = registry.get_model_config("User")
        assert config is not None
        assert config.model_class == User
        assert config.table_name == "users"

    def test_default_table_name(self, registry: ModelRegistry) -> None:
        """Test that table name defaults to lowercase class name + 's'."""

        @crud_model()
        class Article(MockDocument):
            """Article model."""

            title: str

        config = registry.get_model_config("Article")
        assert config is not None
        assert config.table_name == "articles"

    def test_explicit_table_name(self, registry: ModelRegistry) -> None:
        """Test explicit table_name parameter."""

        @crud_model(table_name="custom_table")
        class CustomModel(MockDocument):
            """Custom model."""

        config = registry.get_model_config("CustomModel")
        assert config is not None
        assert config.table_name == "custom_table"

    def test_soft_delete_enabled_by_default(self, registry: ModelRegistry) -> None:
        """Test that soft_delete is True by default."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert config.soft_delete is True

    def test_soft_delete_can_be_disabled(self, registry: ModelRegistry) -> None:
        """Test that soft_delete can be explicitly disabled."""

        @crud_model(table_name="logs", soft_delete=False)
        class Log(MockDocument):
            """Log model."""

        config = registry.get_model_config("Log")
        assert config is not None
        assert config.soft_delete is False

    def test_admin_ui_disabled_by_default(self, registry: ModelRegistry) -> None:
        """Test that admin_ui is False by default."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert config.admin_ui is False

    def test_admin_ui_can_be_enabled(self, registry: ModelRegistry) -> None:
        """Test that admin_ui can be enabled."""

        @crud_model(table_name="users", admin_ui=True)
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert config.admin_ui is True
