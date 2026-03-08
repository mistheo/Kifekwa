"""
Unit tests for endpoint configuration in @crud_model decorator.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry

from .conftest import MockDocument


@pytest.mark.unit
class TestCrudModelEndpoints:
    """Tests for endpoint configuration in @crud_model."""

    def test_all_endpoints_enabled_by_default(self, registry: ModelRegistry) -> None:
        """Test that all CRUD endpoints are enabled by default."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None

        for operation in CRUDOperation:
            assert config.is_endpoint_enabled(operation)

    def test_selective_endpoint_enablement_with_bool(self, registry: ModelRegistry) -> None:
        """Test enabling/disabling endpoints with boolean values."""

        @crud_model(
            table_name="logs",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.LIST: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
            },
        )
        class Log(MockDocument):
            """Log model."""

        config = registry.get_model_config("Log")
        assert config is not None

        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_endpoint_config_objects(self, registry: ModelRegistry) -> None:
        """Test using full EndpointConfig objects."""

        @crud_model(
            table_name="api_keys",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=10,
                ),
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=5,
                ),
            },
        )
        class ApiKey(MockDocument):
            """API Key model."""

        config = registry.get_model_config("ApiKey")
        assert config is not None

        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert create_endpoint.enabled is True
        assert create_endpoint.auth_level == AuthLevel.ADMIN
        assert create_endpoint.rate_limit == 10

        delete_endpoint = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_endpoint is not None
        assert delete_endpoint.enabled is True
        assert delete_endpoint.auth_level == AuthLevel.ADMIN
        assert delete_endpoint.rate_limit == 5

    def test_disabled_endpoint_not_in_config(self, registry: ModelRegistry) -> None:
        """Test that disabled endpoints are not added to config."""

        @crud_model(
            table_name="items",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
            },
        )
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None

        # Enabled endpoint should exist
        assert CRUDOperation.CREATE in config.endpoints

        # Disabled endpoints should not be in the endpoints dict
        assert CRUDOperation.UPDATE not in config.endpoints
        assert CRUDOperation.DELETE not in config.endpoints
