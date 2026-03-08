"""
Authentication routes for kifekwa framework.

This module contains API endpoints for authentication operations
including user registration, login, logout, and token management.
"""

from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, status

from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
)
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
    description="Create a new user account with email, username, and password",
    responses={
        201: {
            "description": "User registered successfully",
            "model": RegisterResponse,
        },
        400: {
            "description": "Validation error - email or username already exists",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "field": "email",
                            "message": "Email 'john@example.com' is already registered",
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

    Creates a new user account with the provided credentials.
    Validates email and username uniqueness, hashes the password,
    and stores the user in the database.

    Parameters
    ----------
    request : RegisterRequest
        Registration request containing email, username, and password.

    Returns
    -------
    RegisterResponse
        User information and success message.

    Raises
    ------
    ValidationException (400)
        If email or username already exists.
    HTTPException (500)
        If user creation fails.

    Examples
    --------
    Request body:
    ```json
    {
        "email": "john@example.com",
        "username": "john_doe",
        "password": "SecurePass123!"
    }
    ```

    Response:
    ```json
    {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "john@example.com",
        "username": "john_doe",
        "message": "User registered successfully"
    }
    ```

    Notes
    -----
    - Email is automatically converted to lowercase
    - Password is hashed using bcrypt before storage
    - User is created with USER role by default
    - User becomes self-owned (owner_id = user.id)
    """
    return await AuthService.register_user(request)


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Login user",
    description=(
        "Authenticate user with email/username and password, " "returns access and refresh tokens"
    ),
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
                        "detail": "Invalid email/username or password",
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

    Accepts either email or username as identifier.
    Verifies credentials and generates JWT tokens for API access.

    Parameters
    ----------
    request : LoginRequest
        Login request containing identifier (email or username) and password.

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
    Request body (with email):
    ```json
    {
        "identifier": "john@example.com",
        "password": "SecurePass123!"
    }
    ```

    Request body (with username):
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
            "email": "john@example.com",
            "username": "john_doe",
            "role": "user",
            "email_verified": false
        }
    }
    ```

    Notes
    -----
    - Accepts both email and username as identifier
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
    - Access token contains same user claims: user_id, email, role, username
    - This is the standard OAuth2 token refresh flow
    """
    return await AuthService.refresh_token(request)
