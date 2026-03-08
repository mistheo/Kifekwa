"""
Unit tests for User model role check methods.

This module tests role-related methods like is_admin, is_super_admin, and has_role.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.user import User, UserRole

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
class TestUserRoleChecks:
    """Tests for role check methods."""

    def test_is_admin_for_user_role(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test is_admin returns False for USER role.

        Given a user with USER role
        When calling is_admin
        Then False should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            role=UserRole.USER,
            created_by=mock_user_id,
        )

        assert user.is_admin() is False

    def test_is_admin_for_admin_role(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test is_admin returns True for ADMIN role.

        Given a user with ADMIN role
        When calling is_admin
        Then True should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            role=UserRole.ADMIN,
            created_by=mock_user_id,
        )

        assert user.is_admin() is True

    def test_is_admin_for_super_admin_role(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test is_admin returns True for SUPER_ADMIN role.

        Given a user with SUPER_ADMIN role
        When calling is_admin
        Then True should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            role=UserRole.SUPER_ADMIN,
            created_by=mock_user_id,
        )

        assert user.is_admin() is True

    def test_is_super_admin_true(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test is_super_admin for SUPER_ADMIN role.

        Given a user with SUPER_ADMIN role
        When calling is_super_admin
        Then True should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            role=UserRole.SUPER_ADMIN,
            created_by=mock_user_id,
        )

        assert user.is_super_admin() is True

    def test_is_super_admin_false(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test is_super_admin for non-SUPER_ADMIN roles.

        Given a user with ADMIN or USER role
        When calling is_super_admin
        Then False should be returned
        """
        user_admin = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            role=UserRole.ADMIN,
            created_by=mock_user_id,
        )

        assert user_admin.is_super_admin() is False

    def test_has_role_hierarchy(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test has_role respects role hierarchy.

        Given users with different roles
        When checking role requirements
        Then hierarchy should be respected (USER < ADMIN < SUPER_ADMIN)
        """
        user = User(
            email="user@example.com",
            username="user",
            hashed_password=hashed_password,
            role=UserRole.USER,
            created_by=mock_user_id,
        )
        admin = User(
            email="admin@example.com",
            username="admin",
            hashed_password=hashed_password,
            role=UserRole.ADMIN,
            created_by=mock_user_id,
        )
        super_admin = User(
            email="super@example.com",
            username="super",
            hashed_password=hashed_password,
            role=UserRole.SUPER_ADMIN,
            created_by=mock_user_id,
        )

        # USER can only meet USER requirement
        assert user.has_role(UserRole.USER) is True
        assert user.has_role(UserRole.ADMIN) is False
        assert user.has_role(UserRole.SUPER_ADMIN) is False

        # ADMIN can meet USER and ADMIN requirements
        assert admin.has_role(UserRole.USER) is True
        assert admin.has_role(UserRole.ADMIN) is True
        assert admin.has_role(UserRole.SUPER_ADMIN) is False

        # SUPER_ADMIN can meet all requirements
        assert super_admin.has_role(UserRole.USER) is True
        assert super_admin.has_role(UserRole.ADMIN) is True
        assert super_admin.has_role(UserRole.SUPER_ADMIN) is True
