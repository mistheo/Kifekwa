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
from app.core.security import generate_recovery_code, hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    ProfileUpdateRequest,
    RecoverRequest,
    RecoverResponse,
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
        1. Validates username uniqueness
        2. Hashes the password
        3. Generates and hashes recovery code
        4. Creates user in database
        5. Returns registration response with recovery code (displayed once)

        Parameters
        ----------
        request : RegisterRequest
            Registration request containing username, password, and optional display_name.

        Returns
        -------
        RegisterResponse
            Response containing user info and recovery code (displayed ONCE).

        Raises
        ------
        ValidationException
            If username already exists.
        HTTPException
            If user creation fails.

        Examples
        --------
        >>> request = RegisterRequest(
        ...     username="john_doe", password="SecurePass123!", display_name="John"
        ... )
        >>> response = await AuthService.register_user(request)
        >>> print(response.recovery_code)
        'A3B7-K9M2'

        Notes
        -----
        - No email required (username-based authentication)
        - Password is hashed using bcrypt before storage
        - Recovery code is generated, hashed, and stored
        - Recovery code is returned in plain text ONCE (save it!)
        - User is created with USER role by default
        - User becomes self-owned after creation (owner_id = user.id)
        """
        # Validate username uniqueness
        if await User.username_exists(request.username):
            raise ValidationException(
                field_name="username",
                reason=f"Username '{request.username}' is already taken",
            )

        # Hash the password
        hashed_password = hash_password(request.password)

        # Generate recovery code and hash it for storage
        recovery_code = generate_recovery_code()  # Format: "A3B7-K9M2"
        # Hash without hyphen for consistent verification later
        recovery_code_hash = hash_password(recovery_code.replace("-", ""))

        # Create user instance with a placeholder ObjectId for created_by
        # This is required by BaseFastForgeDocument but will be updated after insert
        placeholder_id = PydanticObjectId()

        user = User(
            username=request.username,
            hashed_password=hashed_password,
            display_name=request.display_name,
            recovery_code_hash=recovery_code_hash,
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

        # Return response with recovery code (displayed ONCE)
        return RegisterResponse(
            id=str(user.public_id),  # Use public_id UUID from BaseFastForgeDocument
            username=user.username,
            recovery_code=recovery_code,  # Plain text, save it!
            message="User registered successfully",
        )

    @staticmethod
    async def login_user(request: LoginRequest) -> LoginResponse:
        """
        Authenticate a user and generate access and refresh tokens.

        This method performs the following steps:
        1. Finds user by username
        2. Verifies password
        3. Generates access and refresh tokens
        4. Updates last login timestamp
        5. Returns tokens and user info

        Parameters
        ----------
        request : LoginRequest
            Login request containing identifier (username) and password.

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
        >>> request = LoginRequest(identifier="john_doe", password="MySecurePass123!")
        >>> response = await AuthService.login_user(request)
        >>> print(response.access_token)
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'

        Notes
        -----
        - Identifier is the username (no email in Kifekwa)
        - Password is verified using bcrypt
        - Tokens are signed with JWT
        - Last login timestamp is updated
        - User must be active (is_active=True)
        """
        # Find user by username
        user = await User.find_by_username(request.identifier)

        if not user:
            raise InvalidCredentialsException(message="Invalid username or password")

        # Verify password
        if not verify_password(request.password, user.hashed_password):
            raise InvalidCredentialsException(message="Invalid username or password")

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
                role=user.role.value,
                username=user.username,
            )

            refresh_token, refresh_token_expires_at = await jwt_service.create_refresh_token(
                user_id=str(user.id),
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
            "username": user.username,
            "role": user.role.value,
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

    @staticmethod
    async def get_current_user_profile(user_id: str) -> User:
        """
        Get the current user's profile from the database.

        Parameters
        ----------
        user_id : str
            The MongoDB ObjectId of the user as a string.

        Returns
        -------
        User
            The user document.

        Raises
        ------
        HTTPException (404)
            If user is not found or inactive.

        Examples
        --------
        >>> user = await AuthService.get_current_user_profile("507f1f77bcf86cd799439011")
        >>> print(user.username)
        'john_doe'
        """
        user = await User.find_one(
            User.id == PydanticObjectId(user_id),
            User.is_active == True,  # noqa: E712
        )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        return user

    @staticmethod
    async def update_profile(user_id: str, request: ProfileUpdateRequest) -> User:
        """
        Update the current user's profile.

        Allows updating display_name and password. When changing password,
        the current password must be provided and verified.

        Parameters
        ----------
        user_id : str
            The MongoDB ObjectId of the user as a string.
        request : ProfileUpdateRequest
            The update request containing optional display_name,
            current_password, and new_password.

        Returns
        -------
        User
            The updated user document.

        Raises
        ------
        HTTPException (400)
            If new_password is provided without current_password,
            or if current_password is incorrect.
        HTTPException (404)
            If user is not found.

        Examples
        --------
        >>> request = ProfileUpdateRequest(display_name="John Doe")
        >>> user = await AuthService.update_profile("507f1f77bcf86cd799439011", request)
        >>> print(user.display_name)
        'John Doe'

        Notes
        -----
        - display_name can be updated independently
        - Changing password requires current_password verification
        - Password is hashed before storage
        """
        # Get the user
        user = await AuthService.get_current_user_profile(user_id)

        # Track if any changes were made
        changes_made = False

        # Update display_name if provided
        if request.display_name is not None:
            user.display_name = request.display_name
            changes_made = True

        # Handle password change
        if request.new_password is not None:
            # Require current password for verification
            if request.current_password is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is required to change password",
                )

            # Verify current password
            if not verify_password(request.current_password, user.hashed_password):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect",
                )

            # Hash and set new password
            user.hashed_password = hash_password(request.new_password)
            changes_made = True

        # Save changes if any were made
        if changes_made:
            try:
                await user.save()
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to update profile: {e!s}",
                ) from e

        return user

    @staticmethod
    async def recover_account(request: RecoverRequest) -> RecoverResponse:
        """
        Recover account by resetting password using recovery code.

        This method performs the following steps:
        1. Finds user by username
        2. Verifies recovery code against stored hash
        3. Hashes and sets new password
        4. Generates new recovery code and stores its hash
        5. Returns new recovery code (displayed once)

        Parameters
        ----------
        request : RecoverRequest
            Recovery request containing username, recovery_code, and new_password.

        Returns
        -------
        RecoverResponse
            Response containing success message and new recovery code.

        Raises
        ------
        InvalidCredentialsException
            If username not found or recovery code is invalid.
        HTTPException
            If database update fails.

        Examples
        --------
        >>> request = RecoverRequest(
        ...     username="john_doe",
        ...     recovery_code="A3B7-K9M2",
        ...     new_password="NewSecurePass123!",
        ... )
        >>> response = await AuthService.recover_account(request)
        >>> print(response.new_recovery_code)
        'X7Y9-Z2W4'

        Notes
        -----
        - Recovery code is verified without hyphen (consistent with storage)
        - A NEW recovery code is generated after successful recovery
        - Old recovery code becomes invalid
        - Generic error message prevents username enumeration
        - User must save the new recovery code securely
        """
        # Find user by username
        user = await User.find_by_username(request.username)

        if not user:
            # Use generic message to prevent username enumeration
            raise InvalidCredentialsException(message="Invalid username or recovery code")

        # Check if user is active
        if not user.is_active:
            raise InvalidCredentialsException(message="Account is deactivated")

        # Check if user has a recovery code set
        if not user.recovery_code_hash:
            raise InvalidCredentialsException(message="Invalid username or recovery code")

        # Verify recovery code (without hyphen, consistent with how it was stored)
        code_without_hyphen = request.recovery_code.replace("-", "")
        if not verify_password(code_without_hyphen, user.recovery_code_hash):
            raise InvalidCredentialsException(message="Invalid username or recovery code")

        # Hash and set new password
        user.hashed_password = hash_password(request.new_password)

        # Generate new recovery code and hash it for storage
        new_recovery_code = generate_recovery_code()
        user.recovery_code_hash = hash_password(new_recovery_code.replace("-", ""))

        # Save changes
        try:
            await user.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to reset password: {e!s}",
            ) from e

        # Return success with new recovery code
        return RecoverResponse(
            message="Password reset successfully",
            new_recovery_code=new_recovery_code,
        )
