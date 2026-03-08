"""Integration tests for authentication workflow error cases.

Tests various failure scenarios throughout the authentication flow.
"""

from __future__ import annotations

import pytest


@pytest.mark.integration
@pytest.mark.asyncio
class TestAuthWorkflowErrorCases:
    """
    Integration tests for authentication workflow error cases.

    Tests various failure scenarios throughout the authentication flow.
    """

    async def test_workflow_login_with_wrong_password(self, init_test_db: None):
        """Test that login fails with incorrect password."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Register user
            register_payload = {
                "email": "test@example.com",
                "username": "testuser",
                "password": "CorrectPass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Try to login with wrong password
            login_payload = {
                "identifier": "test@example.com",
                "password": "WrongPass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)

            # Verify login failed
            assert login_response.status_code == 401
            error_data = login_response.json()
            assert "detail" in error_data
            assert "invalid" in error_data["detail"].lower()

    async def test_workflow_login_nonexistent_user(self, init_test_db: None):
        """Test that login fails for non-existent user."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Try to login without registering
            login_payload = {
                "identifier": "nonexistent@example.com",
                "password": "SomePass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)

            # Verify login failed
            assert login_response.status_code == 401
            error_data = login_response.json()
            assert "detail" in error_data

    async def test_workflow_refresh_with_invalid_token(self, init_test_db: None):
        """Test that refresh fails with invalid token."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Try to refresh with invalid token
            refresh_payload = {
                "refresh_token": "invalid.token.here",
            }
            refresh_response = await client.post("/auth/refresh", json=refresh_payload)

            # Verify refresh failed
            assert refresh_response.status_code == 401
            error_data = refresh_response.json()
            assert "detail" in error_data

    async def test_workflow_refresh_with_access_token(self, init_test_db: None):
        """Test that refresh fails when using access token instead of refresh token."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Register and login
            register_payload = {
                "email": "test@example.com",
                "username": "testuser",
                "password": "TestPass123!",
            }
            await client.post("/auth/register", json=register_payload)

            login_payload = {
                "identifier": "test@example.com",
                "password": "TestPass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)
            access_token = login_response.json()["access_token"]

            # Try to refresh with access token (wrong token type)
            refresh_payload = {
                "refresh_token": access_token,
            }
            refresh_response = await client.post("/auth/refresh", json=refresh_payload)

            # Verify refresh failed
            assert refresh_response.status_code == 401
            error_data = refresh_response.json()
            assert "detail" in error_data

    async def test_workflow_logout_without_token(self, init_test_db: None):
        """Test that logout fails without authorization header."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Try to logout without token
            logout_response = await client.post("/auth/logout")

            # Verify logout failed with 422 (missing required header)
            assert logout_response.status_code == 422

    async def test_workflow_logout_with_malformed_header(self, init_test_db: None):
        """Test that logout fails with malformed authorization header."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Try to logout with malformed header
            logout_response = await client.post(
                "/auth/logout",
                headers={"Authorization": "NotBearer token123"},
            )

            # Verify logout failed with 401
            assert logout_response.status_code == 401
            error_data = logout_response.json()
            assert "detail" in error_data

    async def test_workflow_duplicate_registration(self, init_test_db: None):
        """Test that registering with duplicate email/username fails."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Register first user
            register_payload = {
                "email": "test@example.com",
                "username": "testuser",
                "password": "TestPass123!",
            }
            first_response = await client.post("/auth/register", json=register_payload)
            assert first_response.status_code == 201

            # Try to register with same email
            duplicate_email_payload = {
                "email": "test@example.com",
                "username": "different_user",
                "password": "TestPass456!",
            }
            email_response = await client.post("/auth/register", json=duplicate_email_payload)
            assert email_response.status_code == 400
            assert "email" in email_response.json()["detail"]["field_name"]

            # Try to register with same username
            duplicate_username_payload = {
                "email": "different@example.com",
                "username": "testuser",
                "password": "TestPass789!",
            }
            username_response = await client.post("/auth/register", json=duplicate_username_payload)
            assert username_response.status_code == 400
            assert "username" in username_response.json()["detail"]["field_name"]

    async def test_workflow_validation_errors(self, init_test_db: None):
        """Test that validation errors are properly returned for invalid input."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Test invalid email format
            invalid_email = {
                "email": "not-an-email",
                "username": "testuser",
                "password": "TestPass123!",
            }
            email_response = await client.post("/auth/register", json=invalid_email)
            assert email_response.status_code == 422

            # Test password too short
            short_password = {
                "email": "test@example.com",
                "username": "testuser",
                "password": "short",
            }
            password_response = await client.post("/auth/register", json=short_password)
            assert password_response.status_code == 422

            # Test username too short
            short_username = {
                "email": "test@example.com",
                "username": "ab",
                "password": "TestPass123!",
            }
            username_response = await client.post("/auth/register", json=short_username)
            assert username_response.status_code == 422

            # Test invalid username characters
            invalid_username = {
                "email": "test@example.com",
                "username": "test-user!",
                "password": "TestPass123!",
            }
            username_char_response = await client.post("/auth/register", json=invalid_username)
            assert username_char_response.status_code == 422

    async def test_workflow_missing_required_fields(self, init_test_db: None):
        """Test that missing required fields return proper validation errors."""
        from httpx import ASGITransport, AsyncClient

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Missing email
            missing_email = {
                "username": "testuser",
                "password": "TestPass123!",
            }
            response1 = await client.post("/auth/register", json=missing_email)
            assert response1.status_code == 422

            # Missing username
            missing_username = {
                "email": "test@example.com",
                "password": "TestPass123!",
            }
            response2 = await client.post("/auth/register", json=missing_username)
            assert response2.status_code == 422

            # Missing password
            missing_password = {
                "email": "test@example.com",
                "username": "testuser",
            }
            response3 = await client.post("/auth/register", json=missing_password)
            assert response3.status_code == 422

            # Missing identifier in login
            missing_identifier = {
                "password": "TestPass123!",
            }
            response4 = await client.post("/auth/login", json=missing_identifier)
            assert response4.status_code == 422

            # Missing password in login
            missing_login_password = {
                "identifier": "test@example.com",
            }
            response5 = await client.post("/auth/login", json=missing_login_password)
            assert response5.status_code == 422
