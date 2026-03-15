"""
Authentication routes for kifekwa framework.

This module contains API endpoints for authentication operations
including user registration, login, logout, and token management.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.core.context.types import UserContext
from app.core.deps import get_required_user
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
from app.schemas.user import UserMeResponse
from app.services.auth import AuthService

# Constants
AUTHORIZATION_HEADER_PARTS_EXPECTED = 2

# Create router with auth prefix
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with username and password (no email required)",
    responses={
        201: {
            "description": "User registered successfully with recovery code",
            "model": RegisterResponse,
        },
        400: {
            "description": "Validation error - username already exists",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "field": "username",
                            "message": "Username 'john_doe' is already taken",
                        }
                    }
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {"example": {"detail": "Failed to create user: Database error"}}
            },
        },
    },
)
async def register(request: RegisterRequest) -> RegisterResponse:
    """
    Register a new user.

    Creates a new user account with username and password.
    No email is required - Kifekwa uses username-based authentication.
    A recovery code is generated and returned ONCE for account recovery.

    Parameters
    ----------
    request : RegisterRequest
        Registration request containing username, password, and optional display_name.

    Returns
    -------
    RegisterResponse
        User information, recovery code (save it!), and success message.

    Raises
    ------
    ValidationException (400)
        If username already exists.
    HTTPException (500)
        If user creation fails.

    Examples
    --------
    Request body:
    ```json
    {
        "username": "john_doe",
        "password": "SecurePass123!",
        "display_name": "John Doe"
    }
    ```

    Response:
    ```json
    {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "username": "john_doe",
        "recovery_code": "A3B7-K9M2",
        "message": "User registered successfully"
    }
    ```

    Notes
    -----
    - No email required (username-based authentication)
    - Password is hashed using bcrypt before storage
    - Recovery code is displayed ONCE - save it securely!
    - User is created with USER role by default
    - User becomes self-owned (owner_id = user.id)
    """
    return await AuthService.register_user(request)


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Login user",
    description="Authenticate user with username and password, returns access and refresh tokens",
    responses={
        200: {
            "description": "Login successful",
            "model": LoginResponse,
        },
        401: {
            "description": "Invalid credentials",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid username or password",
                    }
                }
            },
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "type": "string_too_short",
                                "loc": ["body", "password"],
                                "msg": "String should have at least 8 characters",
                            }
                        ]
                    }
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {"application/json": {"example": {"detail": "Failed to generate tokens"}}},
        },
    },
)
async def login(request: LoginRequest) -> LoginResponse:
    """
    Authenticate a user and return access and refresh tokens.

    Verifies username and password, then generates JWT tokens for API access.

    Parameters
    ----------
    request : LoginRequest
        Login request containing identifier (username) and password.

    Returns
    -------
    LoginResponse
        Access token, refresh token, and user information.

    Raises
    ------
    InvalidCredentialsException (401)
        If credentials are invalid or account is deactivated.
    HTTPException (500)
        If token generation fails.

    Examples
    --------
    Request body:
    ```json
    {
        "identifier": "john_doe",
        "password": "SecurePass123!"
    }
    ```

    Response:
    ```json
    {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "token_type": "bearer",
        "user": {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "username": "john_doe",
            "role": "user"
        }
    }
    ```

    Notes
    -----
    - Identifier is the username (no email in Kifekwa)
    - Password is verified using bcrypt
    - Access token expires in 30 minutes (default)
    - Refresh token expires in 7 days (default)
    - Last login timestamp is updated on successful login
    - User must be active (is_active=True)
    """
    return await AuthService.login_user(request)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="Logout user",
    description="Revoke the current access token and invalidate the session",
    responses={
        200: {
            "description": "Logout successful",
            "model": LogoutResponse,
        },
        401: {
            "description": "Missing or invalid authorization header",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Authorization header missing or invalid format",
                    }
                }
            },
        },
    },
)
async def logout(authorization: str = Header(..., description="Bearer token")) -> LogoutResponse:
    """
    Logout user by revoking their access token.

    Adds the provided access token to the blacklist (Redis), preventing
    it from being used for further authenticated requests until expiration.

    Parameters
    ----------
    authorization : str
        Authorization header containing Bearer token.
        Format: "Bearer <token>"

    Returns
    -------
    LogoutResponse
        Success message confirming logout.

    Raises
    ------
    HTTPException (401)
        If authorization header is missing or malformed.

    Examples
    --------
    Request headers:
    ```
    Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
    ```

    Response:
    ```json
    {
        "message": "Successfully logged out"
    }
    ```

    Notes
    -----
    - Token must be in format: "Bearer <token>"
    - Token is blacklisted in Redis until its natural expiration
    - After logout, user must login again to get a new token
    - If Redis is unavailable, logout still succeeds (best-effort)
    - Blacklisted tokens are rejected by AuthenticationMiddleware
    """
    # Extract token from Authorization header
    parts = authorization.split()
    if len(parts) != AUTHORIZATION_HEADER_PARTS_EXPECTED or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing or invalid format",
        )

    token = parts[1]

    # Logout user by blacklisting token
    return await AuthService.logout_user(token)


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Generate a new access token using a valid refresh token",
    responses={
        200: {
            "description": "Token refreshed successfully",
            "model": RefreshTokenResponse,
        },
        401: {
            "description": "Invalid or expired refresh token",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Failed to refresh token: Token has expired",
                    }
                }
            },
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "type": "string_too_short",
                                "loc": ["body", "refresh_token"],
                                "msg": "String should have at least 1 character",
                            }
                        ]
                    }
                }
            },
        },
    },
)
async def refresh(request: RefreshTokenRequest) -> RefreshTokenResponse:
    """
    Refresh access token using a valid refresh token.

    This endpoint allows clients to obtain a new access token without
    requiring the user to log in again. The refresh token must be valid,
    not expired, and not blacklisted.

    Parameters
    ----------
    request : RefreshTokenRequest
        Request containing the refresh token.

    Returns
    -------
    RefreshTokenResponse
        New access token with same claims as original.

    Raises
    ------
    HTTPException (401)
        If refresh token is invalid, expired, blacklisted, or not a refresh token type.
    HTTPException (422)
        If request validation fails.

    Examples
    --------
    Request body:
    ```json
    {
        "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    }
    ```

    Response:
    ```json
    {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "token_type": "bearer"
    }
    ```

    Notes
    -----
    - Refresh token must be obtained from successful login (/auth/login)
    - Refresh token must not be expired (default: 7 days)
    - Refresh token must not be blacklisted (e.g., after logout)
    - New access token has standard expiration (default: 30 minutes)
    - Original refresh token remains valid and can be reused
    - Access token contains same user claims: user_id, username, role
    - This is the standard OAuth2 token refresh flow
    """
    return await AuthService.refresh_token(request)


@router.post(
    "/recover",
    response_model=RecoverResponse,
    status_code=status.HTTP_200_OK,
    summary="Recover account using recovery code",
    description="Reset password using the recovery code received at registration",
    responses={
        200: {
            "description": "Password reset successfully with new recovery code",
            "model": RecoverResponse,
        },
        401: {
            "description": "Invalid username or recovery code",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid username or recovery code",
                    }
                }
            },
        },
        422: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "type": "string_pattern_mismatch",
                                "loc": ["body", "recovery_code"],
                                "msg": "String should match pattern '^[A-Z0-9]{4}-[A-Z0-9]{4}$'",
                            }
                        ]
                    }
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {"detail": "Failed to reset password: Database error"}
                }
            },
        },
    },
)
async def recover(request: RecoverRequest) -> RecoverResponse:
    """
    Recover account by resetting password with recovery code.

    This endpoint allows users to reset their password using the recovery code
    they received at registration. Since Kifekwa uses no email, this is the
    only way to recover a forgotten password.

    Parameters
    ----------
    request : RecoverRequest
        Recovery request containing username, recovery_code, and new_password.

    Returns
    -------
    RecoverResponse
        Success message and a NEW recovery code (save it!).

    Raises
    ------
    InvalidCredentialsException (401)
        If username not found or recovery code is invalid.
    HTTPException (422)
        If request validation fails.
    HTTPException (500)
        If password reset fails.

    Examples
    --------
    Request body:
    ```json
    {
        "username": "john_doe",
        "recovery_code": "A3B7-K9M2",
        "new_password": "NewSecurePass123!"
    }
    ```

    Response:
    ```json
    {
        "message": "Password reset successfully",
        "new_recovery_code": "X7Y9-Z2W4"
    }
    ```

    Notes
    -----
    - Recovery code format: XXXX-XXXX (uppercase letters and digits)
    - A NEW recovery code is generated after successful recovery
    - The old recovery code becomes invalid immediately
    - Save the new recovery code securely - it's displayed ONLY ONCE
    - Generic error message prevents username enumeration
    - Rate limited: 5 requests/minute on /api/auth/* endpoints
    """
    return await AuthService.recover_account(request)


@router.get(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Retrieve the profile of the currently authenticated user",
    responses={
        200: {
            "description": "Current user profile",
            "model": UserMeResponse,
        },
        401: {
            "description": "Not authenticated",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Authentication required",
                    }
                }
            },
        },
    },
)
async def get_me(
    user: Annotated[UserContext, Depends(get_required_user)],
) -> UserMeResponse:
    """
    Get the profile of the currently authenticated user.

    Returns the full profile information including notification preferences.

    Parameters
    ----------
    user : UserContext
        The authenticated user from dependency injection.

    Returns
    -------
    UserMeResponse
        The current user's profile information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.

    Examples
    --------
    Request headers:
    ```
    Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
    ```

    Response:
    ```json
    {
        "public_id": "550e8400-e29b-41d4-a716-446655440000",
        "username": "john_doe",
        "display_name": "John Doe",
        "role": "user",
        "preferred_color": "#4F46E5",
        "notification_preferences": {...},
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-20T14:45:00Z",
        "last_login_at": "2024-01-20T14:45:00Z"
    }
    ```
    """
    # Get full user profile from database
    full_user = await AuthService.get_current_user_profile(user.id)

    # Return user profile using UserMeResponse schema
    return UserMeResponse.model_validate(full_user)


@router.patch(
    "/me",
    response_model=UserMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Update display_name and/or password of the current user",
    responses={
        200: {
            "description": "Profile updated successfully",
            "model": UserMeResponse,
        },
        400: {
            "description": "Validation error",
            "content": {
                "application/json": {
                    "examples": {
                        "password_required": {
                            "summary": "Current password required",
                            "value": {"detail": "Current password is required to change password"},
                        },
                        "password_incorrect": {
                            "summary": "Current password incorrect",
                            "value": {"detail": "Current password is incorrect"},
                        },
                    }
                }
            },
        },
        401: {
            "description": "Not authenticated",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Authentication required",
                    }
                }
            },
        },
    },
)
async def update_me(
    request: ProfileUpdateRequest,
    user: Annotated[UserContext, Depends(get_required_user)],
) -> UserMeResponse:
    """
    Update the profile of the currently authenticated user.

    Allows updating display_name and password. When changing password,
    the current password must be provided for verification.

    Parameters
    ----------
    request : ProfileUpdateRequest
        The update request containing optional display_name,
        current_password, and new_password.
    user : UserContext
        The authenticated user from dependency injection.

    Returns
    -------
    UserMeResponse
        The updated user's profile information.

    Raises
    ------
    HTTPException (400)
        If new_password is provided without current_password,
        or if current_password is incorrect.
    HTTPException (401)
        If user is not authenticated.

    Examples
    --------
    Update display name:
    ```json
    {
        "display_name": "John Doe"
    }
    ```

    Change password:
    ```json
    {
        "current_password": "OldSecurePass123!",
        "new_password": "NewSecurePass456!"
    }
    ```

    Notes
    -----
    - display_name can be updated independently
    - Changing password requires current_password verification
    - Password changes take effect immediately
    """
    # Update profile via service
    updated_user = await AuthService.update_profile(user.id, request)

    # Return updated profile
    return UserMeResponse.model_validate(updated_user)
