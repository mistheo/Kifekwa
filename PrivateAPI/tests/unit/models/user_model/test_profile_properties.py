"""
Unit tests for User model profile properties.

This module tests computed properties like full_name, display_name, and initials.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.user import User

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
class TestUserProfileProperties:
    """Tests for user profile properties."""

    def test_full_name_with_both_names(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test full_name with both first and last name.

        Given a user with first and last name
        When accessing full_name
        Then both names should be combined
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            first_name="John",
            last_name="Doe",
            created_by=mock_user_id,
        )

        assert user.full_name == "John Doe"

    def test_full_name_with_first_name_only(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test full_name with only first name.

        Given a user with only first name
        When accessing full_name
        Then first name should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            first_name="John",
            created_by=mock_user_id,
        )

        assert user.full_name == "John"

    def test_full_name_with_last_name_only(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test full_name with only last name.

        Given a user with only last name
        When accessing full_name
        Then last name should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            last_name="Doe",
            created_by=mock_user_id,
        )

        assert user.full_name == "Doe"

    def test_full_name_with_no_names(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test full_name with no names set.

        Given a user without first or last name
        When accessing full_name
        Then None should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            created_by=mock_user_id,
        )

        assert user.full_name is None

    def test_display_name_with_full_name(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test display_name with full name set.

        Given a user with full name
        When accessing display_name
        Then full name should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            first_name="John",
            last_name="Doe",
            created_by=mock_user_id,
        )

        assert user.display_name == "John Doe"

    def test_display_name_fallback_to_username(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test display_name falls back to username.

        Given a user without full name
        When accessing display_name
        Then username should be returned
        """
        user = User(
            email="test@example.com",
            username="test_user",
            hashed_password=hashed_password,
            created_by=mock_user_id,
        )

        assert user.display_name == "test_user"

    def test_initials_with_full_name(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test initials with full name.

        Given a user with first and last name
        When accessing initials
        Then first letter of each name should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            first_name="John",
            last_name="Doe",
            created_by=mock_user_id,
        )

        assert user.initials == "JD"

    def test_initials_with_first_name_only(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test initials with only first name.

        Given a user with only first name
        When accessing initials
        Then first two letters should be returned
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            first_name="Alice",
            created_by=mock_user_id,
        )

        assert user.initials == "AL"

    def test_initials_fallback_to_username(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test initials falls back to username.

        Given a user without name
        When accessing initials
        Then first two letters of username should be returned
        """
        user = User(
            email="test@example.com",
            username="bobby",
            hashed_password=hashed_password,
            created_by=mock_user_id,
        )

        assert user.initials == "BO"
