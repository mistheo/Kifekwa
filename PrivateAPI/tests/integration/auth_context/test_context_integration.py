"""Integration tests for context variable management."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.context.user_context import (
    clear_current_user,
    get_current_user_from_context,
    set_current_user,
)

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@pytest.mark.integration
class TestContextIntegration:
    """Integration tests for context variable management."""

    def test_context_isolation(self, sample_user: UserContext, admin_user: UserContext):
        """Test that context is properly isolated between requests."""
        from app.core.context.types import UserRole

        # Initially empty
        assert get_current_user_from_context() is None

        # Set user
        set_current_user(sample_user)
        assert get_current_user_from_context() == sample_user

        # Clear and set different user
        clear_current_user()
        assert get_current_user_from_context() is None

        set_current_user(admin_user)
        current = get_current_user_from_context()
        assert current is not None
        assert current.id == admin_user.id
        assert current.role == UserRole.ADMIN

    def test_context_with_none_user(self):
        """Test that setting context to None works correctly."""
        # Set to None explicitly
        set_current_user(None)
        assert get_current_user_from_context() is None
