"""
Unit tests for security aspects of route generation.

Tests that generated routes use safe patterns and avoid security issues
like exec() usage or shared contexts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from app.api.generator import RouteGenerator


@pytest.mark.unit
class TestSecurity:
    """Test security aspects of route generation."""

    def test_no_exec_usage_in_create_endpoint(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint doesn't use exec() - security critical."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find the POST route
        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        assert len(post_routes) == 1

        post_route = post_routes[0]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Critical security check: function should NOT be created via exec()
        # Functions created with exec() have co_filename == "<string>"
        assert endpoint_func.__code__.co_filename != "<string>"

        # Additional check: real Python functions have proper module paths
        assert endpoint_func.__code__.co_filename.endswith(".py")

    def test_endpoint_has_safe_closure_context(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that endpoint uses safe closure pattern instead of namespace injection."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        post_routes = [r for r in router.routes if "POST" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = post_routes[0].endpoint  # type: ignore[attr-defined]

        # Verify it's a nested function (has qualname with '.<locals>.')
        assert ".<locals>." in endpoint_func.__qualname__

        # Verify it originates from _add_create_route method
        assert "_add_create_route" in endpoint_func.__qualname__

    def test_multiple_endpoints_have_isolated_contexts(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that multiple CREATE endpoints don't share contexts (security)."""

        # Register a second model
        class AnotherModel(BaseFastForgeDocument):
            name: str

            class Settings:
                name = "another_models"

        another_config = ModelConfig(
            model_class=AnotherModel,
            table_name="another_models",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=True),
            },
        )
        clean_registry.register_model("AnotherModel", another_config)

        # Generate routes for both models
        router1 = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )
        router2 = generator.generate_crud_routes(
            "AnotherModel",
            operations=[CRUDOperation.CREATE],
        )

        # Get endpoint functions
        endpoint1 = next(r for r in router1.routes if "POST" in r.methods).endpoint  # type: ignore[attr-defined]
        endpoint2 = next(r for r in router2.routes if "POST" in r.methods).endpoint  # type: ignore[attr-defined]

        # Verify they have different type annotations (isolated contexts)
        assert endpoint1.__annotations__["data"] != endpoint2.__annotations__["data"]
        assert endpoint1.__annotations__["return"] != endpoint2.__annotations__["return"]

        # Verify DTOs reference correct models
        assert "TestModel" in endpoint1.__annotations__["data"].__name__
        assert "AnotherModel" in endpoint2.__annotations__["data"].__name__
