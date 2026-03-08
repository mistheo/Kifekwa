"""
Unit tests for auth configuration in @crud_model decorator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation

from .conftest import MockDocument

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry


@pytest.mark.unit
class TestCrudModelAuth:
    """Tests for auth configuration in @crud_model."""

    def test_default_auth_level(self, registry: ModelRegistry) -> None:
        """Test that default auth level is AUTHENTICATED for all endpoints."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None

        # All endpoints should default to AUTHENTICATED
        for operation in CRUDOperation:
            endpoint = config.get_endpoint_config(operation)
            assert endpoint is not None
            assert endpoint.auth_level == AuthLevel.AUTHENTICATED

    def test_single_auth_level_for_all_endpoints(self, registry: ModelRegistry) -> None:
        """Test setting a single auth level for all endpoints."""

        @crud_model(table_name="public_items", auth=AuthLevel.PUBLIC)
        class PublicItem(MockDocument):
            """Public item model."""

        config = registry.get_model_config("PublicItem")
        assert config is not None

        for operation in CRUDOperation:
            endpoint = config.get_endpoint_config(operation)
            assert endpoint is not None
            assert endpoint.auth_level == AuthLevel.PUBLIC

    def test_per_operation_auth_levels(self, registry: ModelRegistry) -> None:
        """Test setting different auth levels per operation."""

        @crud_model(
            table_name="articles",
            auth={
                CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,
                CRUDOperation.READ: AuthLevel.PUBLIC,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                CRUDOperation.LIST: AuthLevel.PUBLIC,
            },
        )
        class Article(MockDocument):
            """Article model."""

        config = registry.get_model_config("Article")
        assert config is not None

        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.OWNER
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.PUBLIC

    def test_partial_auth_dict_uses_default(self, registry: ModelRegistry) -> None:
        """Test that missing operations in auth dict use default."""

        @crud_model(
            table_name="items",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
            },
        )
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None

        # Specified operations
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN

        # Non-specified operations should use default AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.AUTHENTICATED
