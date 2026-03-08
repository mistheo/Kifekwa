"""
Integration tests with real models.

Tests route generation with actual application models like User.
"""

from __future__ import annotations

import pytest

from app.api.generator import RouteGenerator
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.user import User


@pytest.mark.unit
class TestIntegration:
    """Integration tests with real models."""

    def test_user_model_routes(self, clean_registry: ModelRegistry) -> None:
        """Test generating routes for User model."""

        # Register User model
        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=True),
                CRUDOperation.READ: EndpointConfig(enabled=True),
                CRUDOperation.LIST: EndpointConfig(enabled=True),
            },
        )
        clean_registry.register_model("User", config)

        # Generate routes
        generator = RouteGenerator()
        router = generator.generate_crud_routes("User")

        assert router is not None
        assert router.prefix == "/users"
        assert len(router.routes) > 0

    def test_multiple_models(
        self,
        clean_registry: ModelRegistry,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating routes for multiple models."""

        # Register another model
        user_config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=True),
                CRUDOperation.READ: EndpointConfig(enabled=True),
            },
        )
        clean_registry.register_model("User", user_config)

        # Generate routes for both models
        generator = RouteGenerator()

        test_router = generator.generate_crud_routes("TestModel")
        user_router = generator.generate_crud_routes("User")

        assert test_router.prefix == "/testmodels"
        assert user_router.prefix == "/users"
        assert test_router is not user_router
