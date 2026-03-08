"""Unit tests for custom permission dependencies."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.context.types import UserContext, UserRole
from app.core.decorators.permission import (
    PermissionCheckerRegistry,
    permission_checker,
)
from app.core.deps import create_custom_permission_verifier


class TestCreateCustomPermissionVerifier:
    """Test suite for create_custom_permission_verifier function."""

    @pytest.fixture(autouse=True)
    def _clear_registry(self) -> None:
        """Clear permission registry before each test."""
        registry = PermissionCheckerRegistry()
        registry.clear()

    def test_factory_raises_when_checker_not_registered(self) -> None:
        """Test that factory raises ValueError when checker is not registered."""

        class FakeModel:
            pass

        with pytest.raises(ValueError, match="not registered"):
            create_custom_permission_verifier(FakeModel, "nonexistent_checker")

    @pytest.mark.asyncio
    async def test_verifier_grants_access_when_checker_returns_true(self) -> None:
        """Test that verifier grants access when permission checker returns True."""

        # Register a permission checker
        @permission_checker("test_checker")
        def test_checker(user: UserContext, resource: Any) -> bool:
            return True

        # Create mock model
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> Any:
                mock = MagicMock()
                mock.id = "123"
                return mock

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "test_checker")

        # Create test user
        user = UserContext(
            id="user1",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Execute verifier
        test_uuid = str(uuid4())
        result = await verifier(test_uuid, user)

        # Should return the item
        assert result is not None
        assert result.id == "123"

    @pytest.mark.asyncio
    async def test_verifier_denies_access_when_checker_returns_false(self) -> None:
        """Test that verifier denies access when permission checker returns False."""

        # Register a permission checker that always denies
        @permission_checker("deny_checker")
        def deny_checker(user: UserContext, resource: Any) -> bool:
            return False

        # Create mock model
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> Any:
                return MagicMock()

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "deny_checker")

        # Create test user
        user = UserContext(
            id="user1",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Execute verifier - should raise 403
        test_uuid = str(uuid4())
        with pytest.raises(HTTPException) as exc_info:
            await verifier(test_uuid, user)

        assert exc_info.value.status_code == 403
        assert "don't have permission" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verifier_raises_404_when_item_not_found(self) -> None:
        """Test that verifier raises 404 when item is not found."""

        # Register a permission checker
        @permission_checker("test_checker")
        def test_checker(user: UserContext, resource: Any) -> bool:
            return True

        # Create mock model that returns None
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> None:
                return None

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "test_checker")

        # Create test user
        user = UserContext(
            id="user1",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Execute verifier - should raise 404
        test_uuid = str(uuid4())
        with pytest.raises(HTTPException) as exc_info:
            await verifier(test_uuid, user)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verifier_raises_404_on_invalid_uuid(self) -> None:
        """Test that verifier raises 404 when UUID is invalid."""

        # Register a permission checker
        @permission_checker("test_checker")
        def test_checker(user: UserContext, resource: Any) -> bool:
            return True

        class MockModel:
            pass

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "test_checker")

        # Create test user
        user = UserContext(
            id="user1",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Execute verifier with invalid UUID - should raise 404
        with pytest.raises(HTTPException) as exc_info:
            await verifier("invalid-uuid", user)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verifier_with_complex_permission_logic(self) -> None:
        """Test verifier with complex permission logic."""

        # Register a complex permission checker
        @permission_checker("team_or_admin")
        def team_or_admin(user: UserContext, resource: Any) -> bool:
            # Admin can access everything
            if user.role == UserRole.ADMIN:
                return True

            # Team members can access
            if hasattr(resource, "team_ids") and user.id in resource.team_ids:
                return True

            return False

        # Create mock model with team
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> Any:
                mock = MagicMock()
                mock.team_ids = ["user2", "user3"]
                return mock

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "team_or_admin")

        test_uuid = str(uuid4())

        # Test 1: Admin user - should have access
        admin_user = UserContext(
            id="admin1",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )
        result = await verifier(test_uuid, admin_user)
        assert result is not None

        # Test 2: Team member - should have access
        team_user = UserContext(
            id="user2",
            email="user2@example.com",
            role=UserRole.USER,
        )
        result = await verifier(test_uuid, team_user)
        assert result is not None

        # Test 3: Non-team member - should be denied
        outsider_user = UserContext(
            id="user999",
            email="outsider@example.com",
            role=UserRole.USER,
        )
        with pytest.raises(HTTPException) as exc_info:
            await verifier(test_uuid, outsider_user)
        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_verifier_handles_checker_exception(self) -> None:
        """Test that verifier handles exceptions in permission checker gracefully."""

        # Register a checker that raises an exception
        @permission_checker("error_checker")
        def error_checker(user: UserContext, resource: Any) -> bool:
            raise RuntimeError("Something went wrong")

        # Create mock model
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> Any:
                return MagicMock()

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "error_checker")

        # Create test user
        user = UserContext(
            id="user1",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Execute verifier - should raise 500
        test_uuid = str(uuid4())
        with pytest.raises(HTTPException) as exc_info:
            await verifier(test_uuid, user)

        assert exc_info.value.status_code == 500
        assert "Error checking permissions" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verifier_checks_ownership(self) -> None:
        """Test verifier with ownership-based permission checker."""

        # Register ownership checker
        @permission_checker("is_owner")
        def is_owner(user: UserContext, resource: Any) -> bool:
            return str(resource.owner_id) == user.id

        # Create mock model
        class MockModel:
            @classmethod
            async def find_by_public_id(cls, public_id: Any) -> Any:
                mock = MagicMock()
                mock.owner_id = "owner123"
                return mock

        # Create verifier
        verifier = create_custom_permission_verifier(MockModel, "is_owner")

        test_uuid = str(uuid4())

        # Test 1: Owner - should have access
        owner_user = UserContext(
            id="owner123",
            email="owner@example.com",
            role=UserRole.USER,
        )
        result = await verifier(test_uuid, owner_user)
        assert result is not None

        # Test 2: Non-owner - should be denied
        other_user = UserContext(
            id="other456",
            email="other@example.com",
            role=UserRole.USER,
        )
        with pytest.raises(HTTPException) as exc_info:
            await verifier(test_uuid, other_user)
        assert exc_info.value.status_code == 403
