"""
Unit tests for PUT and PATCH update endpoints.

This module contains comprehensive tests for the UPDATE endpoints (PUT and PATCH)
with ownership verification and authentication level checks.
"""

from __future__ import annotations

import contextlib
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
    """Test model for UPDATE endpoint testing."""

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
    bio: Annotated[
        str | None,
        Field(
            default=None,
            max_length=250,
            description="User biography",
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
def public_update_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with PUBLIC auth level for UPDATE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.UPDATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def authenticated_update_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with AUTHENTICATED auth level for UPDATE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.UPDATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def owner_update_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with OWNER auth level for UPDATE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.UPDATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.OWNER,
            ),
        },
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def admin_update_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create test model config with ADMIN auth level for UPDATE."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.UPDATE: EndpointConfig(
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
    item.bio = "Original bio"
    item.save = AsyncMock()
    item.model_dump = MagicMock(
        return_value={
            "id": str(item.public_id),
            "email": "test@example.com",
            "username": "testuser",
            "bio": "Updated bio",
        }
    )
    return item


# ==========================================================================
# PUT ENDPOINT TESTS
# ==========================================================================


class TestPutEndpoint:
    """Test PUT endpoint (full update) generation and behavior."""

    def test_put_route_exists(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
    ) -> None:
        """Test that PUT route is generated for UPDATE operation."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        # Check PUT /{item_id} route exists
        put_routes = [
            r
            for r in router.routes
            if "PUT" in r.methods and "{item_id}" in r.path  # type: ignore[attr-defined]
        ]
        assert len(put_routes) == 1

        put_route = put_routes[0]
        assert put_route.path.endswith("/{item_id}")  # type: ignore[attr-defined]
        assert put_route.summary == "Update TestModel (full)"  # type: ignore[attr-defined]

    def test_put_endpoint_has_type_annotations(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
    ) -> None:
        """Test that PUT endpoint has proper type annotations."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        put_routes = [r for r in router.routes if "PUT" in r.methods]  # type: ignore[attr-defined]
        put_route = put_routes[0]
        endpoint_func = put_route.endpoint  # type: ignore[attr-defined]

        assert hasattr(endpoint_func, "__annotations__")
        annotations = endpoint_func.__annotations__

        assert "item_id" in annotations
        assert "data" in annotations
        assert "return" in annotations
        assert annotations["item_id"] is str

    @pytest.mark.asyncio
    async def test_put_endpoint_full_update_logic(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that PUT endpoint performs full update (exclude_unset=False)."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        put_routes = [r for r in router.routes if "PUT" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = put_routes[0].endpoint  # type: ignore[attr-defined]

        # Mock the model_dump to track exclude_unset parameter
        update_data_mock = MagicMock()
        update_data_mock.model_dump = MagicMock(
            return_value={"email": "new@example.com", "username": "newuser"}
        )

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            # We expect potential errors since we're mocking
            with contextlib.suppress(Exception):
                await endpoint_func(str(mock_item.public_id), update_data_mock)

            # Verify model_dump was called with exclude_unset=False (full update)
            update_data_mock.model_dump.assert_called_once()
            call_kwargs = update_data_mock.model_dump.call_args[1]
            assert "exclude_unset" in call_kwargs
            assert call_kwargs["exclude_unset"] is False


# ==========================================================================
# PATCH ENDPOINT TESTS
# ==========================================================================


class TestPatchEndpoint:
    """Test PATCH endpoint (partial update) generation and behavior."""

    def test_patch_route_exists(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
    ) -> None:
        """Test that PATCH route is generated for UPDATE operation."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        # Check PATCH /{item_id} route exists
        patch_routes = [
            r
            for r in router.routes
            if "PATCH" in r.methods and "{item_id}" in r.path  # type: ignore[attr-defined]
        ]
        assert len(patch_routes) == 1

        patch_route = patch_routes[0]
        assert patch_route.path.endswith("/{item_id}")  # type: ignore[attr-defined]
        assert patch_route.summary == "Update TestModel (partial)"  # type: ignore[attr-defined]

    @pytest.mark.asyncio
    async def test_patch_endpoint_partial_update_logic(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that PATCH endpoint performs partial update (exclude_unset=True)."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        # Mock the model_dump to track exclude_unset parameter
        update_data_mock = MagicMock()
        update_data_mock.model_dump = MagicMock(return_value={"bio": "New bio only"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            # We expect potential errors since we're mocking
            with contextlib.suppress(Exception):
                await endpoint_func(str(mock_item.public_id), update_data_mock)

            # Verify model_dump was called with exclude_unset=True (partial update)
            update_data_mock.model_dump.assert_called_once()
            call_kwargs = update_data_mock.model_dump.call_args[1]
            assert "exclude_unset" in call_kwargs
            assert call_kwargs["exclude_unset"] is True


# ==========================================================================
# OWNERSHIP VERIFICATION TESTS
# ==========================================================================


class TestOwnershipVerification:
    """Test ownership verification for UPDATE endpoints."""

    @pytest.mark.asyncio
    async def test_owner_auth_level_allows_owner(
        self,
        generator: RouteGenerator,
        owner_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test OWNER auth level allows the resource owner to update."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Updated"})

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
        ):
            # Should not raise exception
            result = await endpoint_func(str(mock_item.public_id), update_data)
            assert result is not None

    @pytest.mark.asyncio
    async def test_owner_auth_level_denies_non_owner(
        self,
        generator: RouteGenerator,
        owner_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test OWNER auth level denies non-owners."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Updated"})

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
            await endpoint_func(str(mock_item.public_id), update_data)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "permission" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_owner_auth_level_allows_admin(
        self,
        generator: RouteGenerator,
        owner_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_admin: UserContext,
    ) -> None:
        """Test OWNER auth level allows admins even if they're not the owner."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Admin updated"})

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
        ):
            # Should not raise exception - admins can update anything
            result = await endpoint_func(str(mock_item.public_id), update_data)
            assert result is not None

    @pytest.mark.asyncio
    async def test_owner_auth_level_requires_authentication(
        self,
        generator: RouteGenerator,
        owner_update_config: ModelConfig,
        mock_item: MagicMock,
    ) -> None:
        """Test OWNER auth level requires authentication."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Updated"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context", return_value=None
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(mock_item.public_id), update_data)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "authentication" in exc_info.value.detail.lower()


# ==========================================================================
# AUTHENTICATION LEVEL TESTS
# ==========================================================================


class TestAuthenticationLevels:
    """Test different authentication levels for UPDATE endpoints."""

    @pytest.mark.asyncio
    async def test_public_auth_level_allows_anyone(
        self,
        generator: RouteGenerator,
        public_update_config: ModelConfig,
        mock_item: MagicMock,
    ) -> None:
        """Test PUBLIC auth level allows unauthenticated access."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Public update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context", return_value=None
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            # Should not raise exception
            result = await endpoint_func(str(mock_item.public_id), update_data)
            assert result is not None

    @pytest.mark.asyncio
    async def test_authenticated_requires_user(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test AUTHENTICATED auth level requires any authenticated user."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "User update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            # Should not raise exception
            result = await endpoint_func(str(mock_item.public_id), update_data)
            assert result is not None

    @pytest.mark.asyncio
    async def test_authenticated_denies_unauthenticated(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_item: MagicMock,
    ) -> None:
        """Test AUTHENTICATED auth level denies unauthenticated access."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context", return_value=None
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(mock_item.public_id), update_data)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_admin_auth_level_requires_admin(
        self,
        generator: RouteGenerator,
        admin_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_admin: UserContext,
    ) -> None:
        """Test ADMIN auth level requires admin role."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Admin update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_admin,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            # Should not raise exception
            result = await endpoint_func(str(mock_item.public_id), update_data)
            assert result is not None

    @pytest.mark.asyncio
    async def test_admin_auth_level_denies_regular_user(
        self,
        generator: RouteGenerator,
        admin_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test ADMIN auth level denies regular users."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Update"})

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
            await endpoint_func(str(mock_item.public_id), update_data)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "admin" in exc_info.value.detail.lower()


# ==========================================================================
# VALIDATION TESTS
# ==========================================================================


class TestUpdateValidation:
    """Test validation for UPDATE endpoints."""

    @pytest.mark.asyncio
    async def test_invalid_uuid_returns_404(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_user: UserContext,
    ) -> None:
        """Test that invalid UUID format returns 404."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func("invalid-uuid", update_data)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_nonexistent_item_returns_404(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_user: UserContext,
    ) -> None:
        """Test that nonexistent item returns 404."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "Update"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=None),
            pytest.raises(HTTPException) as exc_info,
        ):
            await endpoint_func(str(uuid4()), update_data)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_update_triggers_save(
        self,
        generator: RouteGenerator,
        authenticated_update_config: ModelConfig,
        mock_item: MagicMock,
        mock_user: UserContext,
    ) -> None:
        """Test that update triggers item.save()."""
        router = generator.generate_crud_routes(
            "TestModel",
            operations=[CRUDOperation.UPDATE],
        )

        patch_routes = [r for r in router.routes if "PATCH" in r.methods]  # type: ignore[attr-defined]
        endpoint_func = patch_routes[0].endpoint  # type: ignore[attr-defined]

        update_data = MagicMock()
        update_data.model_dump = MagicMock(return_value={"bio": "New bio"})

        with (
            patch(
                "app.api.generator.route_generator.get_current_user_from_context",
                return_value=mock_user,
            ),
            patch.object(
                TestModel, "find_by_public_id", new_callable=AsyncMock, return_value=mock_item
            ),
        ):
            await endpoint_func(str(mock_item.public_id), update_data)

            # Verify save was called
            mock_item.save.assert_called_once()
