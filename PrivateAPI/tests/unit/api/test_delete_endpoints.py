"""
Unit tests for DELETE endpoints.

This module contains comprehensive tests for the DELETE endpoint with
ownership verification, authentication level checks, and soft/hard delete support.
"""

from __future__ import annotations

from typing import Annotated
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException, status
from pydantic import EmailStr, Field

from app.api.generator import RouteGenerator
from app.core.context.types import UserContext
from app.core.context.types import UserRole as ContextUserRole
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.base import BaseFastForgeDocument

# ==========================================================================
# TEST FIXTURES
# ==========================================================================


class TestModel(BaseFastForgeDocument):
    """Test model for DELETE endpoint testing."""

    email: Annotated[
        EmailStr,
        Field(
            description="User email address",
            examples=["test@example.com"],
        ),
    ]
    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=50,
            description="Username",
            examples=["testuser"],
        ),
    ]

    class Settings:
        """Beanie settings."""

        name = "test_models"


@pytest.fixture
def clean_registry() -> ModelRegistry:
    """Provide a clean ModelRegistry for each test."""
    registry = ModelRegistry()
    registry.clear()
    return registry


@pytest.fixture
def soft_delete_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with soft delete enabled."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
        },
        soft_delete=True,
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def hard_delete_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with hard delete (soft delete disabled)."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
        },
        soft_delete=False,
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def public_delete_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with PUBLIC auth level for DELETE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def owner_delete_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with OWNER auth level for DELETE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.OWNER,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def admin_delete_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with ADMIN auth level for DELETE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.ADMIN,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def generator() -> RouteGenerator:
    """Provide a RouteGenerator instance."""
    return RouteGenerator()


@pytest.fixture
def mock_user() -> UserContext:
    """Create a mock regular user."""
    return UserContext(
        id="507f1f77bcf86cd799439011",
        email="user@example.com",
        role=ContextUserRole.USER,
        username="testuser",
    )


@pytest.fixture
def mock_admin() -> UserContext:
    """Create a mock admin user."""
    return UserContext(
        id="507f1f77bcf86cd799439012",
        email="admin@example.com",
        role=ContextUserRole.ADMIN,
        username="adminuser",
    )


@pytest.fixture
def mock_item() -> MagicMock:
    """Create a mock document item."""
    item = MagicMock(spec=TestModel)
    item.public_id = uuid4()
    item.owner_id = "507f1f77bcf86cd799439011"
    item.email = "test@example.com"
    item.username = "testuser"
    item.soft_delete = AsyncMock()
    item.delete = AsyncMock()
    return item


# ==========================================================================
# DELETE ROUTE GENERATION TESTS
# ==========================================================================


class TestDeleteRouteGeneration:
    """Test DELETE route generation."""

    def test_delete_route_exists(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
    ) -> None:
        """Test that DELETE route is generated for DELETE operation."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        # Check DELETE /{item_id} route exists
        delete_routes = [
            r
            for r in router.routes
            if "DELETE" in r.methods and "{item_id}" in r.path  # type: ignore[attr-defined]
        ]
        assert len(delete_routes) == 1

        delete_route = delete_routes[0]
        assert delete_route.path.endswith("/{item_id}")  # type: ignore[attr-defined]
        assert delete_route.summary == "Delete TestModel"  # type: ignore[attr-defined]
        assert delete_route.status_code == status.HTTP_204_NO_CONTENT  # type: ignore[attr-defined]


# ==========================================================================
# SOFT DELETE TESTS
# ==========================================================================


class TestSoftDelete:
    """Test soft delete functionality."""

    @pytest.mark.asyncio
    async def test_soft_delete_is_called_when_enabled(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that soft_delete() is called when soft delete is enabled."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        # Set soft delete enabled
        with (
            patch.object(TestModel, "_soft_delete_enabled", True),
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            await endpoint_func(str(mock_item.public_id))

            # Verify soft_delete was called
            mock_item.soft_delete.assert_called_once()
            # Verify delete was NOT called
            mock_item.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_soft_delete_uses_current_user(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that soft delete uses current user as deleted_by."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch.object(TestModel, "_soft_delete_enabled", True),
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            await endpoint_func(str(mock_item.public_id))

            # Verify soft_delete was called with deleted_by
            mock_item.soft_delete.assert_called_once()
            call_kwargs = mock_item.soft_delete.call_args[1]
            assert "deleted_by" in call_kwargs


# ==========================================================================
# HARD DELETE TESTS
# ==========================================================================


class TestHardDelete:
    """Test hard delete functionality."""

    @pytest.mark.asyncio
    async def test_hard_delete_is_called_when_disabled(
        self,
        generator: RouteGenerator,
        hard_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that delete() is called when soft delete is disabled."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        # Set soft delete disabled
        with (
            patch.object(TestModel, "_soft_delete_enabled", False),
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            await endpoint_func(str(mock_item.public_id))

            # Verify delete was called (hard delete)
            mock_item.delete.assert_called_once()
            # Verify soft_delete was NOT called
            mock_item.soft_delete.assert_not_called()


# ==========================================================================
# OWNERSHIP VERIFICATION TESTS
# ==========================================================================


class TestOwnershipVerification:
    """Test ownership verification for DELETE endpoints."""

    @pytest.mark.asyncio
    async def test_owner_auth_level_allows_owner(
        self,
        generator: RouteGenerator,
        owner_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test OWNER auth level allows the resource owner to delete."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        # Mock owner_id matches current user
        mock_item.owner_id = mock_user.id

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            patch.object(TestModel, "_soft_delete_enabled", False),
        ):
            # Should not raise exception
            await endpoint_func(str(mock_item.public_id))
            mock_item.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_owner_auth_level_denies_non_owner(
        self,
        generator: RouteGenerator,
        owner_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test OWNER auth level denies non-owners."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        # Mock owner_id is different from current user
        mock_item.owner_id = "different_user_id"

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(mock_item.public_id))

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "permission" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_owner_auth_level_allows_admin(
        self,
        generator: RouteGenerator,
        owner_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_admin: UserContext,
    ) -> None:
        """Test OWNER auth level allows admins even if they're not the owner."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        # Mock owner_id is different from admin
        mock_item.owner_id = "different_user_id"

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_admin,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            patch.object(TestModel, "_soft_delete_enabled", False),
        ):
            # Should not raise exception - admins can delete anything
            await endpoint_func(str(mock_item.public_id))
            mock_item.delete.assert_called_once()


# ==========================================================================
# AUTHENTICATION LEVEL TESTS
# ==========================================================================


class TestAuthenticationLevels:
    """Test different authentication levels for DELETE endpoints."""

    @pytest.mark.asyncio
    async def test_public_auth_level_allows_anyone(
        self,
        generator: RouteGenerator,
        public_delete_config: ModelConfig,
        mock_item: MagicMock,
    ) -> None:
        """Test PUBLIC auth level allows unauthenticated access."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context", return_value=None
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            patch.object(TestModel, "_soft_delete_enabled", False),
        ):
            # Should not raise exception
            await endpoint_func(str(mock_item.public_id))
            mock_item.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_authenticated_requires_user(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test AUTHENTICATED auth level requires any authenticated user."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            patch.object(TestModel, "_soft_delete_enabled", False),
        ):
            # Should not raise exception
            await endpoint_func(str(mock_item.public_id))
            mock_item.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_authenticated_denies_unauthenticated(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_item: MagicMock,
    ) -> None:
        """Test AUTHENTICATED auth level denies unauthenticated access."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context", return_value=None
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(mock_item.public_id))

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_admin_auth_level_requires_admin(
        self,
        generator: RouteGenerator,
        admin_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_admin: UserContext,
    ) -> None:
        """Test ADMIN auth level requires admin role."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_admin,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            patch.object(TestModel, "_soft_delete_enabled", False),
        ):
            # Should not raise exception
            await endpoint_func(str(mock_item.public_id))
            mock_item.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_admin_auth_level_denies_regular_user(
        self,
        generator: RouteGenerator,
        admin_delete_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test ADMIN auth level denies regular users."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(mock_item.public_id))

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "admin" in exc_info.value.detail.lower()


# ==========================================================================
# VALIDATION TESTS
# ==========================================================================


class TestDeleteValidation:
    """Test validation for DELETE endpoints."""

    @pytest.mark.asyncio
    async def test_invalid_uuid_returns_404(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_user: UserContext,
    ) -> None:
        """Test that invalid UUID format returns 404."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func("invalid-uuid")

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_nonexistent_item_returns_404(
        self,
        generator: RouteGenerator,
        soft_delete_config: ModelConfig,
        mock_user: UserContext,
    ) -> None:
        """Test that nonexistent item returns 404."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.DELETE],
        )

        delete_routes = [r for r in router.routes if "DELETE" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = delete_routes[0].endpoint  # type: ignore[attr-defined]

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=None),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(uuid4()))

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
