"""
Unit tests for User model lifecycle hooks.

This module tests lifecycle hooks (before_insert, after_insert) for the User model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.user import User

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserLifecycleHooks:
    """Tests for user lifecycle hooks."""

    async def test_set_default_preferred_color_on_insert(
        self,
        sample_user: User,
    ) -> None:
        """
        Test that default preferred color is set on insert.

        Given a user without preferred_color
        When inserting the user
        Then default color should be set
        """
        assert sample_user.preferred_color is None
        await sample_user.insert()

        assert sample_user.preferred_color == "#E54646"

    async def test_preferred_color_not_overridden_if_set(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        hashed_password: str,
    ) -> None:
        """
        Test that custom preferred color is preserved.

        Given a user with custom preferred_color
        When inserting the user
        Then custom color should be preserved
        """

        user = User(
            email="test@example.com",
            username="test",
            hashed_password=hashed_password,
            preferred_color="#4F46E5",
            created_by=mock_user_id,
        )

        await user.insert()

        assert user.preferred_color == "#4F46E5"

    async def test_self_ownership_set_after_insert(
        self,
        sample_user: User,
    ) -> None:
        """
        Test that user becomes self-owner after insert.

        Given a new user
        When inserting the user
        Then owner_id should be set to user's own id
        """
        await sample_user.insert()

        assert sample_user.owner_id == sample_user.id
        assert sample_user.is_owner(sample_user.id)  # type: ignore[arg-type]
