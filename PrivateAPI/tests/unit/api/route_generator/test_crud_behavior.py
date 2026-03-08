"""
Unit tests for complete CRUD behavior.

Tests comprehensive CRUD operations with different configurations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry

from .conftest import SampleTestModel

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator


@pytest.mark.unit
class TestCompleteCRUDBehavior:
    """Comprehensive tests for complete CRUD operations with different auth levels."""

    def test_all_crud_operations_generated(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that all CRUD operations are generated when requested."""
        router = generator.generate_crud_routes("TestModel")

        # Verify all CRUD routes are present
        paths = {route.path.replace(router.prefix, "") for route in router.routes}  # type: ignore[attr-defined]
        methods = {
            method
            for route in router.routes
            for method in route.methods  # type: ignore[attr-defined]
        }

        # Expected paths
        assert "/" in paths  # CREATE (POST) and LIST (GET)
        assert "/{item_id}" in paths  # READ (GET), UPDATE (PUT/PATCH), DELETE

        # Expected methods
        assert "POST" in methods  # CREATE
        assert "GET" in methods  # READ and LIST
        assert "PUT" in methods or "PATCH" in methods  # UPDATE
        assert "DELETE" in methods  # DELETE

    def test_crud_operations_with_different_configs(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test CRUD operations with different endpoint configurations."""
        # Create config with only READ and LIST enabled
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.READ: EndpointConfig(enabled=True),
                CRUDOperation.LIST: EndpointConfig(enabled=True),
                CRUDOperation.CREATE: EndpointConfig(enabled=False),
                CRUDOperation.UPDATE: EndpointConfig(enabled=False),
                CRUDOperation.DELETE: EndpointConfig(enabled=False),
            },
        )
        clean_registry.register_model("TestModel", config)

        router = generator.generate_crud_routes("TestModel")

        # Only GET methods should be present
        methods = {
            method
            for route in router.routes
            for method in route.methods  # type: ignore[attr-defined]
        }
        assert "GET" in methods
        assert "POST" not in methods
        assert "PUT" not in methods
        assert "PATCH" not in methods
        assert "DELETE" not in methods
