"""
Unit tests for complex @crud_model configurations.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry

from .conftest import MockDocument


@pytest.mark.unit
class TestCrudModelComplex:
    """Tests for complex @crud_model configurations."""

    def test_full_configuration(self, registry: ModelRegistry) -> None:
        """Test decorator with all parameters specified."""

        @crud_model(
            table_name="users",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.READ: AuthLevel.AUTHENTICATED,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                CRUDOperation.LIST: AuthLevel.AUTHENTICATED,
            },
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.PUBLIC,
                    rate_limit=100,
                ),
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=10,
                ),
                CRUDOperation.LIST: True,
            },
            soft_delete=True,
            admin_ui=True,
            searchable_fields=["username", "email"],
            filterable_fields=["role", "is_active"],
            sortable_fields=["created_at", "username"],
            metadata={"version": "2.0"},
        )
        class User(MockDocument):
            """User model with full configuration."""

        config = registry.get_model_config("User")
        assert config is not None

        # Verify all settings
        assert config.table_name == "users"
        assert config.soft_delete is True
        assert config.admin_ui is True
        assert config.searchable_fields == ["username", "email"]
        assert config.filterable_fields == ["role", "is_active"]
        assert config.sortable_fields == ["created_at", "username"]
        assert config.metadata == {"version": "2.0"}

        # Verify endpoints
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert config.is_endpoint_enabled(CRUDOperation.DELETE)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Verify auth levels
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert create_endpoint.rate_limit == 100

    def test_readonly_model(self, registry: ModelRegistry) -> None:
        """Test configuration for a read-only model."""

        @crud_model(
            table_name="audit_logs",
            auth=AuthLevel.ADMIN,
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.LIST: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
            },
            soft_delete=False,
        )
        class AuditLog(MockDocument):
            """Audit log model (read-only)."""

        config = registry.get_model_config("AuditLog")
        assert config is not None
        assert config.soft_delete is False
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_multiple_models_registration(self, registry: ModelRegistry) -> None:
        """Test registering multiple models with different configurations."""

        @crud_model(table_name="users", admin_ui=True)
        class User(MockDocument):
            """User model."""

        @crud_model(table_name="articles", soft_delete=True)
        class Article(MockDocument):
            """Article model."""

        @crud_model(table_name="comments", soft_delete=False)
        class Comment(MockDocument):
            """Comment model."""

        # All models should be registered
        assert registry.has_model("User")
        assert registry.has_model("Article")
        assert registry.has_model("Comment")

        # Verify independent configurations
        user_config = registry.get_model_config("User")
        article_config = registry.get_model_config("Article")
        comment_config = registry.get_model_config("Comment")

        assert user_config is not None
        assert article_config is not None
        assert comment_config is not None

        assert user_config.admin_ui is True
        assert article_config.admin_ui is False
        assert comment_config.soft_delete is False
