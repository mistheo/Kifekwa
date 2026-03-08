"""
Unit tests for field configuration in @crud_model decorator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.decorators.model import crud_model

from .conftest import MockDocument

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry


@pytest.mark.unit
class TestCrudModelFields:
    """Tests for field configuration in @crud_model."""

    def test_searchable_fields(self, registry: ModelRegistry) -> None:
        """Test searchable_fields configuration."""

        @crud_model(
            table_name="users",
            searchable_fields=["username", "email", "first_name", "last_name"],
        )
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert config.searchable_fields == ["username", "email", "first_name", "last_name"]

    def test_filterable_fields(self, registry: ModelRegistry) -> None:
        """Test filterable_fields configuration."""

        @crud_model(
            table_name="articles",
            filterable_fields=["status", "category", "published"],
        )
        class Article(MockDocument):
            """Article model."""

        config = registry.get_model_config("Article")
        assert config is not None
        assert config.filterable_fields == ["status", "category", "published"]

    def test_sortable_fields(self, registry: ModelRegistry) -> None:
        """Test sortable_fields configuration."""

        @crud_model(
            table_name="products",
            sortable_fields=["price", "name", "created_at"],
        )
        class Product(MockDocument):
            """Product model."""

        config = registry.get_model_config("Product")
        assert config is not None
        assert config.sortable_fields == ["price", "name", "created_at"]

    def test_empty_field_lists_by_default(self, registry: ModelRegistry) -> None:
        """Test that field lists are empty by default."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert config.searchable_fields == []
        assert config.filterable_fields == []
        assert config.sortable_fields == []

    def test_field_visibility(self, registry: ModelRegistry) -> None:
        """Test field_visibility configuration."""
        visibility_config = {
            "password": {"read": False, "list": False},
            "email": {"list": False},
        }

        @crud_model(table_name="users", field_visibility=visibility_config)
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert config.field_visibility == visibility_config

    def test_validators(self, registry: ModelRegistry) -> None:
        """Test validators configuration."""

        def validate_email(value: str) -> str:
            """Example validator."""
            return value

        def validate_username(value: str) -> str:
            """Example validator."""
            return value

        validators_config = {
            "email": [validate_email],
            "username": [validate_username],
        }

        @crud_model(table_name="users", validators=validators_config)
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert "email" in config.validators
        assert "username" in config.validators
