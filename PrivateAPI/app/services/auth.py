"""
Authentication service for kifekwa framework.

This module provides business logic for authentication operations
including user registration, login, and token management.
"""

from __future__ import annotations

import contextlib
from typing import Any

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.config.redis import get_redis
from app.core.exceptions.auth import InvalidCredentialsException
from app.core.exceptions.validation import ValidationException
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
)
from app.services.jwt import JWTService


class AuthService:
    """
    Service class for authentication operations.

    Provides methods for user registration, login, and token management.
    All database operations and password hashing are handled internally.
    """

    @staticmethod
    async def register_user(request: RegisterRequest) -> RegisterResponse:
        """
        Register a new user in the system.

        This method performs the following steps:
        1. Validates email uniqueness
        2. Validates username uniqueness
        3. Hashes the password
        4. Creates user in database
        5. Returns registration response

        Parameters
        ----------
        request : RegisterRequest
            Registration request containing email, username, and password.

        Returns
        -------
        RegisterResponse
            Response containing user information and success message.

        Raises
        ------
        ValidationException
            If email or username already exists.
        HTTPException
            If user creation fails.

        Examples
        --------
        >>> request = RegisterRequest(
        ...     email="john@example.com", username="john_doe", password="SecurePass123!"
        ... )
        >>> response = await AuthService.register_user(request)
        >>> print(response.message)
        'User registered successfully'

        Notes
        -----
        - Email is converted to lowercase for consistency
        - Password is hashed using bcrypt before storage
        - User is created with USER role by default
        - User becomes self-owned after creation (owner_id = user.id)
        """
        # Validate email uniqueness
        if await User.email_exists(request.email):
            raise ValidationException(
                field_name="email",
                reason=f"Email '{request.email}' is already registered",
            )

        # Validate username uniqueness
        if await User.username_exists(request.username):
            raise ValidationException(
                field_name="username",
                reason=f"Username '{request.username}' is already taken",
            )

        # Hash the password
        hashed_password = hash_password(request.password)

        # Create user instance with a placeholder ObjectId for created_by
        # This is required by BaseFastForgeDocument but will be updated after insert
        placeholder_id = PydanticObjectId()

        user = User(
            email=request.email,
            username=request.username,
            hashed_password=hashed_password,
            role=UserRole.USER,
            created_by=placeholder_id,  # Temporary, will be updated to user.id
        )

        # Insert user into database
        # The User model's @after_event(Insert) hook will update owner_id = user.id
        try:
            await user.insert()
            # Update created_by to the user's own ID for self-registration
            user.created_by = user.id
            await user.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create user: {e!s}",
            ) from e

        # Return response
        return RegisterResponse(
            id=str(user.public_id),  # Use public_id UUID from BaseFastForgeDocument
            email=user.email,
            username=user.username,
            message="User registered successfully",
        )

    @staticmethod
    async def login_user(request: LoginRequest) -> LoginResponse:
        """
        Authenticate a user and generate access and refresh tokens.

        This method performs the following steps:
        1. Finds user by email or username
        2. Verifies password
        3. Generates access and refresh tokens
        4. Updates last login timestamp
        5. Returns tokens and user info

        Parameters
        ----------
        request : LoginRequest
            Login request containing identifier and password.

        Returns
        -------
        LoginResponse
            Response containing access token, refresh token, and user info.

        Raises
        ------
        InvalidCredentialsException
            If user not found or password is incorrect.
        HTTPException
            If token generation or database update fails.

        Examples
        --------
        >>> request = LoginRequest(
        ...     identifier="john@example.com", password="MySecurePass123!"
        ... )
        >>> response = await AuthService.login_user(request)
        >>> print(response.access_token)
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'

        Notes
        -----
        - Identifier can be email or username
        - Password is verified using bcrypt
        - Tokens are signed with JWT
        - Last login timestamp is updated
        - User must be active (is_active=True)
        """
        # Find user by email or username
        user = await User.find_by_email_or_username(request.identifier)

        if not user:
            raise InvalidCredentialsException(message="Invalid email/username or password")

        # Verify password
        if not verify_password(request.password, user.hashed_password):
            raise InvalidCredentialsException(message="Invalid email/username or password")

        # Check if user is active
        if not user.is_active:
            raise InvalidCredentialsException(message="Account is deactivated")

        # Initialize JWT service with Redis client
        try:
            redis_client = await get_redis()
        except (RuntimeError, Exception):
            # If Redis is not available, continue without it (blacklisting disabled)
            redis_client = None

        jwt_service = JWTService(redis_client=redis_client)

        # Generate access and refresh tokens
        try:
            access_token, access_token_expires_at = await jwt_service.create_access_token(
                user_id=str(user.id),
                email=user.email,
                role=user.role.value,
                username=user.username,
            )

            refresh_token, refresh_token_expires_at = await jwt_service.create_refresh_token(
                user_id=str(user.id),
                email=user.email,
                role=user.role.value,
                username=user.username,
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate tokens: {e!s}",
            ) from e

        # Update last login timestamp
        # Log error but don't fail login if timestamp update fails
        with contextlib.suppress(Exception):
            await user.update_last_login()

        # Prepare user data for response (exclude sensitive fields)
        user_data: dict[str, Any] = {
            "id": str(user.public_id),
            "email": user.email,
            "username": user.username,
            "role": user.role.value,
            "email_verified": user.email_verified,
        }

        # Return response with tokens and user info
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",  # nosec B106 - This is the standard OAuth2 token type, not a password
            access_token_expires_at=access_token_expires_at,
            refresh_token_expires_at=refresh_token_expires_at,
            user=user_data,
        )

    @staticmethod
    async def logout_user(token: str) -> LogoutResponse:
        """
        Logout a user by revoking their access token.

        This method performs the following steps:
        1. Initializes JWT service with Redis client
        2. Adds the access token to the blacklist
        3. Returns success response

        Parameters
        ----------
        token : str
            The JWT access token to revoke.

        Returns
        -------
        LogoutResponse
            Response containing success message.

        Examples
        --------
        >>> token = "eyJhbGciOiJIUzI1NiIs..."
        >>> response = await AuthService.logout_user(token)
        >>> print(response.message)
        'Successfully logged out'

        Notes
        -----
        - Token is added to Redis blacklist until its expiration
        - If Redis is unavailable, logout will still succeed (best-effort blacklisting)
        - The AuthenticationMiddleware checks blacklist on each request
        - User can obtain a new token by logging in again
        """
        # Initialize JWT service with Redis client
        try:
            redis_client = await get_redis()
        except (RuntimeError, Exception):
            # If Redis is not available, continue without it (blacklisting disabled)
            redis_client = None

        jwt_service = JWTService(redis_client=redis_client)

        # Add token to blacklist
        await jwt_service.blacklist_token(token)

        # Return success response
        return LogoutResponse(message="Successfully logged out")

    @staticmethod
    async def refresh_token(request: RefreshTokenRequest) -> RefreshTokenResponse:
        """
        Generate a new access token from a valid refresh token.

        This method performs the following steps:
        1. Initializes JWT service with Redis client
        2. Verifies the refresh token
        3. Checks if token is blacklisted
        4. Generates a new access token
        5. Returns new access token

        Parameters
        ----------
        request : RefreshTokenRequest
            Request containing the refresh token.

        Returns
        -------
        RefreshTokenResponse
            Response containing new access token.

        Raises
        ------
        InvalidTokenException
            If refresh token is invalid, expired, or not a refresh token type.
        HTTPException
            If token generation fails.

        Examples
        --------
        >>> request = RefreshTokenRequest(refresh_token="eyJhbGciOiJIUzI1NiIs...")
        >>> response = await AuthService.refresh_token(request)
        >>> print(response.access_token)
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'

        Notes
        -----
        - Refresh token must be valid and not expired
        - Refresh token must not be blacklisted
        - New access token has same claims as original (user_id, email, role, username)
        - Original refresh token remains valid for reuse
        - Access token expires based on JWT_ACCESS_TOKEN_EXPIRE_MINUTES setting
        """
        # Initialize JWT service with Redis client
        try:
            redis_client = await get_redis()
        except (RuntimeError, Exception):
            # If Redis is not available, continue without it (blacklisting disabled)
            redis_client = None

        jwt_service = JWTService(redis_client=redis_client)

        # Generate new access token from refresh token
        try:
            new_access_token, access_token_expires_at = await jwt_service.refresh_access_token(
                request.refresh_token
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Failed to refresh token: {e!s}",
            ) from e

        # Return response with new access token
        return RefreshTokenResponse(
            access_token=new_access_token,
            token_type="bearer",  # nosec B106 - This is the standard OAuth2 token type, not a password
            access_token_expires_at=access_token_expires_at,
        )
