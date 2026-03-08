"""
Unit tests for User model authentication methods.

This module tests authentication-related methods like update_last_login and verify_email.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.models.user import User


@pytest.mark.unit
@pytest.mark.asyncio
class TestUserAuthenticationMethods:
    """Tests for authentication-related methods."""

    async def test_update_last_login(
        self,
        sample_user: User,
    ) -> None:
        """
        Test updating last login timestamp.

        Given a user
        When calling update_last_login
        Then last_login_at should be set to current time
        """
        await sample_user.insert()
        assert sample_user.last_login_at is None

        before_login = datetime.now(UTC)
        await sample_user.update_last_login()
        after_login = datetime.now(UTC)

        assert sample_user.last_login_at is not None

        # MongoDB stores datetimes with millisecond precision
        # Round to milliseconds for comparison
        before_ms = before_login.replace(microsecond=(before_login.microsecond // 1000) * 1000)
        after_ms = after_login.replace(microsecond=(after_login.microsecond // 1000) * 1000)
        assert before_ms <= sample_user.last_login_at <= after_ms

    async def test_verify_email(
        self,
        sample_user: User,
    ) -> None:
        """
        Test email verification.

        Given a user with unverified email
        When calling verify_email
        Then email should be marked as verified
        """
        await sample_user.insert()
        assert sample_user.email_verified is False
        assert sample_user.email_verified_at is None

        before_verify = datetime.now(UTC)
        await sample_user.verify_email()
        after_verify = datetime.now(UTC)

        assert sample_user.email_verified is True
        assert sample_user.email_verified_at is not None

        # MongoDB stores datetimes with millisecond precision
        # Round to milliseconds for comparison
        before_ms = before_verify.replace(microsecond=(before_verify.microsecond // 1000) * 1000)
        after_ms = after_verify.replace(microsecond=(after_verify.microsecond // 1000) * 1000)
        assert before_ms <= sample_user.email_verified_at <= after_ms
