"""
Unit tests for error handling in @crud_model decorator.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry

from .conftest import MockDocument


@pytest.mark.unit
class TestCrudModelErrors:
    """Tests for error handling in @crud_model."""

    def test_duplicate_registration_raises_error(self, registry: ModelRegistry) -> None:
        """Test that registering the same model twice raises ValueError."""

        @crud_model(table_name="users")
        class User(MockDocument):
            """User model."""

        with pytest.raises(ValueError, match="already registered"):

            @crud_model(table_name="users2")
            class User(MockDocument):
                """Duplicate User model."""

    def test_empty_table_name_uses_default(self, registry: ModelRegistry) -> None:
        """Test that empty string table_name falls back to default."""

        @crud_model(table_name="")
        class Product(MockDocument):
            """Product model."""

        config = registry.get_model_config("Product")
        assert config is not None
        # Looking at the decorator code, empty string is falsy, so it should use default
        # The decorator checks: table_name if table_name else f"{cls.__name__.lower()}s"
        # Since "" is falsy, it should default to "products"
        assert config.table_name == "products"

    def test_invalid_auth_type_in_dict(self, registry: ModelRegistry) -> None:
        """Test that invalid auth types in dict are handled."""
        # This tests type safety - should not raise at decoration time
        # but types should be correct

        @crud_model(
            table_name="items",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.READ: AuthLevel.AUTHENTICATED,
            },
        )
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC

    def test_mixed_endpoint_config_types(self, registry: ModelRegistry) -> None:
        """Test mixing bool and EndpointConfig in endpoints dict."""

        @crud_model(
            table_name="mixed",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=50,
                ),
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
                ),
                CRUDOperation.LIST: True,
            },
        )
        class MixedConfig(MockDocument):
            """Mixed config model."""

        config = registry.get_model_config("MixedConfig")
        assert config is not None

        # Bool True should create default endpoint
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        create_ep = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_ep is not None
        assert create_ep.auth_level == AuthLevel.AUTHENTICATED  # Default

        # EndpointConfig should preserve settings
        read_ep = config.get_endpoint_config(CRUDOperation.READ)
        assert read_ep is not None
        assert read_ep.auth_level == AuthLevel.ADMIN
        assert read_ep.rate_limit == 50

        # Bool False should skip endpoint
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)

        # EndpointConfig without rate_limit
        delete_ep = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_ep is not None
        assert delete_ep.auth_level == AuthLevel.OWNER
        assert delete_ep.rate_limit is None
