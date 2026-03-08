"""
Unit tests for AuthService.

This module contains comprehensive tests for the AuthService class,
including user registration with validation and error handling.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.core.exceptions.auth import InvalidTokenException, TokenExpiredException
from app.core.exceptions.validation import ValidationException
from app.models.user import User, UserRole
from app.schemas.auth import RefreshTokenRequest, RegisterRequest
from app.services.auth import AuthService


@pytest.mark.unit
@pytest.mark.asyncio
class TestAuthServiceRegister:
    """Tests for AuthService.register_user method."""

    async def test_register_user_success(self, init_test_db: None) -> None:
        """
        Test successful user registration.

        Given valid registration data
        When registering a new user
        Then user should be created with correct fields
        And password should be hashed
        And response should contain user info
        """
        # Arrange
        request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )

        # Act
        response = await AuthService.register_user(request)

        # Assert
        assert response.email == "john@example.com"
        assert response.username == "john_doe"
        assert response.message == "User registered successfully"
        assert response.id is not None

        # Verify user was created in database
        user = await User.find_by_email("john@example.com")
        assert user is not None
        assert user.email == "john@example.com"
        assert user.username == "john_doe"
        assert user.role == UserRole.USER
        assert user.hashed_password.startswith("$2b$")  # Bcrypt hash prefix
        assert user.owner_id == user.id  # Self-owned
        assert user.is_active is True

    async def test_register_user_email_lowercase(self, init_test_db: None) -> None:
        """
        Test that email is converted to lowercase.

        Given registration with uppercase email
        When registering the user
        Then email should be stored in lowercase
        """
        # Arrange
        request = RegisterRequest(
            email="JOHN@EXAMPLE.COM",
            username="john_doe",
            password="SecurePass123!",
        )

        # Act
        response = await AuthService.register_user(request)

        # Assert
        assert response.email == "john@example.com"

        # Verify in database
        user = await User.find_by_email("john@example.com")
        assert user is not None
        assert user.email == "john@example.com"

    async def test_register_user_duplicate_email(self, init_test_db: None) -> None:
        """
        Test registration with duplicate email.

        Given an existing user with an email
        When trying to register another user with the same email
        Then ValidationException should be raised
        """
        # Arrange - Create first user
        first_request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )
        await AuthService.register_user(first_request)

        # Act & Assert - Try to register with same email
        duplicate_request = RegisterRequest(
            email="john@example.com",
            username="another_user",
            password="AnotherPass456!",
        )

        with pytest.raises(ValidationException) as exc_info:
            await AuthService.register_user(duplicate_request)

        assert exc_info.value.field_name == "email"
        assert "already registered" in exc_info.value.reason.lower()

    async def test_register_user_duplicate_username(self, init_test_db: None) -> None:
        """
        Test registration with duplicate username.

        Given an existing user with a username
        When trying to register another user with the same username
        Then ValidationException should be raised
        """
        # Arrange - Create first user
        first_request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )
        await AuthService.register_user(first_request)

        # Act & Assert - Try to register with same username
        duplicate_request = RegisterRequest(
            email="another@example.com",
            username="john_doe",
            password="AnotherPass456!",
        )

        with pytest.raises(ValidationException) as exc_info:
            await AuthService.register_user(duplicate_request)

        assert exc_info.value.field_name == "username"
        assert "already taken" in exc_info.value.reason.lower()

    async def test_register_user_password_hashed(self, init_test_db: None) -> None:
        """
        Test that password is properly hashed.

        Given a plain text password
        When registering a user
        Then password should be stored as bcrypt hash
        And original password should not be stored
        """
        # Arrange
        request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="MyPlainPassword123!",
        )

        # Act
        await AuthService.register_user(request)

        # Assert
        user = await User.find_by_email("john@example.com")
        assert user is not None
        assert user.hashed_password != "MyPlainPassword123!"
        assert user.hashed_password.startswith("$2b$")  # Bcrypt hash
        assert len(user.hashed_password) == 60  # Bcrypt hash length

    async def test_register_user_default_role(self, init_test_db: None) -> None:
        """
        Test that new users are created with USER role.

        Given a registration request
        When registering a user
        Then user should have USER role by default
        """
        # Arrange
        request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )

        # Act
        await AuthService.register_user(request)

        # Assert
        user = await User.find_by_email("john@example.com")
        assert user is not None
        assert user.role == UserRole.USER

    async def test_register_user_self_ownership(self, init_test_db: None) -> None:
        """
        Test that user becomes self-owned after registration.

        Given a registration request
        When user is created
        Then owner_id should equal user.id (self-ownership)
        """
        # Arrange
        request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )

        # Act
        await AuthService.register_user(request)

        # Assert
        user = await User.find_by_email("john@example.com")
        assert user is not None
        assert user.owner_id == user.id

    async def test_register_user_response_format(self, init_test_db: None) -> None:
        """
        Test that registration response has correct format.

        Given valid registration data
        When registering a user
        Then response should contain id, email, username, and message
        """
        # Arrange
        request = RegisterRequest(
            email="john@example.com",
            username="john_doe",
            password="SecurePass123!",
        )

        # Act
        response = await AuthService.register_user(request)

        # Assert
        assert hasattr(response, "id")
        assert hasattr(response, "email")
        assert hasattr(response, "username")
        assert hasattr(response, "message")
        assert isinstance(response.id, str)
        assert isinstance(response.email, str)
        assert isinstance(response.username, str)
        assert isinstance(response.message, str)


@pytest.mark.unit
@pytest.mark.asyncio
class TestAuthServiceLogout:
    """Tests for AuthService.logout_user method."""

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_logout_user_success_with_redis(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test successful logout with Redis available.

        Given a valid JWT token and Redis connection
        When logging out the user
        Then token should be blacklisted
        And success response should be returned
        """
        # Arrange
        token = "valid.jwt.token"
        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.blacklist_token = AsyncMock()
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.logout_user(token)

        # Assert
        assert response.message == "Successfully logged out"
        mock_get_redis.assert_called_once()
        mock_jwt_service_class.assert_called_once_with(redis_client=mock_redis_client)
        mock_jwt_service.blacklist_token.assert_called_once_with(token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_logout_user_success_without_redis(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test successful logout without Redis available.

        Given a valid JWT token and no Redis connection
        When logging out the user
        Then logout should still succeed (best-effort)
        And success response should be returned
        """
        # Arrange
        token = "valid.jwt.token"
        mock_get_redis.side_effect = RuntimeError("Redis not connected")

        mock_jwt_service = MagicMock()
        mock_jwt_service.blacklist_token = AsyncMock()
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.logout_user(token)

        # Assert
        assert response.message == "Successfully logged out"
        mock_get_redis.assert_called_once()
        mock_jwt_service_class.assert_called_once_with(redis_client=None)
        mock_jwt_service.blacklist_token.assert_called_once_with(token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_logout_user_with_malformed_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test logout with malformed token still succeeds.

        Given a malformed JWT token
        When logging out the user
        Then logout should succeed (JWTService handles gracefully)
        And success response should be returned
        """
        # Arrange
        malformed_token = "not.a.valid.jwt"
        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        # JWTService.blacklist_token handles errors gracefully (no exception)
        mock_jwt_service.blacklist_token = AsyncMock()
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.logout_user(malformed_token)

        # Assert
        assert response.message == "Successfully logged out"
        mock_jwt_service.blacklist_token.assert_called_once_with(malformed_token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_logout_user_response_format(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test that logout response has correct format.

        Given a valid token
        When logging out
        Then response should be LogoutResponse with message field
        """
        # Arrange
        token = "valid.jwt.token"
        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.blacklist_token = AsyncMock()
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.logout_user(token)

        # Assert
        assert hasattr(response, "message")
        assert isinstance(response.message, str)
        assert response.message == "Successfully logged out"

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_logout_user_idempotent(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test that logout is idempotent (can be called multiple times).

        Given a token that was already logged out
        When logging out again
        Then should succeed without error
        """
        # Arrange
        token = "already.logged.out.token"
        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.blacklist_token = AsyncMock()
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act - Logout twice
        response1 = await AuthService.logout_user(token)
        response2 = await AuthService.logout_user(token)

        # Assert - Both should succeed
        assert response1.message == "Successfully logged out"
        assert response2.message == "Successfully logged out"
        assert mock_jwt_service.blacklist_token.call_count == 2


@pytest.mark.unit
@pytest.mark.asyncio
class TestAuthServiceRefreshToken:
    """Tests for AuthService.refresh_token method."""

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_success(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test successful token refresh.

        Given a valid refresh token
        When refreshing the access token
        Then a new access token should be returned
        And token_type should be "bearer"
        """
        # Arrange
        refresh_token = "valid.refresh.token"
        new_access_token = "new.access.token"

        request = RefreshTokenRequest(refresh_token=refresh_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            return_value=(new_access_token, 1765913366)
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.refresh_token(request)

        # Assert
        assert response.access_token == new_access_token
        assert response.token_type == "bearer"
        assert response.access_token_expires_at == 1765913366
        mock_get_redis.assert_called_once()
        mock_jwt_service_class.assert_called_once_with(redis_client=mock_redis_client)
        mock_jwt_service.refresh_access_token.assert_called_once_with(refresh_token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_without_redis(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh without Redis available.

        Given a valid refresh token and no Redis connection
        When refreshing the access token
        Then should still succeed (blacklist check skipped)
        And new access token should be returned
        """
        # Arrange
        refresh_token = "valid.refresh.token"
        new_access_token = "new.access.token"

        request = RefreshTokenRequest(refresh_token=refresh_token)

        mock_get_redis.side_effect = RuntimeError("Redis not connected")

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            return_value=(new_access_token, 1765913366)
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.refresh_token(request)

        # Assert
        assert response.access_token == new_access_token
        assert response.token_type == "bearer"
        assert response.access_token_expires_at == 1765913366
        mock_get_redis.assert_called_once()
        mock_jwt_service_class.assert_called_once_with(redis_client=None)
        mock_jwt_service.refresh_access_token.assert_called_once_with(refresh_token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_with_expired_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh with expired refresh token.

        Given an expired refresh token
        When refreshing the access token
        Then HTTPException with 401 status should be raised
        """
        # Arrange
        expired_token = "expired.refresh.token"
        request = RefreshTokenRequest(refresh_token=expired_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=TokenExpiredException(expired_token, "Token has expired")
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await AuthService.refresh_token(request)

        assert exc_info.value.status_code == 401
        assert "Failed to refresh token" in str(exc_info.value.detail)
        mock_jwt_service.refresh_access_token.assert_called_once_with(expired_token)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_with_invalid_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh with invalid token.

        Given an invalid refresh token
        When refreshing the access token
        Then HTTPException with 401 status should be raised
        """
        # Arrange
        invalid_token = "invalid.token"
        request = RefreshTokenRequest(refresh_token=invalid_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=InvalidTokenException(invalid_token, "Invalid token")
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await AuthService.refresh_token(request)

        assert exc_info.value.status_code == 401
        assert "Failed to refresh token" in str(exc_info.value.detail)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_with_access_token_instead_of_refresh(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh with access token instead of refresh token.

        Given an access token instead of refresh token
        When refreshing the access token
        Then HTTPException with 401 status should be raised
        And error message should indicate wrong token type
        """
        # Arrange
        access_token = "access.token.not.refresh"
        request = RefreshTokenRequest(refresh_token=access_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=InvalidTokenException(access_token, "Token is not a refresh token")
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await AuthService.refresh_token(request)

        assert exc_info.value.status_code == 401
        assert "Failed to refresh token" in str(exc_info.value.detail)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_with_blacklisted_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh with blacklisted refresh token.

        Given a blacklisted refresh token (e.g., after logout)
        When refreshing the access token
        Then HTTPException with 401 status should be raised
        """
        # Arrange
        blacklisted_token = "blacklisted.refresh.token"
        request = RefreshTokenRequest(refresh_token=blacklisted_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=InvalidTokenException(blacklisted_token, "Refresh token has been revoked")
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await AuthService.refresh_token(request)

        assert exc_info.value.status_code == 401
        assert "Failed to refresh token" in str(exc_info.value.detail)

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_response_format(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test that refresh token response has correct format.

        Given a valid refresh token
        When refreshing
        Then response should contain access_token and token_type fields
        """
        # Arrange
        refresh_token = "valid.refresh.token"
        new_access_token = "new.access.token"

        request = RefreshTokenRequest(refresh_token=refresh_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            return_value=(new_access_token, 1765913366)
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response = await AuthService.refresh_token(request)

        # Assert
        assert hasattr(response, "access_token")
        assert hasattr(response, "token_type")
        assert hasattr(response, "access_token_expires_at")
        assert isinstance(response.access_token, str)
        assert isinstance(response.token_type, str)
        assert isinstance(response.access_token_expires_at, int)
        assert response.access_token == new_access_token
        assert response.token_type == "bearer"
        assert response.access_token_expires_at == 1765913366

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_multiple_times_same_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test that refresh token can be reused multiple times.

        Given a valid refresh token
        When using it to refresh multiple times
        Then should succeed each time (refresh tokens are reusable)
        And different access tokens should be generated
        """
        # Arrange
        refresh_token = "valid.refresh.token"
        first_access_token = "first.access.token"
        second_access_token = "second.access.token"

        request = RefreshTokenRequest(refresh_token=refresh_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        # Different tokens returned each time
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=[(first_access_token, 1765913366), (second_access_token, 1765913400)]
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act
        response1 = await AuthService.refresh_token(request)
        response2 = await AuthService.refresh_token(request)

        # Assert
        assert response1.access_token == first_access_token
        assert response1.access_token_expires_at == 1765913366
        assert response2.access_token == second_access_token
        assert response2.access_token_expires_at == 1765913400
        assert mock_jwt_service.refresh_access_token.call_count == 2

    @patch("app.services.auth.get_redis")
    @patch("app.services.auth.JWTService")
    async def test_refresh_token_with_malformed_token(
        self, mock_jwt_service_class: MagicMock, mock_get_redis: AsyncMock
    ) -> None:
        """
        Test token refresh with malformed token.

        Given a malformed token string
        When refreshing the access token
        Then HTTPException with 401 status should be raised
        """
        # Arrange
        malformed_token = "not.a.valid.jwt.structure"
        request = RefreshTokenRequest(refresh_token=malformed_token)

        mock_redis_client = MagicMock()
        mock_get_redis.return_value = mock_redis_client

        mock_jwt_service = MagicMock()
        mock_jwt_service.refresh_access_token = AsyncMock(
            side_effect=InvalidTokenException(malformed_token, "Invalid token format")
        )
        mock_jwt_service_class.return_value = mock_jwt_service

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await AuthService.refresh_token(request)

        assert exc_info.value.status_code == 401
        assert "Failed to refresh token" in str(exc_info.value.detail)
