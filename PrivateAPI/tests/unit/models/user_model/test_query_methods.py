"""
Unit tests for User model query class methods.

This module tests query methods like find_by_email, find_by_username, etc.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.user import User, UserRole

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserQueryMethods:
    """Tests for user query class methods."""

    async def test_find_by_email_success(
        self,
        sample_user: User,
    ) -> None:
        """
        Test finding user by email.

        Given an existing user
        When searching by email
        Then user should be found
        """
        await sample_user.insert()

        found = await User.find_by_email("test@example.com")

        assert found is not None
        assert found.email == sample_user.email
        assert found.id == sample_user.id

    async def test_find_by_email_case_insensitive(
        self,
        sample_user: User,
    ) -> None:
        """
        Test that email search is case-insensitive.

        Given a user with lowercase email
        When searching with uppercase email
        Then user should be found
        """
        await sample_user.insert()

        found = await User.find_by_email("TEST@EXAMPLE.COM")

        assert found is not None
        assert found.email == sample_user.email

    async def test_find_by_email_not_found(
        self,
    ) -> None:
        """
        Test finding non-existent email.

        Given no matching user
        When searching by email
        Then None should be returned
        """
        found = await User.find_by_email("nonexistent@example.com")

        assert found is None

    async def test_find_by_username_success(
        self,
        sample_user: User,
    ) -> None:
        """
        Test finding user by username.

        Given an existing user
        When searching by username
        Then user should be found
        """
        await sample_user.insert()

        found = await User.find_by_username("test_user")

        assert found is not None
        assert found.username == sample_user.username
        assert found.id == sample_user.id

    async def test_find_by_username_not_found(
        self,
    ) -> None:
        """
        Test finding non-existent username.

        Given no matching user
        When searching by username
        Then None should be returned
        """
        found = await User.find_by_username("nonexistent")

        assert found is None

    async def test_find_by_email_or_username_with_email(
        self,
        sample_user: User,
    ) -> None:
        """
        Test finding by email or username using email.

        Given an existing user
        When searching with email
        Then user should be found
        """
        await sample_user.insert()

        found = await User.find_by_email_or_username("test@example.com")

        assert found is not None
        assert found.id == sample_user.id

    async def test_find_by_email_or_username_with_username(
        self,
        sample_user: User,
    ) -> None:
        """
        Test finding by email or username using username.

        Given an existing user
        When searching with username
        Then user should be found
        """
        await sample_user.insert()

        found = await User.find_by_email_or_username("test_user")

        assert found is not None
        assert found.id == sample_user.id

    async def test_find_by_role(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test finding users by role.

        Given users with different roles
        When searching by specific role
        Then only users with that role should be returned
        """
        user1 = User(
            email="user1@example.com",
            username="user1",
            hashed_password=hashed_password,
            role=UserRole.USER,
            created_by=mock_user_id,
        )
        user2 = User(
            email="user2@example.com",
            username="user2",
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

        await user1.insert()
        await user2.insert()
        await admin.insert()

        users = await User.find_by_role(UserRole.USER)

        assert len(users) == 2
        assert all(u.role == UserRole.USER for u in users)

    async def test_email_exists_true(
        self,
        sample_user: User,
    ) -> None:
        """
        Test checking if email exists.

        Given an existing user
        When checking if email exists
        Then True should be returned
        """
        await sample_user.insert()

        exists = await User.email_exists("test@example.com")

        assert exists is True

    async def test_email_exists_false(self) -> None:
        """
        Test checking non-existent email.

        Given no matching user
        When checking if email exists
        Then False should be returned
        """
        exists = await User.email_exists("nonexistent@example.com")

        assert exists is False

    async def test_username_exists_true(
        self,
        sample_user: User,
    ) -> None:
        """
        Test checking if username exists.

        Given an existing user
        When checking if username exists
        Then True should be returned
        """
        await sample_user.insert()

        exists = await User.username_exists("test_user")

        assert exists is True

    async def test_username_exists_false(
        self,
    ) -> None:
        """
        Test checking non-existent username.

        Given no matching user
        When checking if username exists
        Then False should be returned
        """
        exists = await User.username_exists("nonexistent")

        assert exists is False
