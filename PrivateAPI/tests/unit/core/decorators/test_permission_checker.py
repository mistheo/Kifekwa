"""Unit tests for permission checker decorator and registry."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from app.core.context.types import UserContext, UserRole
from app.core.decorators.permission import (
    PermissionCheckerRegistry,
    permission_checker,
)


class TestPermissionCheckerRegistry:
    """Test suite for PermissionCheckerRegistry."""

    @pytest.fixture(autouse=True)
    def _clear_registry(self) -> None:
        """Clear registry before each test."""
        registry = PermissionCheckerRegistry()
        registry.clear()

    def test_singleton_pattern(self) -> None:
        """Test that PermissionCheckerRegistry follows singleton pattern."""
        registry1 = PermissionCheckerRegistry()
        registry2 = PermissionCheckerRegistry()
        assert registry1 is registry2

    def test_register_checker(self) -> None:
        """Test registering a permission checker."""

        def sample_checker(user: UserContext, resource: Any) -> bool:
            return True

        registry = PermissionCheckerRegistry()
        registry.register("sample", sample_checker)

        assert registry.has_checker("sample")
        assert registry.get_checker("sample") is sample_checker

    def test_register_duplicate_checker_raises_error(self) -> None:
        """Test that registering duplicate checker raises ValueError."""

        def checker1(user: UserContext, resource: Any) -> bool:
            return True

        def checker2(user: UserContext, resource: Any) -> bool:
            return False

        registry = PermissionCheckerRegistry()
        registry.register("duplicate", checker1)

        with pytest.raises(ValueError, match="already registered"):
            registry.register("duplicate", checker2)

    def test_register_non_callable_raises_error(self) -> None:
        """Test that registering non-callable raises TypeError."""
        registry = PermissionCheckerRegistry()

        with pytest.raises(TypeError, match="must be callable"):
            registry.register("invalid", "not a function")  # type: ignore[arg-type]

    def test_get_checker_not_found(self) -> None:
        """Test getting a non-existent checker returns None."""
        registry = PermissionCheckerRegistry()
        assert registry.get_checker("nonexistent") is None

    def test_unregister_checker(self) -> None:
        """Test unregistering a permission checker."""

        def sample_checker(user: UserContext, resource: Any) -> bool:
            return True

        registry = PermissionCheckerRegistry()
        registry.register("sample", sample_checker)

        assert registry.has_checker("sample")
        assert registry.unregister("sample") is True
        assert not registry.has_checker("sample")

    def test_unregister_nonexistent_checker(self) -> None:
        """Test unregistering a non-existent checker returns False."""
        registry = PermissionCheckerRegistry()
        assert registry.unregister("nonexistent") is False

    def test_list_checkers(self) -> None:
        """Test listing all registered checkers."""

        def checker1(user: UserContext, resource: Any) -> bool:
            return True

        def checker2(user: UserContext, resource: Any) -> bool:
            return False

        registry = PermissionCheckerRegistry()
        registry.register("checker1", checker1)
        registry.register("checker2", checker2)

        checkers = registry.list_checkers()
        assert len(checkers) == 2
        assert "checker1" in checkers
        assert "checker2" in checkers

    def test_clear_registry(self) -> None:
        """Test clearing all registered checkers."""

        def sample_checker(user: UserContext, resource: Any) -> bool:
            return True

        registry = PermissionCheckerRegistry()
        registry.register("sample", sample_checker)
        assert len(registry.list_checkers()) == 1

        registry.clear()
        assert len(registry.list_checkers()) == 0
        assert not registry.has_checker("sample")

    def test_has_checker(self) -> None:
        """Test checking if a checker is registered."""

        def sample_checker(user: UserContext, resource: Any) -> bool:
            return True

        registry = PermissionCheckerRegistry()
        assert not registry.has_checker("sample")

        registry.register("sample", sample_checker)
        assert registry.has_checker("sample")


class TestPermissionCheckerDecorator:
    """Test suite for @permission_checker decorator."""

    @pytest.fixture(autouse=True)
    def _clear_registry(self) -> None:
        """Clear registry before each test."""
        registry = PermissionCheckerRegistry()
        registry.clear()

    def test_decorator_registers_function(self) -> None:
        """Test that decorator registers function in registry."""

        @permission_checker("test_checker")
        def my_checker(user: UserContext, resource: Any) -> bool:
            return True

        registry = PermissionCheckerRegistry()
        assert registry.has_checker("test_checker")
        assert registry.get_checker("test_checker") is not None

    def test_decorator_preserves_function_behavior(self) -> None:
        """Test that decorated function still works correctly."""

        @permission_checker("behavior_test")
        def is_admin(user: UserContext, resource: Any) -> bool:
            return user.role == UserRole.ADMIN

        admin_user = UserContext(
            id="123",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )
        regular_user = UserContext(
            id="456",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Mock resource
        resource = MagicMock()

        assert is_admin(admin_user, resource) is True
        assert is_admin(regular_user, resource) is False

    def test_decorator_adds_metadata(self) -> None:
        """Test that decorator adds permission checker name metadata."""

        @permission_checker("metadata_test")
        def my_checker(user: UserContext, resource: Any) -> bool:
            return True

        assert hasattr(my_checker, "__permission_checker_name__")
        assert my_checker.__permission_checker_name__ == "metadata_test"  # type: ignore[attr-defined]

    def test_decorator_with_empty_name_raises_error(self) -> None:
        """Test that decorator with empty name raises ValueError."""
        with pytest.raises(ValueError, match="non-empty string"):

            @permission_checker("")
            def my_checker(user: UserContext, resource: Any) -> bool:
                return True

    def test_decorator_with_non_string_name_raises_error(self) -> None:
        """Test that decorator with non-string name raises ValueError."""
        with pytest.raises(ValueError, match="non-empty string"):

            @permission_checker(123)  # type: ignore[arg-type]
            def my_checker(user: UserContext, resource: Any) -> bool:
                return True

    def test_decorator_duplicate_registration_raises_error(self) -> None:
        """Test that decorating with duplicate name raises ValueError."""

        @permission_checker("duplicate")
        def checker1(user: UserContext, resource: Any) -> bool:
            return True

        with pytest.raises(ValueError, match="already registered"):

            @permission_checker("duplicate")
            def checker2(user: UserContext, resource: Any) -> bool:
                return False

    def test_multiple_checkers_registration(self) -> None:
        """Test registering multiple permission checkers."""

        @permission_checker("checker1")
        def is_owner(user: UserContext, resource: Any) -> bool:
            return str(resource.owner_id) == user.id

        @permission_checker("checker2")
        def is_team_member(user: UserContext, resource: Any) -> bool:
            return hasattr(resource, "team_ids") and user.id in resource.team_ids

        @permission_checker("checker3")
        def is_admin(user: UserContext, resource: Any) -> bool:
            return user.role == UserRole.ADMIN

        registry = PermissionCheckerRegistry()
        assert len(registry.list_checkers()) == 3
        assert registry.has_checker("checker1")
        assert registry.has_checker("checker2")
        assert registry.has_checker("checker3")


class TestPermissionCheckerIntegration:
    """Integration tests for permission checker system."""

    @pytest.fixture(autouse=True)
    def _clear_registry(self) -> None:
        """Clear registry before each test."""
        registry = PermissionCheckerRegistry()
        registry.clear()

    def test_complex_permission_logic(self) -> None:
        """Test complex permission logic with multiple conditions."""

        @permission_checker("project_access")
        def can_access_project(user: UserContext, resource: Any) -> bool:
            # Admin can access everything
            if user.role == UserRole.ADMIN:
                return True

            # Owner can access
            if str(resource.owner_id) == user.id:
                return True

            # Team members can access
            if hasattr(resource, "team_ids") and user.id in resource.team_ids:
                return True

            return False

        # Create test users
        admin = UserContext(id="1", email="admin@ex.com", role=UserRole.ADMIN)
        owner = UserContext(id="2", email="owner@ex.com", role=UserRole.USER)
        team_member = UserContext(id="3", email="team@ex.com", role=UserRole.USER)
        outsider = UserContext(id="4", email="outsider@ex.com", role=UserRole.USER)

        # Create mock resource
        resource = MagicMock()
        resource.owner_id = "2"
        resource.team_ids = ["3"]

        # Test different scenarios
        assert can_access_project(admin, resource) is True
        assert can_access_project(owner, resource) is True
        assert can_access_project(team_member, resource) is True
        assert can_access_project(outsider, resource) is False

    def test_retrieve_and_execute_from_registry(self) -> None:
        """Test retrieving and executing checker from registry."""

        @permission_checker("is_active_user")
        def is_active_user(user: UserContext, resource: Any) -> bool:
            return resource.is_active and user.role != UserRole.GUEST

        # Retrieve from registry
        registry = PermissionCheckerRegistry()
        checker = registry.get_checker("is_active_user")
        assert checker is not None

        # Create test data
        user = UserContext(id="1", email="user@ex.com", role=UserRole.USER)
        guest = UserContext(id="2", email="guest@ex.com", role=UserRole.GUEST)

        resource_active = MagicMock()
        resource_active.is_active = True

        resource_inactive = MagicMock()
        resource_inactive.is_active = False

        # Test execution
        assert checker(user, resource_active) is True
        assert checker(user, resource_inactive) is False
        assert checker(guest, resource_active) is False
        assert checker(guest, resource_inactive) is False

    def test_checker_with_resource_attribute_check(self) -> None:
        """Test permission checker that checks resource attributes."""

        @permission_checker("published_or_owner")
        def can_view_article(user: UserContext, resource: Any) -> bool:
            # Public if published
            if hasattr(resource, "is_published") and resource.is_published:
                return True

            # Owner can always view
            if str(resource.owner_id) == user.id:
                return True

            return False

        # Published article - anyone can view
        published = MagicMock()
        published.is_published = True
        published.owner_id = "owner123"

        user1 = UserContext(id="user1", email="u1@ex.com", role=UserRole.USER)
        user2 = UserContext(id="user2", email="u2@ex.com", role=UserRole.USER)

        assert can_view_article(user1, published) is True
        assert can_view_article(user2, published) is True

        # Draft article - only owner can view
        draft = MagicMock()
        draft.is_published = False
        draft.owner_id = "user1"

        assert can_view_article(user1, draft) is True
        assert can_view_article(user2, draft) is False

    def test_registry_persistence_across_imports(self) -> None:
        """Test that registry persists checkers across multiple accesses."""

        @permission_checker("persistent_checker")
        def my_checker(user: UserContext, resource: Any) -> bool:
            return True

        # Access registry from different instances
        registry1 = PermissionCheckerRegistry()
        registry2 = PermissionCheckerRegistry()

        # Both should see the same checker
        assert registry1.has_checker("persistent_checker")
        assert registry2.has_checker("persistent_checker")
        assert registry1.get_checker("persistent_checker") is registry2.get_checker(
            "persistent_checker"
        )
