"""
Complete authentication workflow integration tests.

This module contains comprehensive integration tests for the full authentication
lifecycle: register → login → authenticated request → refresh → logout.
Tests cover success scenarios, error cases, recovery code, and edge cases.

TEST-002: Tests intégration auth (ROADMAP Sprint 5)
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fakeredis import FakeAsyncRedis
from fastapi import status
from httpx import ASGITransport, AsyncClient

from app.config.settings import get_settings
from app.main import app


@pytest.mark.integration
@pytest.mark.asyncio
class TestCompleteAuthWorkflow:
    """Integration tests for complete authentication workflow."""

    async def test_complete_workflow_register_login_me_refresh_logout(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test complete authentication workflow from register to logout.

        Given a new user
        When user registers → logs in → accesses /auth/me → refreshes token → logs out
        Then all operations should succeed
        And blacklisted token should be rejected on subsequent /auth/me request
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Step 1: Register
            register_payload = {
                "username": "workflow_user",
                "password": "SecurePass123!",
                "display_name": "Workflow User",
            }
            register_response = await client.post(
                "/api/auth/register", json=register_payload
            )
            assert register_response.status_code == status.HTTP_201_CREATED
            register_data = register_response.json()
            assert register_data["username"] == "workflow_user"
            assert "recovery_code" in register_data

            # Step 2: Login
            login_payload = {
                "identifier": "workflow_user",
                "password": "SecurePass123!",
            }
            login_response = await client.post("/api/auth/login", json=login_payload)
            assert login_response.status_code == status.HTTP_200_OK
            login_data = login_response.json()
            access_token = login_data["access_token"]
            refresh_token = login_data["refresh_token"]
            assert access_token is not None
            assert refresh_token is not None

            # Step 3: Access authenticated endpoint /auth/me
            me_response = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert me_response.status_code == status.HTTP_200_OK
            me_data = me_response.json()
            assert me_data["username"] == "workflow_user"
            assert me_data["display_name"] == "Workflow User"

            # Step 4: Refresh token
            refresh_payload = {"refresh_token": refresh_token}
            refresh_response = await client.post(
                "/api/auth/refresh", json=refresh_payload
            )
            assert refresh_response.status_code == status.HTTP_200_OK
            refresh_data = refresh_response.json()
            new_access_token = refresh_data["access_token"]
            assert new_access_token is not None
            # Note: New token may be identical if generated in same second (same iat)
            # The important thing is that refresh succeeded

            # Step 5: Logout with new access token
            logout_response = await client.post(
                "/api/auth/logout",
                headers={"Authorization": f"Bearer {new_access_token}"},
            )
            assert logout_response.status_code == status.HTTP_200_OK
            assert logout_response.json()["message"] == "Successfully logged out"

            # Step 6: Verify blacklisted token is rejected on /auth/me
            me_after_logout = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {new_access_token}"},
            )
            # Token is blacklisted, should fail authentication
            assert me_after_logout.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_workflow_login_multiple_times(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test that user can login multiple times successfully.

        Given a registered user
        When logging in multiple times
        Then all logins succeed
        And each login returns valid tokens
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register
            register_payload = {
                "username": "multi_login_user",
                "password": "SecurePass123!",
            }
            await client.post("/api/auth/register", json=register_payload)

            # Login multiple times
            login_payload = {
                "identifier": "multi_login_user",
                "password": "SecurePass123!",
            }

            for _ in range(3):
                response = await client.post("/api/auth/login", json=login_payload)
                assert response.status_code == status.HTTP_200_OK
                data = response.json()
                # Each login returns valid tokens
                assert "access_token" in data
                assert "refresh_token" in data
                assert len(data["access_token"].split(".")) == 3  # Valid JWT format


@pytest.mark.integration
@pytest.mark.asyncio
class TestAuthErrorCases:
    """Integration tests for authentication error cases."""

    async def test_request_with_expired_token(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test that expired token is rejected.

        Given an expired JWT token
        When accessing /auth/me
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Create an expired token manually
            settings = get_settings()
            expired_token = jwt.encode(
                {
                    "user_id": "test_user_id",
                    "username": "test_user",
                    "role": "user",
                    "type": "access",
                    "exp": datetime.now(timezone.utc) - timedelta(hours=1),
                    "iat": datetime.now(timezone.utc) - timedelta(hours=2),
                },
                settings.JWT_SECRET_KEY,
                algorithm=settings.JWT_ALGORITHM,
            )

            # Try to access /auth/me with expired token
            response = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {expired_token}"},
            )

            # Should fail due to expired token
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_request_with_blacklisted_token(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test that blacklisted token is rejected.

        Given a logged-in user
        When user logs out (token blacklisted)
        Then subsequent requests with same token should fail
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and login
            await client.post(
                "/api/auth/register",
                json={"username": "blacklist_user", "password": "SecurePass123!"},
            )
            login_response = await client.post(
                "/api/auth/login",
                json={"identifier": "blacklist_user", "password": "SecurePass123!"},
            )
            access_token = login_response.json()["access_token"]

            # Verify token works before logout
            me_before = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert me_before.status_code == status.HTTP_200_OK

            # Logout (blacklist the token)
            logout_response = await client.post(
                "/api/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert logout_response.status_code == status.HTTP_200_OK

            # Try to use blacklisted token
            me_after = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert me_after.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_refresh_with_blacklisted_refresh_token(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test that blacklisted refresh token cannot be used for refresh.

        Given a logged-in user
        When refresh token is blacklisted
        Then refresh should fail with 401
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and login
            await client.post(
                "/api/auth/register",
                json={"username": "refresh_blacklist", "password": "SecurePass123!"},
            )
            login_response = await client.post(
                "/api/auth/login",
                json={"identifier": "refresh_blacklist", "password": "SecurePass123!"},
            )
            login_data = login_response.json()
            refresh_token = login_data["refresh_token"]

            # Manually blacklist the refresh token
            from app.services.jwt import JWTService

            jwt_service = JWTService(redis_client=mock_redis)
            await jwt_service.blacklist_token(refresh_token)

            # Try to refresh with blacklisted token
            refresh_response = await client.post(
                "/api/auth/refresh",
                json={"refresh_token": refresh_token},
            )
            assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_refresh_with_expired_refresh_token(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test that expired refresh token is rejected.

        Given an expired refresh token
        When attempting to refresh
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Create an expired refresh token manually
            settings = get_settings()
            expired_refresh_token = jwt.encode(
                {
                    "user_id": "test_user_id",
                    "username": "test_user",
                    "role": "user",
                    "type": "refresh",
                    "exp": datetime.now(timezone.utc) - timedelta(days=1),
                    "iat": datetime.now(timezone.utc) - timedelta(days=8),
                },
                settings.JWT_SECRET_KEY,
                algorithm=settings.JWT_ALGORITHM,
            )

            # Try to refresh with expired token
            response = await client.post(
                "/api/auth/refresh",
                json={"refresh_token": expired_refresh_token},
            )

            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_me_without_authentication(self, init_test_db: None) -> None:
        """
        Test that /auth/me without token returns 401.

        Given no authentication
        When accessing /auth/me
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/auth/me")
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_me_with_invalid_token(self, init_test_db: None) -> None:
        """
        Test that /auth/me with invalid token returns 401.

        Given an invalid JWT token
        When accessing /auth/me
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/auth/me",
                headers={"Authorization": "Bearer invalid.token.here"},
            )
            assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.integration
@pytest.mark.asyncio
class TestRecoveryCode:
    """Integration tests for recovery code functionality."""

    async def test_recovery_code_format_on_registration(
        self, init_test_db: None
    ) -> None:
        """
        Test that recovery code has correct format on registration.

        Given valid registration data
        When POST /auth/register
        Then recovery_code should be in format XXXX-XXXX
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/auth/register",
                json={"username": "recovery_test", "password": "SecurePass123!"},
            )
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()

            # Verify recovery code format
            recovery_code = data["recovery_code"]
            assert re.match(r"^[A-Z0-9]{4}-[A-Z0-9]{4}$", recovery_code)

    async def test_recover_success(self, init_test_db: None) -> None:
        """
        Test successful account recovery.

        Given a registered user with recovery code
        When POST /auth/recover with valid recovery code
        Then password should be reset
        And new recovery code should be returned
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and save recovery code
            register_response = await client.post(
                "/api/auth/register",
                json={"username": "recover_user", "password": "OldPassword123!"},
            )
            old_recovery_code = register_response.json()["recovery_code"]

            # Recover account
            recover_response = await client.post(
                "/api/auth/recover",
                json={
                    "username": "recover_user",
                    "recovery_code": old_recovery_code,
                    "new_password": "NewPassword456!",
                },
            )
            assert recover_response.status_code == status.HTTP_200_OK
            recover_data = recover_response.json()
            assert recover_data["message"] == "Password reset successfully"
            assert "new_recovery_code" in recover_data
            # New recovery code should be different
            assert recover_data["new_recovery_code"] != old_recovery_code

    async def test_recover_invalid_recovery_code(self, init_test_db: None) -> None:
        """
        Test recovery with invalid recovery code fails.

        Given a registered user
        When POST /auth/recover with wrong recovery code
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register user
            await client.post(
                "/api/auth/register",
                json={"username": "invalid_code_user", "password": "OldPassword123!"},
            )

            # Try to recover with invalid code
            recover_response = await client.post(
                "/api/auth/recover",
                json={
                    "username": "invalid_code_user",
                    "recovery_code": "XXXX-YYYY",  # Invalid code
                    "new_password": "NewPassword456!",
                },
            )
            assert recover_response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_recover_invalid_username(self, init_test_db: None) -> None:
        """
        Test recovery with non-existent username fails.

        Given a non-existent username
        When POST /auth/recover
        Then should return 401 Unauthorized (generic error to prevent enumeration)
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            recover_response = await client.post(
                "/api/auth/recover",
                json={
                    "username": "nonexistent_user",
                    "recovery_code": "ABCD-1234",
                    "new_password": "NewPassword456!",
                },
            )
            assert recover_response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_login_with_new_password_after_recovery(
        self, init_test_db: None
    ) -> None:
        """
        Test login with new password after recovery.

        Given a user who recovered their account
        When logging in with new password
        Then login should succeed
        And old password should not work
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register
            register_response = await client.post(
                "/api/auth/register",
                json={"username": "password_reset_user", "password": "OldPassword123!"},
            )
            recovery_code = register_response.json()["recovery_code"]

            # Recover account
            await client.post(
                "/api/auth/recover",
                json={
                    "username": "password_reset_user",
                    "recovery_code": recovery_code,
                    "new_password": "NewPassword456!",
                },
            )

            # Login with new password should succeed
            new_login = await client.post(
                "/api/auth/login",
                json={
                    "identifier": "password_reset_user",
                    "password": "NewPassword456!",
                },
            )
            assert new_login.status_code == status.HTTP_200_OK

            # Login with old password should fail
            old_login = await client.post(
                "/api/auth/login",
                json={
                    "identifier": "password_reset_user",
                    "password": "OldPassword123!",
                },
            )
            assert old_login.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_old_recovery_code_invalid_after_recovery(
        self, init_test_db: None
    ) -> None:
        """
        Test that old recovery code is invalid after recovery.

        Given a user who recovered their account
        When trying to recover again with old code
        Then should return 401 Unauthorized
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register
            register_response = await client.post(
                "/api/auth/register",
                json={"username": "old_code_user", "password": "OldPassword123!"},
            )
            old_recovery_code = register_response.json()["recovery_code"]

            # First recovery
            await client.post(
                "/api/auth/recover",
                json={
                    "username": "old_code_user",
                    "recovery_code": old_recovery_code,
                    "new_password": "NewPassword456!",
                },
            )

            # Try to use old recovery code again
            second_recover = await client.post(
                "/api/auth/recover",
                json={
                    "username": "old_code_user",
                    "recovery_code": old_recovery_code,  # Old code
                    "new_password": "AnotherPassword789!",
                },
            )
            assert second_recover.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_recover_with_new_recovery_code(self, init_test_db: None) -> None:
        """
        Test that new recovery code works for subsequent recoveries.

        Given a user who recovered their account
        When recovering again with new code
        Then recovery should succeed
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register
            register_response = await client.post(
                "/api/auth/register",
                json={"username": "new_code_user", "password": "Password1!"},
            )
            first_recovery_code = register_response.json()["recovery_code"]

            # First recovery
            first_recover = await client.post(
                "/api/auth/recover",
                json={
                    "username": "new_code_user",
                    "recovery_code": first_recovery_code,
                    "new_password": "Password2!",
                },
            )
            second_recovery_code = first_recover.json()["new_recovery_code"]

            # Second recovery with new code
            second_recover = await client.post(
                "/api/auth/recover",
                json={
                    "username": "new_code_user",
                    "recovery_code": second_recovery_code,
                    "new_password": "Password3!",
                },
            )
            assert second_recover.status_code == status.HTTP_200_OK
            assert "new_recovery_code" in second_recover.json()

    async def test_recover_invalid_code_format(self, init_test_db: None) -> None:
        """
        Test recovery with invalid code format returns 422.

        Given invalid recovery code format
        When POST /auth/recover
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register user
            await client.post(
                "/api/auth/register",
                json={"username": "format_test_user", "password": "Password123!"},
            )

            # Try with invalid format (lowercase, wrong length)
            recover_response = await client.post(
                "/api/auth/recover",
                json={
                    "username": "format_test_user",
                    "recovery_code": "invalid",  # Wrong format
                    "new_password": "NewPassword456!",
                },
            )
            assert recover_response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
class TestProfileUpdate:
    """Integration tests for profile update via /auth/me PATCH."""

    async def test_update_display_name(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test updating display name.

        Given an authenticated user
        When PATCH /auth/me with new display_name
        Then display_name should be updated
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and login
            await client.post(
                "/api/auth/register",
                json={"username": "display_user", "password": "SecurePass123!"},
            )
            login_response = await client.post(
                "/api/auth/login",
                json={"identifier": "display_user", "password": "SecurePass123!"},
            )
            access_token = login_response.json()["access_token"]

            # Update display name
            update_response = await client.patch(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
                json={"display_name": "New Display Name"},
            )
            assert update_response.status_code == status.HTTP_200_OK
            assert update_response.json()["display_name"] == "New Display Name"

    async def test_update_password(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test updating password with current password verification.

        Given an authenticated user
        When PATCH /auth/me with current_password and new_password
        Then password should be updated
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and login
            await client.post(
                "/api/auth/register",
                json={"username": "password_user", "password": "OldPassword123!"},
            )
            login_response = await client.post(
                "/api/auth/login",
                json={"identifier": "password_user", "password": "OldPassword123!"},
            )
            access_token = login_response.json()["access_token"]

            # Update password
            update_response = await client.patch(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "current_password": "OldPassword123!",
                    "new_password": "NewPassword456!",
                },
            )
            assert update_response.status_code == status.HTTP_200_OK

            # Verify new password works
            new_login = await client.post(
                "/api/auth/login",
                json={"identifier": "password_user", "password": "NewPassword456!"},
            )
            assert new_login.status_code == status.HTTP_200_OK

    async def test_update_password_wrong_current(
        self, init_test_db: None, mock_redis: FakeAsyncRedis
    ) -> None:
        """
        Test updating password with wrong current password fails.

        Given an authenticated user
        When PATCH /auth/me with wrong current_password
        Then should return 400 Bad Request
        """
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Register and login
            await client.post(
                "/api/auth/register",
                json={"username": "wrong_current", "password": "CorrectPassword123!"},
            )
            login_response = await client.post(
                "/api/auth/login",
                json={"identifier": "wrong_current", "password": "CorrectPassword123!"},
            )
            access_token = login_response.json()["access_token"]

            # Try to update with wrong current password
            update_response = await client.patch(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "current_password": "WrongPassword123!",
                    "new_password": "NewPassword456!",
                },
            )
            assert update_response.status_code == status.HTTP_400_BAD_REQUEST
