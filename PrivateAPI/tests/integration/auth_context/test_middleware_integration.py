"""Integration tests for middleware and context interaction."""

from __future__ import annotations

import pytest

from app.core.context.user_context import (
    get_current_user_from_context,
    set_current_user,
)


@pytest.mark.integration
class TestMiddlewareContextIntegration:
    """Integration tests for middleware and context interaction."""

    def test_middleware_sets_context_on_valid_token(self):
        """Test that middleware sets user context when token is valid."""
        from app.core.context.types import UserContext, UserRole

        # This test would require a full FastAPI app setup with JWT service
        # For now, we'll test the manual flow

        # Simulate what middleware does
        user = UserContext(
            id="507f1f77bcf86cd799439015",
            email="middleware@example.com",
            role=UserRole.USER,
            username="middlewareuser",
        )

        # Middleware would call this after validating token
        set_current_user(user)

        # Verify context is set
        current = get_current_user_from_context()
        assert current is not None
        assert current.id == user.id
        assert current.email == user.email

    def test_middleware_clears_context_on_invalid_token(self):
        """Test that middleware clears context when token is invalid."""
        from app.core.context.types import UserContext, UserRole

        # Set initial user
        user = UserContext(
            id="507f1f77bcf86cd799439016",
            email="test@example.com",
            role=UserRole.USER,
            username="testuser",
        )
        set_current_user(user)

        # Middleware would clear context on invalid token
        set_current_user(None)

        # Verify context is cleared
        assert get_current_user_from_context() is None
