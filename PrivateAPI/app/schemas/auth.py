"""
Authentication schemas for kifekwa framework.

This module contains Pydantic schemas for authentication endpoints
including registration, login, and token management.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """
    Request schema for user registration.

    Parameters
    ----------
    username : str
        User's username. Must be unique, 3-30 characters,
        alphanumeric and underscores only.
    password : str
        Plain text password. Minimum 8 characters, maximum 128.
        Will be hashed before storage.
    display_name : str | None
        Optional display name for UI. Falls back to username if not provided.

    Examples
    --------
    >>> request = RegisterRequest(
    ...     username="john_doe", password="MySecurePass123!", display_name="John Doe"
    ... )
    """

    username: str = Field(
        ...,
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Username (unique, alphanumeric and underscores only)",
        examples=["john_doe", "alice123"],
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password (8-128 characters)",
        examples=["MySecurePassword123!"],
    )

    display_name: str | None = Field(
        default=None,
        max_length=50,
        description="Optional display name for UI",
        examples=["John Doe", "Alice"],
    )


class RegisterResponse(BaseModel):
    """
    Response schema for successful user registration.

    Parameters
    ----------
    id : str
        User's UUID as string.
    username : str
        User's username.
    recovery_code : str
        One-time recovery code (format XXXX-XXXX). Must be saved by the user.
        This code is displayed ONLY ONCE and cannot be retrieved later.
    message : str
        Success message.

    Examples
    --------
    >>> response = RegisterResponse(
    ...     id="550e8400-e29b-41d4-a716-446655440000",
    ...     username="john_doe",
    ...     recovery_code="A3B7-K9M2",
    ...     message="User registered successfully",
    ... )
    """

    id: str = Field(
        ...,
        description="User's unique identifier (UUID)",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )

    username: str = Field(
        ...,
        description="User's username",
        examples=["john_doe"],
    )

    recovery_code: str = Field(
        ...,
        description="One-time recovery code (XXXX-XXXX). Save it securely!",
        examples=["A3B7-K9M2"],
    )

    message: str = Field(
        default="User registered successfully",
        description="Success message",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "username": "john_doe",
                "recovery_code": "A3B7-K9M2",
                "message": "User registered successfully",
            }
        }
    }


class LoginRequest(BaseModel):
    """
    Request schema for user login.

    Parameters
    ----------
    identifier : str
        User's username for authentication.
    password : str
        User's password.

    Examples
    --------
    >>> request = LoginRequest(identifier="john_doe", password="MySecurePass123!")
    """

    identifier: str = Field(
        ...,
        min_length=3,
        description="Username",
        examples=["john_doe", "alice123"],
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password",
        examples=["MySecurePassword123!"],
    )


class LoginResponse(BaseModel):
    """
    Response schema for successful login.

    Parameters
    ----------
    access_token : str
        JWT access token for API authentication.
    refresh_token : str
        JWT refresh token for obtaining new access tokens.
    token_type : str
        Token type (always "bearer").
    access_token_expires_at : int
        Unix timestamp when the access token expires.
    refresh_token_expires_at : int
        Unix timestamp when the refresh token expires.
    user : dict
        User information.

    Examples
    --------
    >>> response = LoginResponse(
    ...     access_token="eyJhbGciOiJIUzI1NiIs...",
    ...     refresh_token="eyJhbGciOiJIUzI1NiIs...",
    ...     token_type="bearer",
    ...     access_token_expires_at=1765913366,
    ...     refresh_token_expires_at=1766516366,
    ...     user={
    ...         "id": "550e8400-e29b-41d4-a716-446655440000",
    ...         "username": "john_doe",
    ...         "role": "user",
    ...     },
    ... )
    """

    access_token: str = Field(
        ...,
        description="JWT access token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )

    refresh_token: str = Field(
        ...,
        description="JWT refresh token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )

    token_type: str = Field(
        default="bearer",
        description="Token type",
        examples=["bearer"],
    )

    access_token_expires_at: int = Field(
        ...,
        description="Unix timestamp when the access token expires",
        examples=[1765913366],
    )

    refresh_token_expires_at: int = Field(
        ...,
        description="Unix timestamp when the refresh token expires",
        examples=[1766516366],
    )

    user: dict[str, Any] = Field(
        ...,
        description="User information",
        examples=[
            {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "username": "john_doe",
                "role": "user",
            }
        ],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "access_token_expires_at": 1765913366,
                "refresh_token_expires_at": 1766516366,
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "username": "john_doe",
                    "role": "user",
                },
            }
        }
    }


class LogoutResponse(BaseModel):
    """
    Response schema for successful logout.

    Parameters
    ----------
    message : str
        Success message.

    Examples
    --------
    >>> response = LogoutResponse(message="Successfully logged out")
    """

    message: str = Field(
        default="Successfully logged out",
        description="Success message",
        examples=["Successfully logged out"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Successfully logged out",
            }
        }
    }


class RefreshTokenRequest(BaseModel):
    """
    Request schema for refreshing access token.

    Parameters
    ----------
    refresh_token : str
        Valid JWT refresh token obtained from login.

    Examples
    --------
    >>> request = RefreshTokenRequest(
    ...     refresh_token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    ... )
    """

    refresh_token: str = Field(
        ...,
        min_length=1,
        description="JWT refresh token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            }
        }
    }


class RefreshTokenResponse(BaseModel):
    """
    Response schema for successful token refresh.

    Parameters
    ----------
    access_token : str
        New JWT access token.
    token_type : str
        Token type (always "bearer").
    access_token_expires_at : int
        Unix timestamp when the access token expires.

    Examples
    --------
    >>> response = RefreshTokenResponse(
    ...     access_token="eyJhbGciOiJIUzI1NiIs...",
    ...     token_type="bearer",
    ...     access_token_expires_at=1765913366,
    ... )
    """

    access_token: str = Field(
        ...,
        description="New JWT access token",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )

    token_type: str = Field(
        default="bearer",
        description="Token type",
        examples=["bearer"],
    )

    access_token_expires_at: int = Field(
        ...,
        description="Unix timestamp when the access token expires",
        examples=[1765913366],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "access_token_expires_at": 1765913366,
            }
        }
    }


class ProfileUpdateRequest(BaseModel):
    """
    Request schema for updating user profile.

    Allows updating display_name and password. When changing password,
    current_password is required for verification.

    Parameters
    ----------
    display_name : str | None
        New display name for the user (max 50 characters).
    current_password : str | None
        Current password (required when changing password).
    new_password : str | None
        New password (8-128 characters).

    Examples
    --------
    >>> # Update display name only
    >>> request = ProfileUpdateRequest(display_name="John Doe")
    >>>
    >>> # Change password
    >>> request = ProfileUpdateRequest(
    ...     current_password="OldSecurePass123!",
    ...     new_password="NewSecurePass456!",
    ... )
    """

    display_name: str | None = Field(
        default=None,
        max_length=50,
        description="New display name for UI",
        examples=["John Doe", "Alice"],
    )

    current_password: str | None = Field(
        default=None,
        min_length=8,
        max_length=128,
        description="Current password (required when changing password)",
        examples=["OldSecurePass123!"],
    )

    new_password: str | None = Field(
        default=None,
        min_length=8,
        max_length=128,
        description="New password (8-128 characters)",
        examples=["NewSecurePass456!"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "display_name": "John Doe",
                "current_password": "OldSecurePass123!",
                "new_password": "NewSecurePass456!",
            }
        }
    }


class RecoverRequest(BaseModel):
    """
    Request schema for account recovery via recovery code.

    This endpoint allows users who have lost their password to reset it
    using the recovery code they saved at registration.

    Parameters
    ----------
    username : str
        User's username (3-30 characters, alphanumeric and underscores only).
    recovery_code : str
        Recovery code received at registration (format XXXX-XXXX).
    new_password : str
        New password to set (8-128 characters).

    Examples
    --------
    >>> request = RecoverRequest(
    ...     username="john_doe",
    ...     recovery_code="A3B7-K9M2",
    ...     new_password="NewSecurePass123!",
    ... )
    """

    username: str = Field(
        ...,
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Username (unique, alphanumeric and underscores only)",
        examples=["john_doe", "alice123"],
    )

    recovery_code: str = Field(
        ...,
        min_length=9,
        max_length=9,
        pattern=r"^[A-Z0-9]{4}-[A-Z0-9]{4}$",
        description="Recovery code in format XXXX-XXXX",
        examples=["A3B7-K9M2"],
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (8-128 characters)",
        examples=["NewSecurePass123!"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "username": "john_doe",
                "recovery_code": "A3B7-K9M2",
                "new_password": "NewSecurePass123!",
            }
        }
    }


class RecoverResponse(BaseModel):
    """
    Response schema for successful account recovery.

    After a successful password reset, a NEW recovery code is generated.
    The user MUST save this new code as the old one is now invalidated.

    Parameters
    ----------
    message : str
        Success message.
    new_recovery_code : str
        New recovery code to save (format XXXX-XXXX).
        This code is displayed ONLY ONCE and replaces the previous code.

    Examples
    --------
    >>> response = RecoverResponse(
    ...     message="Password reset successfully",
    ...     new_recovery_code="X7Y9-Z2W4",
    ... )
    """

    message: str = Field(
        default="Password reset successfully",
        description="Success message",
        examples=["Password reset successfully"],
    )

    new_recovery_code: str = Field(
        ...,
        description="New recovery code (XXXX-XXXX). Save it securely! The old code is now invalid.",
        examples=["X7Y9-Z2W4"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Password reset successfully",
                "new_recovery_code": "X7Y9-Z2W4",
            }
        }
    }
