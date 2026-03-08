"""
Unit tests for individual route generation.

Tests that each CRUD operation route is properly generated.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.crud import CRUDOperation

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestIndividualRoutes:
    """Test individual route generation."""

    def test_create_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test CREATE route is generated."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Check POST route exists - path includes prefix
        assert any(route.path.replace(router.prefix, "") == "/" for route in router.routes)

    def test_read_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test READ route is generated."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.READ],
        )

        # Check GET /{item_id} route exists
        assert any(route.path.replace(router.prefix, "") == "/{item_id}" for route in router.routes)

    def test_update_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test UPDATE route is generated."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        # Check PATCH /{item_id} route exists
        assert any(route.path.replace(router.prefix, "") == "/{item_id}" for route in router.routes)

    def test_delete_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test DELETE route is generated."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        # Check DELETE /{item_id} route exists
        assert any(route.path.replace(router.prefix, "") == "/{item_id}" for route in router.routes)

    def test_list_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test LIST route is generated."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.LIST],
        )

        # Check GET / route exists
        assert any(route.path.replace(router.prefix, "") == "/" for route in router.routes)
