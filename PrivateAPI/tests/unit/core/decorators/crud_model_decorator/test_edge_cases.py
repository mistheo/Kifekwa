"""
Unit tests for edge cases in @crud_model decorator.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry

from .conftest import MockDocument


@pytest.mark.unit
class TestCrudModelEdgeCases:
    """Tests for edge cases in @crud_model decorator."""

    def test_class_with_no_fields(self, registry: ModelRegistry) -> None:
        """Test decorator on class with no additional fields."""

        @crud_model(table_name="empty")
        class EmptyModel(MockDocument):
            """Empty model with no fields."""

        config = registry.get_model_config("EmptyModel")
        assert config is not None
        assert config.table_name == "empty"

    def test_very_long_table_name(self, registry: ModelRegistry) -> None:
        """Test decorator with very long table name."""
        long_name = "a" * 200

        @crud_model(table_name=long_name)
        class LongName(MockDocument):
            """Model with long name."""

        config = registry.get_model_config("LongName")
        assert config is not None
        assert config.table_name == long_name
        assert len(config.table_name) == 200

    def test_special_characters_in_table_name(self, registry: ModelRegistry) -> None:
        """Test table names with special characters."""

        @crud_model(table_name="user_data_2024")
        class Model1(MockDocument):
            """Model 1."""

        @crud_model(table_name="api-keys")
        class Model2(MockDocument):
            """Model 2."""

        @crud_model(table_name="logs.2024.01")
        class Model3(MockDocument):
            """Model 3."""

        assert registry.get_model_config("Model1").table_name == "user_data_2024"
        assert registry.get_model_config("Model2").table_name == "api-keys"
        assert registry.get_model_config("Model3").table_name == "logs.2024.01"

    def test_all_endpoints_disabled(self, registry: ModelRegistry) -> None:
        """Test model with all endpoints disabled."""

        @crud_model(
            table_name="no_endpoints",
            endpoints={
                CRUDOperation.CREATE: False,
                CRUDOperation.READ: False,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: False,
            },
        )
        class NoEndpoints(MockDocument):
            """Model with no endpoints."""

        config = registry.get_model_config("NoEndpoints")
        assert config is not None

        # All endpoints should be disabled
        for operation in CRUDOperation:
            assert not config.is_endpoint_enabled(operation)

        # Endpoints dict should be empty
        assert len(config.endpoints) == 0

    def test_empty_field_lists(self, registry: ModelRegistry) -> None:
        """Test explicitly passing empty lists for fields."""

        @crud_model(
            table_name="explicit_empty",
            searchable_fields=[],
            filterable_fields=[],
            sortable_fields=[],
        )
        class ExplicitEmpty(MockDocument):
            """Model with explicit empty field lists."""

        config = registry.get_model_config("ExplicitEmpty")
        assert config is not None
        assert config.searchable_fields == []
        assert config.filterable_fields == []
        assert config.sortable_fields == []

    def test_large_metadata_object(self, registry: ModelRegistry) -> None:
        """Test decorator with large metadata object."""
        large_metadata = {f"key_{i}": f"value_{i}" for i in range(100)}
        large_metadata["nested"] = {"deep": {"very": {"deeply": {"nested": "value"}}}}

        @crud_model(table_name="metadata_test", metadata=large_metadata)
        class MetadataTest(MockDocument):
            """Model with large metadata."""

        config = registry.get_model_config("MetadataTest")
        assert config is not None
        assert len(config.metadata) == 101  # 100 keys + nested
        assert config.metadata["key_0"] == "value_0"
        assert config.metadata["nested"]["deep"]["very"]["deeply"]["nested"] == "value"

    def test_auth_and_endpoint_config_precedence(self, registry: ModelRegistry) -> None:
        """Test that EndpointConfig auth_level takes precedence over auth parameter."""

        @crud_model(
            table_name="precedence",
            auth=AuthLevel.PUBLIC,  # Global default
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,  # Should override global
                    rate_limit=5,
                ),
                CRUDOperation.READ: True,  # Should use global PUBLIC
            },
        )
        class Precedence(MockDocument):
            """Precedence test model."""

        config = registry.get_model_config("Precedence")
        assert config is not None

        # EndpointConfig should override
        create_ep = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_ep is not None
        assert create_ep.auth_level == AuthLevel.ADMIN

        # Bool True should use global auth
        read_ep = config.get_endpoint_config(CRUDOperation.READ)
        assert read_ep is not None
        assert read_ep.auth_level == AuthLevel.PUBLIC

    def test_unicode_in_metadata(self, registry: ModelRegistry) -> None:
        """Test unicode characters in metadata."""
        metadata = {
            "description": "用户管理模型",
            "tags": ["認証", "コア", "🔐"],
            "emoji": "🚀✨💾",
        }

        @crud_model(table_name="unicode", metadata=metadata)
        class Unicode(MockDocument):
            """Unicode test model."""

        config = registry.get_model_config("Unicode")
        assert config is not None
        assert config.metadata["description"] == "用户管理模型"
        assert "認証" in config.metadata["tags"]
        assert config.metadata["emoji"] == "🚀✨💾"

    def test_duplicate_fields_in_lists(self, registry: ModelRegistry) -> None:
        """Test behavior with duplicate fields in searchable/filterable lists."""

        @crud_model(
            table_name="duplicates",
            searchable_fields=["name", "email", "name", "email"],
            filterable_fields=["status", "status", "category"],
            sortable_fields=["created_at", "created_at"],
        )
        class Duplicates(MockDocument):
            """Model with duplicate fields."""

        config = registry.get_model_config("Duplicates")
        assert config is not None
        # Should preserve duplicates as-is (no deduplication)
        assert config.searchable_fields == ["name", "email", "name", "email"]
        assert config.filterable_fields == ["status", "status", "category"]
        assert config.sortable_fields == ["created_at", "created_at"]
