"""Tests to verify user information in context."""

from __future__ import annotations

import pytest

from app.core.context.user_context import (
    get_current_user_from_context,
    set_current_user,
)


@pytest.mark.integration
class TestContextUserVerification:
    """Tests to verify user information in context."""

    def test_context_preserves_all_user_fields(self):
        """Test that context preserves all user fields correctly."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439017",
            email="complete@example.com",
            role=UserRole.ADMIN,
            username="completeuser",
        )

        set_current_user(user)
        retrieved = get_current_user_from_context()

        assert retrieved is not None
        assert retrieved.id == user.id
        assert retrieved.email == user.email
        assert retrieved.role == user.role
        assert retrieved.username == user.username

    def test_context_with_optional_username(self):
        """Test context works when username is None."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439018",
            email="noname@example.com",
            role=UserRole.USER,
            username=None,
        )

        set_current_user(user)
        retrieved = get_current_user_from_context()

        assert retrieved is not None
        assert retrieved.username is None
        assert retrieved.id == user.id
