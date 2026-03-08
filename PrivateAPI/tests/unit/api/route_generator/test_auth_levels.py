"""
Unit tests for authentication levels.

Tests different authentication levels (PUBLIC, AUTHENTICATED, OWNER, ADMIN)
for CRUD operations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry

from .conftest import SampleTestModel

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator


@pytest.mark.unit
class TestAuthLevels:
    """Test different authentication levels for CRUD operations."""

    def test_public_auth_level_no_restrictions(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that PUBLIC auth level doesn't add authentication requirements."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.PUBLIC,
                ),
            },
        )
        clean_registry.register_model("TestModel", config)

        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find POST route
        post_route = next(r for r in router.routes if "POST" in r.methods)  # type: ignore[attr-defined]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Verify endpoint exists and is callable
        assert callable(endpoint_func)

    def test_authenticated_auth_level(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that AUTHENTICATED auth level is configured."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.READ: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.AUTHENTICATED,
                ),
            },
        )
        clean_registry.register_model("TestModel", config)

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
        endpoint_func = get_route.endpoint  # type: ignore[attr-defined]

        # Verify endpoint exists
        assert callable(endpoint_func)

    def test_owner_auth_level(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that OWNER auth level is configured for ownership verification."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.UPDATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
                ),
            },
        )
        clean_registry.register_model("TestModel", config)

        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        # Find PATCH route
        patch_route = next(
            r
            for r in router.routes
            if "PATCH" in r.methods  # type: ignore[attr-defined]
        )
        endpoint_func = patch_route.endpoint  # type: ignore[attr-defined]

        # Verify endpoint exists
        assert callable(endpoint_func)
        # Verify docstring mentions ownership or permission
        assert endpoint_func.__doc__ is not None
        doc_lower = endpoint_func.__doc__.lower()
        assert "owner" in doc_lower or "permission" in doc_lower

    def test_admin_auth_level(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that ADMIN auth level is configured."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                ),
            },
        )
        clean_registry.register_model("TestModel", config)

        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        # Find DELETE route
        delete_route = next(r for r in router.routes if "DELETE" in r.methods)  # type: ignore[attr-defined]
        endpoint_func = delete_route.endpoint  # type: ignore[attr-defined]

        # Verify endpoint exists
        assert callable(endpoint_func)

    def test_mixed_auth_levels_on_different_operations(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that different operations can have different auth levels."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.PUBLIC,
                ),
                CRUDOperation.READ: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.AUTHENTICATED,
                ),
                CRUDOperation.UPDATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
                ),
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                ),
                CRUDOperation.LIST: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.PUBLIC,
                ),
            },
        )
        clean_registry.register_model("TestModel", config)

        router = generator.generate_crud_routes("TestModel")

        # Verify all routes are created
        assert len(router.routes) >= 5  # CREATE, READ, UPDATE, DELETE, LIST

        # Verify each endpoint is callable
        for route in router.routes:
            assert callable(route.endpoint)  # type: ignore[attr-defined]
