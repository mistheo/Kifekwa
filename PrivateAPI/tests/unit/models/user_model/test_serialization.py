"""
Unit tests for User model serialization.

This module tests serialization methods like to_public_dict.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.models.user import User


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserSerialization:
    """Tests for user serialization."""

    async def test_to_public_dict_excludes_sensitive_fields(
        self,
        sample_user: User,
    ) -> None:
        """
        Test that to_public_dict excludes sensitive fields.

        Given a user
        When converting to public dict
        Then hashed_password and id should be excluded
        """
        await sample_user.insert()

        public_dict = sample_user.to_public_dict()

        assert "id" not in public_dict
        assert "hashed_password" not in public_dict
        assert "public_id" in public_dict
        assert "email" in public_dict
        assert "username" in public_dict

    async def test_to_public_dict_with_additional_excludes(
        self,
        sample_user: User,
    ) -> None:
        """
        Test that additional fields can be excluded.

        Given a user
        When converting to public dict with exclude_fields
        Then specified fields should be excluded
        """
        await sample_user.insert()

        public_dict = sample_user.to_public_dict(exclude_fields={"email"})

        assert "id" not in public_dict
        assert "hashed_password" not in public_dict
        assert "email" not in public_dict
        assert "username" in public_dict
