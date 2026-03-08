"""
Unit tests for User model field validation.

This module tests all field validation logic for the User model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError

from app.models.user import User, UserRole

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserFieldValidation:
    """Tests for user field validation."""

    async def test_valid_user_creation(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test creating a valid user.

        Given valid user data
        When creating a user
        Then all fields should be set correctly
        """
        user = User(
            email="john@example.com",
            username="john_doe",
            hashed_password=hashed_password,
            created_by=mock_user_id,
        )

        assert user.email == "john@example.com"
        assert user.username == "john_doe"
        assert user.hashed_password == hashed_password
        assert user.role == UserRole.USER
        assert user.email_verified is False

    async def test_preferred_color_validation_valid(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test that valid hex colors are accepted and uppercased.

        Given a valid hex color
        When creating a user
        Then color should be uppercased
        """
        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            preferred_color="#4f46e5",
            created_by=mock_user_id,
        )

        assert user.preferred_color == "#4F46E5"

    async def test_preferred_color_validation_invalid(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test that invalid hex colors are rejected.

        Given an invalid hex color
        When creating a user
        Then validation error should be raised
        """
        with pytest.raises(ValidationError):
            User(
                email="test@example.com",
                username="test",
                hashed_password=hashed_password,
                preferred_color="invalid",
                created_by=mock_user_id,
            )

    async def test_username_pattern_validation(
        self,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test username pattern validation.

        Given invalid usernames with special characters
        When creating a user
        Then validation error should be raised
        """
        with pytest.raises(ValidationError):
            User(
                email="test@example.com",
                username="invalid-name",  # Hyphens not allowed
                hashed_password=hashed_password,
                created_by=mock_user_id,
            )
