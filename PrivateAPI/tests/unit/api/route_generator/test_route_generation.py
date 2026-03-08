"""
Unit tests for RouteGenerator route generation.

Tests the generate_crud_routes() method with various configurations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.crud import CRUDOperation

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestGenerateCrudRoutes:
    """Test the generate_crud_routes() method."""

    def test_generate_routes_for_model(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating CRUD routes for a model."""
        router = generator.generate_crud_routes("TestModel")

        # Check router is created
        assert router is not None
        assert router.prefix == "/testmodels"
        assert "testmodel" in router.tags

        # Check routes are created
        assert len(router.routes) > 0

    def test_generate_routes_with_custom_prefix(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating routes with custom prefix."""
        router = generator.generate_crud_routes(
            "TestModel",
            prefix="/api/test-models",
        )

        assert router.prefix == "/api/test-models"

    def test_generate_routes_with_custom_tags(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating routes with custom tags."""
        router = generator.generate_crud_routes(
            "TestModel",
            tags=["test", "models"],
        )

        assert "test" in router.tags
        assert "models" in router.tags

    def test_generate_routes_specific_operations(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating routes for specific operations only."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE, CRUDOperation.READ],
        )

        # Should have fewer routes (only CREATE and READ)
        assert router is not None
        assert len(router.routes) >= 2

    def test_generate_routes_nonexistent_model(
        self,
        generator: RouteGenerator,
    ) -> None:
        """Test generating routes for non-existent model."""
        with pytest.raises(ValueError, match="not registered"):
            generator.generate_crud_routes("NonExistent")

    def test_generate_routes_without_pagination(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating routes without pagination."""
        router = generator.generate_crud_routes(
            "TestModel",
            include_pagination=False,
        )

        assert router is not None
