"""Unit tests for FastAPI authentication dependencies.

This module tests the get_current_user and get_required_user dependencies
to ensure they properly handle authenticated and unauthenticated scenarios.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException, status

from app.core.context.types import UserContext, UserRole
from app.core.context.user_context import clear_current_user, set_current_user
from app.core.deps import (
    create_auth_dependency,
    create_ownership_verifier,
    get_current_user,
    get_required_admin,
    get_required_user,
)
from app.core.enums.auth import AuthLevel
from app.core.enums.auth import UserRole as AuthUserRole
from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(autouse=True)
def clear_user_context() -> Generator[None]:
    """Clear user context before and after each test."""
    clear_current_user()
    yield
    clear_current_user()


@pytest.fixture
def sample_user() -> UserContext:
    """Create a sample authenticated user for testing."""
    return UserContext(
        id="507f1f77bcf86cd799439011",
        email="test@example.com",
        role=UserRole.USER,
        username="testuser",
    )


@pytest.fixture
def admin_user() -> UserContext:
    """Create a sample admin user for testing."""
    return UserContext(
        id="507f1f77bcf86cd799439012",
        email="admin@example.com",
        role=UserRole.ADMIN,
        username="adminuser",
    )


@pytest.fixture
def super_admin_user() -> UserContext:
    """Create a sample super admin user for testing."""
    # Use AuthUserRole.SUPER_ADMIN.value as string since context UserRole doesn't have SUPER_ADMIN
    return UserContext(
        id="507f1f77bcf86cd799439013",
        email="superadmin@example.com",
        role=AuthUserRole.SUPER_ADMIN.value,  # type: ignore[arg-type]
        username="superadmin",
    )


class SampleModel(BaseFastForgeDocument):
    """Sample model for ownership verification tests."""

    name: str

    class Settings:
        """Beanie settings."""

        name = "sample_models"


@pytest.fixture
def mock_item() -> MagicMock:
    """Create a mock document item."""
    item = MagicMock(spec=SampleModel)
    item.public_id = uuid4()
    item.owner_id = "507f1f77bcf86cd799439011"
    item.name = "Test Item"
    return item


class TestGetCurrentUser:
    """Tests for get_current_user dependency."""

    def test_returns_none_when_no_user_authenticated(self) -> None:
        """Test that get_current_user returns None when no user is set."""
        # Act
        user = get_current_user()

        # Assert
        assert user is None

    def test_returns_user_when_authenticated(self, sample_user: UserContext) -> None:
        """Test that get_current_user returns the user set in context."""
        # Arrange
        set_current_user(sample_user)

        # Act
        user = get_current_user()

        # Assert
        assert user is not None
        assert user.id == sample_user.id
        assert user.email == sample_user.email
        assert user.role == sample_user.role
        assert user.username == sample_user.username

    def test_returns_admin_user_when_authenticated(self, admin_user: UserContext) -> None:
        """Test that get_current_user works with admin users."""
        # Arrange
        set_current_user(admin_user)

        # Act
        user = get_current_user()

        # Assert
        assert user is not None
        assert user.role == UserRole.ADMIN
        assert user.email == admin_user.email

    def test_returns_none_after_user_cleared(self, sample_user: UserContext) -> None:
        """Test that get_current_user returns None after context is cleared."""
        # Arrange
        set_current_user(sample_user)
        assert get_current_user() is not None

        # Act
        clear_current_user()
        user = get_current_user()

        # Assert
        assert user is None


class TestGetRequiredUser:
    """Tests for get_required_user dependency."""

    def test_raises_401_when_no_user_authenticated(self) -> None:
        """Test that get_required_user raises HTTPException when no user is set."""
        # Arrange
        user = get_current_user()  # Should be None

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            get_required_user(user)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert exc_info.value.detail == "Authentication required"
        assert exc_info.value.headers == {"WWW-Authenticate": "Bearer"}

    def test_returns_user_when_authenticated(self, sample_user: UserContext) -> None:
        """Test that get_required_user returns the user when authenticated."""
        # Arrange
        set_current_user(sample_user)
        user = get_current_user()

        # Act
        required_user = get_required_user(user)

        # Assert
        assert required_user is not None
        assert required_user.id == sample_user.id
        assert required_user.email == sample_user.email
        assert required_user.role == sample_user.role
        assert required_user.username == sample_user.username

    def test_returns_admin_user_when_authenticated(self, admin_user: UserContext) -> None:
        """Test that get_required_user works with admin users."""
        # Arrange
        set_current_user(admin_user)
        user = get_current_user()

        # Act
        required_user = get_required_user(user)

        # Assert
        assert required_user is not None
        assert required_user.role == UserRole.ADMIN
        assert required_user.email == admin_user.email

    def test_raises_401_when_user_explicitly_none(self) -> None:
        """Test that get_required_user raises 401 when explicitly passed None."""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            get_required_user(None)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "Authentication required" in exc_info.value.detail

    def test_different_user_roles(self, sample_user: UserContext) -> None:
        """Test that get_required_user works with different user roles."""
        # Test USER role
        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)
        assert required_user.role == UserRole.USER

        # Test GUEST role
        clear_current_user()
        guest = UserContext(
            id="507f1f77bcf86cd799439013",
            email="guest@example.com",
            role=UserRole.GUEST,
            username="guestuser",
        )
        set_current_user(guest)
        user = get_current_user()
        required_user = get_required_user(user)
        assert required_user.role == UserRole.GUEST


class TestDependencyIntegration:
    """Integration tests for dependency usage patterns."""

    def test_optional_authentication_pattern(self, sample_user: UserContext) -> None:
        """Test the optional authentication pattern using get_current_user."""

        def optional_route(user: UserContext | None = None) -> dict:
            """Simulates a route with optional authentication."""
            if user:
                return {"authenticated": True, "email": user.email}
            return {"authenticated": False}

        # Test without authentication
        user = get_current_user()
        result = optional_route(user)
        assert result["authenticated"] is False

        # Test with authentication
        set_current_user(sample_user)
        user = get_current_user()
        result = optional_route(user)
        assert result["authenticated"] is True
        assert result["email"] == sample_user.email

    def test_required_authentication_pattern(self, sample_user: UserContext) -> None:
        """Test the required authentication pattern using get_required_user."""

        def protected_route(user: UserContext) -> dict:
            """Simulates a protected route requiring authentication."""
            return {"email": user.email, "role": user.role.value}

        # Test without authentication - should raise
        user = get_current_user()
        with pytest.raises(HTTPException) as exc_info:
            get_required_user(user)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

        # Test with authentication - should succeed
        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)
        result = protected_route(required_user)
        assert result["email"] == sample_user.email
        assert result["role"] == "user"


class TestGetRequiredAdmin:
    """Tests for get_required_admin dependency."""

    def test_allows_admin_user(self, admin_user: UserContext) -> None:
        """Test that get_required_admin allows admin users."""
        set_current_user(admin_user)
        user = get_current_user()
        required_user = get_required_user(user)
        result = get_required_admin(required_user)
        assert result == required_user
        assert result.role == UserRole.ADMIN

    def test_allows_super_admin_user(self, super_admin_user: UserContext) -> None:
        """Test that get_required_admin allows super admin users."""
        set_current_user(super_admin_user)
        user = get_current_user()
        required_user = get_required_user(user)
        result = get_required_admin(required_user)
        assert result == required_user
        assert result.role == AuthUserRole.SUPER_ADMIN.value

    def test_denies_regular_user(self, sample_user: UserContext) -> None:
        """Test that get_required_admin denies regular users."""
        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with pytest.raises(HTTPException) as exc_info:
            get_required_admin(required_user)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "admin" in exc_info.value.detail.lower()

    def test_denies_guest_user(self) -> None:
        """Test that get_required_admin denies guest users."""
        guest = UserContext(
            id="507f1f77bcf86cd799439014",
            email="guest@example.com",
            role=UserRole.GUEST,
            username="guestuser",
        )
        set_current_user(guest)
        user = get_current_user()
        required_user = get_required_user(user)

        with pytest.raises(HTTPException) as exc_info:
            get_required_admin(required_user)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


class TestCreateOwnershipVerifier:
    """Tests for create_ownership_verifier factory function."""

    @pytest.mark.asyncio
    async def test_allows_owner(
        self,
        sample_user: UserContext,
        mock_item: MagicMock,
    ) -> None:
        """Test that ownership verifier allows the resource owner."""
        verify_ownership = create_ownership_verifier(SampleModel)

        # Mock owner_id matches current user
        mock_item.owner_id = sample_user.id

        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with patch.object(
            SampleModel,
            "find_by_public_id",
            new_callable=AsyncMock,
            return_value=mock_item,
        ):
            result = await verify_ownership(str(mock_item.public_id), required_user)
            assert result == mock_item

    @pytest.mark.asyncio
    async def test_denies_non_owner(
        self,
        sample_user: UserContext,
        mock_item: MagicMock,
    ) -> None:
        """Test that ownership verifier denies non-owners."""
        verify_ownership = create_ownership_verifier(SampleModel)

        # Mock owner_id is different from current user
        mock_item.owner_id = "different_user_id"

        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with (
            patch.object(
                SampleModel,
                "find_by_public_id",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await verify_ownership(str(mock_item.public_id), required_user)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "permission" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_allows_admin_non_owner(
        self,
        admin_user: UserContext,
        mock_item: MagicMock,
    ) -> None:
        """Test that ownership verifier allows admins even if not owner."""
        verify_ownership = create_ownership_verifier(SampleModel)

        # Mock owner_id is different from admin
        mock_item.owner_id = "different_user_id"

        set_current_user(admin_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with patch.object(
            SampleModel,
            "find_by_public_id",
            new_callable=AsyncMock,
            return_value=mock_item,
        ):
            result = await verify_ownership(str(mock_item.public_id), required_user)
            assert result == mock_item

    @pytest.mark.asyncio
    async def test_raises_404_for_invalid_uuid(
        self,
        sample_user: UserContext,
    ) -> None:
        """Test that ownership verifier raises 404 for invalid UUID."""
        verify_ownership = create_ownership_verifier(SampleModel)

        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with pytest.raises(HTTPException) as exc_info:
            await verify_ownership("invalid-uuid", required_user)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_raises_404_for_nonexistent_item(
        self,
        sample_user: UserContext,
    ) -> None:
        """Test that ownership verifier raises 404 for nonexistent items."""
        verify_ownership = create_ownership_verifier(SampleModel)

        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with (
            patch.object(
                SampleModel,
                "find_by_public_id",
                new_callable=AsyncMock,
                return_value=None,
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await verify_ownership(str(uuid4()), required_user)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_allows_super_admin_non_owner(
        self,
        super_admin_user: UserContext,
        mock_item: MagicMock,
    ) -> None:
        """Test that ownership verifier allows super admins even if not owner."""
        verify_ownership = create_ownership_verifier(SampleModel)

        # Mock owner_id is different from super admin
        mock_item.owner_id = "different_user_id"

        set_current_user(super_admin_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with patch.object(
            SampleModel,
            "find_by_public_id",
            new_callable=AsyncMock,
            return_value=mock_item,
        ):
            result = await verify_ownership(str(mock_item.public_id), required_user)
            assert result == mock_item

    @pytest.mark.asyncio
    async def test_denies_non_owner_when_no_owner_id(
        self,
        sample_user: UserContext,
        mock_item: MagicMock,
    ) -> None:
        """Test that non-admins are denied access to items without owner_id."""
        verify_ownership = create_ownership_verifier(SampleModel)

        # Mock item has no owner
        mock_item.owner_id = None

        set_current_user(sample_user)
        user = get_current_user()
        required_user = get_required_user(user)

        with (
            patch.object(
                SampleModel,
                "find_by_public_id",
                new_callable=AsyncMock,
                return_value=mock_item,
            ),
            pytest.raises(HTTPException) as exc_info,
        ):
            await verify_ownership(str(mock_item.public_id), required_user)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN


class TestCreateAuthDependency:
    """Tests for create_auth_dependency factory function."""

    def test_public_returns_get_current_user(self) -> None:
        """Test that PUBLIC auth level returns get_current_user."""
        dep = create_auth_dependency(AuthLevel.PUBLIC)
        assert dep == get_current_user

    def test_authenticated_returns_get_required_user(self) -> None:
        """Test that AUTHENTICATED auth level returns get_required_user."""
        dep = create_auth_dependency(AuthLevel.AUTHENTICATED)
        assert dep == get_required_user

    def test_owner_returns_get_required_user(self) -> None:
        """Test that OWNER auth level returns get_required_user."""
        # OWNER level requires authentication, ownership checked separately
        dep = create_auth_dependency(AuthLevel.OWNER)
        assert dep == get_required_user

    def test_admin_returns_get_required_admin(self) -> None:
        """Test that ADMIN auth level returns get_required_admin."""
        dep = create_auth_dependency(AuthLevel.ADMIN)
        assert dep == get_required_admin

    def test_custom_returns_get_required_user(self) -> None:
        """Test that CUSTOM auth level returns get_required_user."""
        # CUSTOM level requires authentication, custom logic checked separately
        dep = create_auth_dependency(AuthLevel.CUSTOM)
        assert dep == get_required_user
