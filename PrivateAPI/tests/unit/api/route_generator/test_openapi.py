"""
Unit tests for OpenAPI metadata.

Tests OpenAPI documentation enrichment for generated routes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi import status

from app.core.enums.crud import CRUDOperation

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestOpenAPIMetadata:
    """Test OpenAPI documentation enrichment."""

    def test_routes_have_tags(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that generated routes have proper OpenAPI tags."""
        router = generator.generate_crud_routes("TestModel")

        # Router should have tags
        assert len(router.tags) > 0
        assert "testmodel" in router.tags

    def test_custom_tags_are_applied(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that custom tags are properly applied to routes."""
        custom_tags = ["test", "models", "api"]
        router = generator.generate_crud_routes("TestModel", tags=custom_tags)

        # All custom tags should be present
        assert all(tag in router.tags for tag in custom_tags)

    def test_create_endpoint_has_summary(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint has OpenAPI summary."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find POST route
        post_route = next(r for r in router.routes if "POST" in r.methods)  # type: ignore[attr-defined]

        # Verify summary exists
        assert hasattr(post_route, "summary")
        assert post_route.summary is not None  # type: ignore[attr-defined]
        assert "TestModel" in post_route.summary  # type: ignore[attr-defined]
        assert "Create" in post_route.summary  # type: ignore[attr-defined]

    def test_create_endpoint_has_description(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint has OpenAPI description."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find POST route
        post_route = next(r for r in router.routes if "POST" in r.methods)  # type: ignore[attr-defined]

        # Verify description exists
        assert hasattr(post_route, "description")
        assert post_route.description is not None  # type: ignore[attr-defined]
        assert "TestModel" in post_route.description  # type: ignore[attr-defined]

    def test_read_endpoint_has_summary(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that READ endpoint has OpenAPI summary."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.READ],
        )

        # Find GET /{id} route
        get_route = next(
            r
            for r in router.routes
            if "GET" in r.methods and "{item_id}" in r.path  # type: ignore[attr-defined]
        )

        # Verify summary exists
        assert hasattr(get_route, "summary")
        assert get_route.summary is not None  # type: ignore[attr-defined]
        assert "Get" in get_route.summary  # type: ignore[attr-defined]

    def test_update_endpoint_has_summary(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that UPDATE endpoints have OpenAPI summaries."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        # Find PATCH route
        patch_route = next(r for r in router.routes if "PATCH" in r.methods)  # type: ignore[attr-defined]

        # Verify summary exists
        assert hasattr(patch_route, "summary")
        assert patch_route.summary is not None  # type: ignore[attr-defined]
        assert "Update" in patch_route.summary  # type: ignore[attr-defined]

    def test_delete_endpoint_has_summary(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that DELETE endpoint has OpenAPI summary."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        # Find DELETE route
        delete_route = next(r for r in router.routes if "DELETE" in r.methods)  # type: ignore[attr-defined]

        # Verify summary exists
        assert hasattr(delete_route, "summary")
        assert delete_route.summary is not None  # type: ignore[attr-defined]
        assert "Delete" in delete_route.summary  # type: ignore[attr-defined]

    def test_list_endpoint_has_summary(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that LIST endpoint has OpenAPI summary."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.LIST],
        )

        # Find GET / route
        list_route = next(
            r
            for r in router.routes
            if "GET" in r.methods and r.path.endswith("/")  # type: ignore[attr-defined]
        )

        # Verify summary exists
        assert hasattr(list_route, "summary")
        assert list_route.summary is not None  # type: ignore[attr-defined]
        assert "List" in list_route.summary  # type: ignore[attr-defined]

    def test_all_endpoints_have_descriptions(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that all CRUD endpoints have OpenAPI descriptions."""
        router = generator.generate_crud_routes("TestModel")

        # Verify all routes have descriptions
        for route in router.routes:
            assert hasattr(route, "description")
            # Description should not be None or empty
            assert route.description  # type: ignore[attr-defined]

    def test_endpoint_response_models_configured(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that endpoints have response_model configured for OpenAPI."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE, CRUDOperation.READ],
        )

        # All routes should have response_model
        for route in router.routes:
            assert hasattr(route, "response_model")
            # Response model should be a Pydantic model
            assert route.response_model is not None  # type: ignore[attr-defined]

    def test_create_endpoint_has_201_status_code(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint uses 201 status code for OpenAPI."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find POST route
        post_route = next(r for r in router.routes if "POST" in r.methods)  # type: ignore[attr-defined]

        # Verify 201 Created status
        assert post_route.status_code == status.HTTP_201_CREATED  # type: ignore[attr-defined]
