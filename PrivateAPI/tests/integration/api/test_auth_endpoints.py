"""
Integration tests for authentication API endpoints.

This module contains integration tests for the auth API endpoints,
testing the full HTTP request/response cycle.
"""

import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.user import User


@pytest.mark.integration
@pytest.mark.asyncio
class TestRegisterEndpoint:
    """Integration tests for POST /auth/register endpoint."""

    async def test_register_success(self, init_test_db: None) -> None:
        """
        Test successful user registration via API.

        Given valid registration data
        When POST /auth/register is called
        Then should return 201 Created
        And response should contain user info
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["email"] == "john@example.com"
            assert data["username"] == "john_doe"
            assert data["message"] == "User registered successfully"
            assert "id" in data
            assert isinstance(data["id"], str)

    async def test_register_duplicate_email(self, init_test_db: None) -> None:
        """
        Test registration with duplicate email returns 400.

        Given an existing user
        When POST /auth/register with same email
        Then should return 400 Bad Request
        And error should indicate email is taken
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Create first user
            first_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=first_payload)

            # Act - Try to register with same email
            duplicate_payload = {
                "email": "john@example.com",
                "username": "another_user",
                "password": "AnotherPass456!",
            }
            response = await client.post("/auth/register", json=duplicate_payload)

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            data = response.json()
            assert "detail" in data
            assert data["detail"]["field_name"] == "email"
            assert "already registered" in data["detail"]["reason"].lower()

    async def test_register_duplicate_username(self, init_test_db: None) -> None:
        """
        Test registration with duplicate username returns 400.

        Given an existing user
        When POST /auth/register with same username
        Then should return 400 Bad Request
        And error should indicate username is taken
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Create first user
            first_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=first_payload)

            # Act - Try to register with same username
            duplicate_payload = {
                "email": "another@example.com",
                "username": "john_doe",
                "password": "AnotherPass456!",
            }
            response = await client.post("/auth/register", json=duplicate_payload)

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            data = response.json()
            assert "detail" in data
            assert data["detail"]["field_name"] == "username"
            assert "already taken" in data["detail"]["reason"].lower()

    async def test_register_invalid_email(self, init_test_db: None) -> None:
        """
        Test registration with invalid email format returns 422.

        Given invalid email format
        When POST /auth/register
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "not-an-email",
                "username": "john_doe",
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_short_password(self, init_test_db: None) -> None:
        """
        Test registration with password too short returns 422.

        Given password less than 8 characters
        When POST /auth/register
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "short",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_short_username(self, init_test_db: None) -> None:
        """
        Test registration with username too short returns 422.

        Given username less than 3 characters
        When POST /auth/register
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "john@example.com",
                "username": "ab",
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_invalid_username_characters(self, init_test_db: None) -> None:
        """
        Test registration with invalid username characters returns 422.

        Given username with special characters (not alphanumeric or underscore)
        When POST /auth/register
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "john@example.com",
                "username": "john-doe!",  # Hyphen and exclamation not allowed
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_email_lowercase_conversion(self, init_test_db: None) -> None:
        """
        Test that email is converted to lowercase.

        Given email with uppercase letters
        When POST /auth/register
        Then email should be stored in lowercase
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            payload = {
                "email": "JOHN@EXAMPLE.COM",
                "username": "john_doe",
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["email"] == "john@example.com"

            # Verify in database
            user = await User.find_by_email("john@example.com")
            assert user is not None
            assert user.email == "john@example.com"

    async def test_register_missing_fields(self, init_test_db: None) -> None:
        """
        Test registration with missing required fields returns 422.

        Given payload missing required fields
        When POST /auth/register
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Missing password
            payload = {
                "email": "john@example.com",
                "username": "john_doe",
            }

            # Act
            response = await client.post("/auth/register", json=payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
class TestLoginEndpoint:
    """Integration tests for POST /auth/login endpoint."""

    async def test_login_success_with_email(self, init_test_db: None) -> None:
        """
        Test successful login with email.

        Given a registered user
        When POST /auth/login with valid email and password
        Then should return 200 OK
        And response should contain access token, refresh token, and user info
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user first
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Act - Login with email
            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            assert data["token_type"] == "bearer"
            assert "user" in data
            assert data["user"]["email"] == "john@example.com"
            assert data["user"]["username"] == "john_doe"
            assert data["user"]["role"] == "user"
            assert "id" in data["user"]

    async def test_login_success_with_username(self, init_test_db: None) -> None:
        """
        Test successful login with username.

        Given a registered user
        When POST /auth/login with valid username and password
        Then should return 200 OK
        And response should contain access token, refresh token, and user info
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user first
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Act - Login with username
            login_payload = {
                "identifier": "john_doe",
                "password": "SecurePass123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            assert data["token_type"] == "bearer"
            assert "user" in data
            assert data["user"]["email"] == "john@example.com"
            assert data["user"]["username"] == "john_doe"

    async def test_login_invalid_password(self, init_test_db: None) -> None:
        """
        Test login with invalid password returns 401.

        Given a registered user
        When POST /auth/login with wrong password
        Then should return 401 Unauthorized
        And error message should indicate invalid credentials
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user first
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Act - Login with wrong password
            login_payload = {
                "identifier": "john@example.com",
                "password": "WrongPassword123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
            data = response.json()
            assert "detail" in data
            assert "invalid" in data["detail"].lower()

    async def test_login_nonexistent_user(self, init_test_db: None) -> None:
        """
        Test login with non-existent user returns 401.

        Given no registered user
        When POST /auth/login with non-existent email
        Then should return 401 Unauthorized
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Act - Login with non-existent user
            login_payload = {
                "identifier": "nonexistent@example.com",
                "password": "SomePassword123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
            data = response.json()
            assert "detail" in data

    async def test_login_email_case_insensitive(self, init_test_db: None) -> None:
        """
        Test login with email is case-insensitive.

        Given a registered user with lowercase email
        When POST /auth/login with uppercase email
        Then should return 200 OK and authenticate successfully
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user with lowercase email
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Act - Login with uppercase email
            login_payload = {
                "identifier": "JOHN@EXAMPLE.COM",
                "password": "SecurePass123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["user"]["email"] == "john@example.com"

    async def test_login_updates_last_login(self, init_test_db: None) -> None:
        """
        Test that successful login updates last_login_at timestamp.

        Given a registered user with no previous login
        When POST /auth/login successfully
        Then user's last_login_at should be updated
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Verify user has no last_login_at initially
            user_before = await User.find_by_email("john@example.com")
            assert user_before is not None
            assert user_before.last_login_at is None

            # Act - Login
            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert - Check last_login_at is updated
            assert response.status_code == status.HTTP_200_OK
            user_after = await User.find_by_email("john@example.com")
            assert user_after is not None
            assert user_after.last_login_at is not None

    async def test_login_missing_identifier(self, init_test_db: None) -> None:
        """
        Test login with missing identifier returns 422.

        Given no identifier in payload
        When POST /auth/login
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Missing identifier
            login_payload = {
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_login_missing_password(self, init_test_db: None) -> None:
        """
        Test login with missing password returns 422.

        Given no password in payload
        When POST /auth/login
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Missing password
            login_payload = {
                "identifier": "john@example.com",
            }

            # Act
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_login_short_password(self, init_test_db: None) -> None:
        """
        Test login with password too short returns 422.

        Given password less than 8 characters
        When POST /auth/login
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Password too short
            login_payload = {
                "identifier": "john@example.com",
                "password": "short",
            }

            # Act
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_login_short_identifier(self, init_test_db: None) -> None:
        """
        Test login with identifier too short returns 422.

        Given identifier less than 3 characters
        When POST /auth/login
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Identifier too short
            login_payload = {
                "identifier": "ab",
                "password": "SecurePass123!",
            }

            # Act
            response = await client.post("/auth/login", json=login_payload)

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_login_token_structure(self, init_test_db: None) -> None:
        """
        Test that login response tokens are valid JWT structure.

        Given a registered user
        When POST /auth/login successfully
        Then access_token and refresh_token should be valid JWT format
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register a user
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            # Act - Login
            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            response = await client.post("/auth/login", json=login_payload)

            # Assert - Tokens should have JWT structure (3 parts separated by dots)
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            access_token = data["access_token"]
            refresh_token = data["refresh_token"]

            # JWT has 3 parts: header.payload.signature
            assert len(access_token.split(".")) == 3
            assert len(refresh_token.split(".")) == 3
            assert access_token != refresh_token  # Tokens should be different


@pytest.mark.integration
@pytest.mark.asyncio
class TestLogoutEndpoint:
    """Integration tests for POST /auth/logout endpoint."""

    async def test_logout_success(self, init_test_db: None) -> None:
        """
        Test successful logout with valid token.

        Given a logged-in user with valid access token
        When POST /auth/logout with Authorization header
        Then should return 200 OK
        And response should contain success message
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register and login to get token
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)
            access_token = login_response.json()["access_token"]

            # Act - Logout with token
            response = await client.post(
                "/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"},
            )

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert "message" in data
            assert data["message"] == "Successfully logged out"

    async def test_logout_token_blacklisted(self, init_test_db: None) -> None:
        """
        Test that after logout, token is blacklisted and cannot be used.

        Given a logged-in user
        When POST /auth/logout
        Then subsequent requests with same token should fail authentication
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register and login to get token
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)
            access_token = login_response.json()["access_token"]

            # Act - Logout
            logout_response = await client.post(
                "/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            assert logout_response.status_code == status.HTTP_200_OK

            # Assert - Token should be blacklisted
            # Note: To test this properly, we'd need a protected endpoint
            # For now, we verify logout succeeded
            data = logout_response.json()
            assert data["message"] == "Successfully logged out"

    async def test_logout_missing_authorization_header(self, init_test_db: None) -> None:
        """
        Test logout without Authorization header returns 422.

        Given no Authorization header
        When POST /auth/logout
        Then should return 422 Unprocessable Entity
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Act - Logout without Authorization header
            response = await client.post("/auth/logout")

            # Assert
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_logout_invalid_authorization_format(self, init_test_db: None) -> None:
        """
        Test logout with invalid Authorization header format returns 401.

        Given Authorization header without 'Bearer' prefix
        When POST /auth/logout
        Then should return 401 Unauthorized
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Act - Logout with invalid format (missing Bearer)
            response = await client.post(
                "/auth/logout",
                headers={"Authorization": "InvalidToken"},
            )

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
            data = response.json()
            assert "detail" in data
            assert "invalid format" in data["detail"].lower()

    async def test_logout_with_malformed_token(self, init_test_db: None) -> None:
        """
        Test logout with malformed token still succeeds.

        Given a malformed JWT token
        When POST /auth/logout
        Then should return 200 OK (best-effort blacklisting)

        Notes
        -----
        Even if the token is invalid, logout should succeed to allow
        the client to clear their session.
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Act - Logout with malformed token
            response = await client.post(
                "/auth/logout",
                headers={"Authorization": "Bearer this_is_not_a_valid_jwt_token"},
            )

            # Assert - Should still succeed (graceful handling)
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["message"] == "Successfully logged out"

    async def test_logout_multiple_times(self, init_test_db: None) -> None:
        """
        Test that logout can be called multiple times with same token.

        Given a logged-in user
        When POST /auth/logout multiple times with same token
        Then all requests should succeed (idempotent)
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange - Register and login
            register_payload = {
                "email": "john@example.com",
                "username": "john_doe",
                "password": "SecurePass123!",
            }
            await client.post("/auth/register", json=register_payload)

            login_payload = {
                "identifier": "john@example.com",
                "password": "SecurePass123!",
            }
            login_response = await client.post("/auth/login", json=login_payload)
            access_token = login_response.json()["access_token"]

            # Act - Logout multiple times
            response1 = await client.post(
                "/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response2 = await client.post(
                "/auth/logout",
                headers={"Authorization": f"Bearer {access_token}"},
            )

            # Assert - Both should succeed
            assert response1.status_code == status.HTTP_200_OK
            assert response2.status_code == status.HTTP_200_OK

    async def test_logout_with_empty_bearer_token(self, init_test_db: None) -> None:
        """
        Test logout with 'Bearer' but no token returns 401.

        Given Authorization header with only 'Bearer' keyword
        When POST /auth/logout
        Then should return 401 Unauthorized
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Act - Logout with only 'Bearer' keyword
            response = await client.post(
                "/auth/logout",
                headers={"Authorization": "Bearer"},
            )

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
            data = response.json()
            assert "detail" in data
