"""
Unit tests for user context management.

This module contains comprehensive tests for UserContext dataclass
and context variable management functions.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.core.context.types import UserContext, UserRole
from app.core.context.user_context import (
    clear_current_user,
    get_current_user_from_context,
    set_current_user,
)

# ==========================================================================
# TESTS - UserContext Dataclass
# ==========================================================================


@pytest.mark.unit
class TestUserContext:
    """Tests for UserContext dataclass."""

    def test_user_context_creation(self) -> None:
        """
        Test creating a UserContext instance.

        Given valid user data
        When creating a UserContext
        Then all fields should be set correctly
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="john_doe",
        )

        assert user_ctx.id == "507f1f77bcf86cd799439011"
        assert user_ctx.email == "user@example.com"
        assert user_ctx.role == UserRole.USER
        assert user_ctx.username == "john_doe"

    def test_user_context_without_username(self) -> None:
        """
        Test creating UserContext without username.

        Given user data without username
        When creating a UserContext
        Then username should be None
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        assert user_ctx.id == "507f1f77bcf86cd799439011"
        assert user_ctx.email == "user@example.com"
        assert user_ctx.role == UserRole.USER
        assert user_ctx.username is None

    def test_user_context_is_immutable(self) -> None:
        """
        Test that UserContext is immutable.

        Given a UserContext instance
        When attempting to modify a field
        Then an error should be raised
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        with pytest.raises(FrozenInstanceError):
            user_ctx.email = "newemail@example.com"  # type: ignore[misc]

    def test_is_admin_true_for_admin_role(self) -> None:
        """
        Test is_admin returns True for admin role.

        Given a UserContext with ADMIN role
        When calling is_admin
        Then True should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        assert user_ctx.is_admin() is True

    def test_is_admin_false_for_user_role(self) -> None:
        """
        Test is_admin returns False for user role.

        Given a UserContext with USER role
        When calling is_admin
        Then False should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        assert user_ctx.is_admin() is False

    def test_is_admin_false_for_guest_role(self) -> None:
        """
        Test is_admin returns False for guest role.

        Given a UserContext with GUEST role
        When calling is_admin
        Then False should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        assert user_ctx.is_admin() is False

    def test_is_admin_true_for_super_admin_role(self) -> None:
        """
        Test is_admin returns True for super admin role.

        Given a UserContext with SUPER_ADMIN role
        When calling is_admin
        Then True should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        assert user_ctx.is_admin() is True

    def test_is_guest_true_for_guest_role(self) -> None:
        """
        Test is_guest returns True for guest role.

        Given a UserContext with GUEST role
        When calling is_guest
        Then True should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        assert user_ctx.is_guest() is True

    def test_is_guest_false_for_user_role(self) -> None:
        """
        Test is_guest returns False for user role.

        Given a UserContext with USER role
        When calling is_guest
        Then False should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        assert user_ctx.is_guest() is False

    def test_is_guest_false_for_admin_role(self) -> None:
        """
        Test is_guest returns False for admin role.

        Given a UserContext with ADMIN role
        When calling is_guest
        Then False should be returned
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        assert user_ctx.is_guest() is False


# ==========================================================================
# TESTS - UserRole Enum
# ==========================================================================


@pytest.mark.unit
class TestUserRole:
    """Tests for UserRole enum."""

    def test_user_role_values(self) -> None:
        """
        Test that UserRole enum has correct values.

        Given the UserRole enum
        When accessing the values
        Then they should match expected strings
        """
        assert UserRole.SUPER_ADMIN == "super_admin"
        assert UserRole.ADMIN == "admin"
        assert UserRole.USER == "user"
        assert UserRole.GUEST == "guest"

    def test_user_role_comparison(self) -> None:
        """
        Test that UserRole values can be compared.

        Given UserRole values
        When comparing them
        Then comparisons should work correctly
        """
        assert UserRole.ADMIN == UserRole.ADMIN
        assert UserRole.ADMIN != UserRole.USER
        assert UserRole.USER != UserRole.GUEST


# ==========================================================================
# TESTS - Context Management Functions
# ==========================================================================


@pytest.mark.unit
class TestContextManagement:
    """Tests for context management functions."""

    def test_get_current_user_default_none(self) -> None:
        """
        Test that get_current_user returns None by default.

        Given no user has been set
        When calling get_current_user_from_context
        Then None should be returned
        """
        clear_current_user()  # Ensure clean state
        user = get_current_user_from_context()

        assert user is None

    def test_set_and_get_current_user(self) -> None:
        """
        Test setting and getting current user.

        Given a UserContext
        When setting it as current user
        Then it should be retrievable
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="john_doe",
        )

        set_current_user(user_ctx)
        retrieved = get_current_user_from_context()

        assert retrieved is not None
        assert retrieved.id == user_ctx.id
        assert retrieved.email == user_ctx.email
        assert retrieved.role == user_ctx.role
        assert retrieved.username == user_ctx.username

    def test_set_current_user_to_none(self) -> None:
        """
        Test setting current user to None.

        Given a user is set
        When setting current user to None
        Then get_current_user should return None
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        set_current_user(user_ctx)
        assert get_current_user_from_context() is not None

        set_current_user(None)
        assert get_current_user_from_context() is None

    def test_clear_current_user(self) -> None:
        """
        Test clearing current user.

        Given a user is set
        When calling clear_current_user
        Then get_current_user should return None
        """
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
        )

        set_current_user(user_ctx)
        assert get_current_user_from_context() is not None

        clear_current_user()
        assert get_current_user_from_context() is None

    def test_overwrite_current_user(self) -> None:
        """
        Test overwriting current user.

        Given a user is set
        When setting a different user
        Then the new user should be retrieved
        """
        user1 = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user1@example.com",
            role=UserRole.USER,
        )
        user2 = UserContext(
            id="507f1f77bcf86cd799439012",
            email="user2@example.com",
            role=UserRole.ADMIN,
        )

        set_current_user(user1)
        assert get_current_user_from_context() == user1

        set_current_user(user2)
        retrieved = get_current_user_from_context()

        assert retrieved is not None
        assert retrieved.id == user2.id
        assert retrieved.email == user2.email
        assert retrieved.role == user2.role

    def test_context_isolation(self) -> None:
        """
        Test that context is isolated per call.

        Given multiple set operations
        When getting current user
        Then the latest set value should be returned
        """
        user1 = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user1@example.com",
            role=UserRole.USER,
        )
        user2 = UserContext(
            id="507f1f77bcf86cd799439012",
            email="user2@example.com",
            role=UserRole.ADMIN,
        )

        # First context
        set_current_user(user1)
        assert get_current_user_from_context() == user1

        # Switch context
        set_current_user(user2)
        assert get_current_user_from_context() == user2

        # Clear context
        clear_current_user()
        assert get_current_user_from_context() is None


# ==========================================================================
# INTEGRATION TESTS
# ==========================================================================


@pytest.mark.unit
class TestUserContextIntegration:
    """Integration tests for user context management."""

    def test_full_lifecycle(self) -> None:
        """
        Test full lifecycle of user context.

        This test verifies:
        - Creating UserContext
        - Setting it in context
        - Retrieving it
        - Checking roles
        - Clearing it
        """
        # Create admin user
        admin_ctx = UserContext(
            id="507f1f77bcf86cd799439011",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin_user",
        )

        # Set in context
        set_current_user(admin_ctx)

        # Retrieve and verify
        current = get_current_user_from_context()
        assert current is not None
        assert current.id == admin_ctx.id
        assert current.is_admin() is True
        assert current.is_guest() is False

        # Create and switch to regular user
        user_ctx = UserContext(
            id="507f1f77bcf86cd799439012",
            email="user@example.com",
            role=UserRole.USER,
            username="regular_user",
        )

        set_current_user(user_ctx)
        current = get_current_user_from_context()
        assert current is not None
        assert current.id == user_ctx.id
        assert current.is_admin() is False
        assert current.is_guest() is False

        # Clear context
        clear_current_user()
        assert get_current_user_from_context() is None

    def test_guest_user_workflow(self) -> None:
        """
        Test workflow with guest user.

        This test verifies:
        - Creating guest UserContext
        - Setting and retrieving
        - Role checks for guest
        """
        guest_ctx = UserContext(
            id="507f1f77bcf86cd799439013",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        set_current_user(guest_ctx)
        current = get_current_user_from_context()

        assert current is not None
        assert current.is_guest() is True
        assert current.is_admin() is False
        assert current.username is None  # Guest may not have username

        clear_current_user()
