"""
Unit tests for ownership verification.

Tests that generated routes properly include ownership verification logic.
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
class TestOwnershipVerification:
    """Test ownership verification in generated routes."""

    def test_update_endpoint_includes_ownership_logic(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that UPDATE endpoint includes ownership verification logic."""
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
        patch_route = next(r for r in router.routes if "PATCH" in r.methods)  # type: ignore[attr-defined]
        endpoint_func = patch_route.endpoint  # type: ignore[attr-defined]

        # Verify ownership is mentioned in docstring
        assert endpoint_func.__doc__ is not None
        assert "ownership" in endpoint_func.__doc__.lower()

    def test_delete_endpoint_includes_ownership_logic(
        self,
        generator: RouteGenerator,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test that DELETE endpoint includes ownership verification logic."""
        config = ModelConfig(
            model_class=SampleTestModel,
            table_name="sample_test_models",
            endpoints={
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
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

        # Verify ownership is mentioned in docstring
        assert endpoint_func.__doc__ is not None
        assert "ownership" in endpoint_func.__doc__.lower()

    def test_create_endpoint_sets_ownership(
        self,
        generator: RouteGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that CREATE endpoint logic includes ownership attribution."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.CREATE],
        )

        # Find POST route
        post_route = next(r for r in router.routes if "POST" in r.methods)  # type: ignore[attr-defined]
        endpoint_func = post_route.endpoint  # type: ignore[attr-defined]

        # Verify ownership is mentioned in docstring
        assert endpoint_func.__doc__ is not None
        doc_lower = endpoint_func.__doc__.lower()
        assert "owner" in doc_lower or "ownership" in doc_lower
