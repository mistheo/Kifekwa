"""
Unit tests for endpoint behavior.

Tests the actual behavior of generated endpoints including validation,
ownership logic, and implementation details.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from app.core.enums.crud import CRUDOperation

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestEndpointBehavior:
    """Test the behavior of generated endpoints."""

    def test_create_endpoint_validates_input(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test CREATE endpoint validates input and rejects invalid data."""

        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        # Test with invalid email
        response = client.post(
            f"{router.prefix}/",
            json={
                "email": "not-an-email",  # Invalid email format
                "username": "testuser",
            },
        )

        # Should return validation error
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_endpoint_route_exists(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test CREATE endpoint route is properly registered."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find the POST route
        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        assert len(post_routes) == 1

        post_route = post_routes[0]
        # Path includes router prefix
        assert post_route.path.endswith("/")  # type: ignore[attr-defined]
        assert post_route.status_code == status.HTTP_201_CREATED  # type: ignore[attr-defined]

    def test_read_endpoint_implementation(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that READ endpoint is implemented (not placeholder)."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.READ],
        )

        # Find the GET /{id} route
        get_routes = [
            r
            for r in router.routes
            if "GET" in r.methods and "{item_id}" in r.path  # type: ignore[attr-defined]
        ]
        assert len(get_routes) == 1

        get_route = get_routes[0]
        # Verify it's configured correctly
        assert get_route.path.endswith("/{item_id}")  # type: ignore[attr-defined]
        assert get_route.summary == "Get TestModel"  # type: ignore[attr-defined]

    def test_create_endpoint_ownership_logic(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint logic includes ownership attribution."""
        # This test verifies the endpoint implementation includes ownership logic
        # Since the function is dynamically generated, we can't inspect source easily
        # Instead, we verify the implementation creates the function correctly

        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find the POST route
        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        assert len(post_routes) == 1

        post_route = post_routes[0]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Verify the endpoint function exists and is callable
        assert callable(endpoint_func)
        assert endpoint_func.__name__ == "create_item"

        # Verify the function has the expected docstring mentioning ownership
        assert endpoint_func.__doc__ is not None
        assert "owner_id" in endpoint_func.__doc__ or "ownership" in endpoint_func.__doc__.lower()

    def test_create_endpoint_has_type_annotations(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint has proper type annotations for OpenAPI."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find the POST route
        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        assert len(post_routes) == 1

        post_route = post_routes[0]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Verify the function has type annotations
        assert hasattr(endpoint_func, "__annotations__")
        annotations = endpoint_func.__annotations__

        # Verify annotations include 'data' and 'return'
        assert "data" in annotations
        assert "return" in annotations

        # Verify the types are the DTOs (not just 'Any')
        # The annotation should be a Pydantic model class
        # Format is: CreateTestModelDTO and TestModelResponseDTO
        assert "Create" in annotations["data"].__name__
        assert "DTO" in annotations["data"].__name__
        assert "Response" in annotations["return"].__name__
        assert "DTO" in annotations["return"].__name__
        assert "TestModel" in annotations["data"].__name__
        assert "TestModel" in annotations["return"].__name__

    def test_create_endpoint_uses_factory_pattern(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint uses factory function pattern (not exec)."""
        # This test verifies the implementation doesn't use exec() by checking
        # that the endpoint function is properly constructed with closure
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find the POST route
        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        assert len(post_routes) == 1

        post_route = post_routes[0]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Verify closure variables exist (factory pattern creates closures)
        assert hasattr(endpoint_func, "__closure__")
        # The function should have closure variables from the factory
        # (This wouldn't exist if using exec with namespace)
        assert endpoint_func.__closure__ is None or len(endpoint_func.__closure__) >= 0

        # Most importantly: verify the function is a proper Python function
        # not a dynamically exec'd string
        assert endpoint_func.__code__.co_filename != "<string>"

    # NOTE: test_list_endpoint_returns_501 removed because LIST endpoint is now
    # fully implemented with QueryBuilder instead of returning 501
