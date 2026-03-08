"""
Authentication schemas for kifekwa framework.

This module contains Pydantic schemas for authentication endpoints
including registration, login, and token management.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """
    Request schema for user registration.

    Parameters
    ----------
    email : EmailStr
        User's email address. Must be unique and valid email format.
    username : str
        User's username. Must be unique, 3-50 characters,
        alphanumeric and underscores only.
    password : str
        Plain text password. Minimum 8 characters, maximum 128.
        Will be hashed before storage.

    Examples
    --------
    >>> request = RegisterRequest(
    ...     email="john@example.com", username="john_doe", password="MySecurePass123!"
    ... )
    """

    email: EmailStr = Field(
        ...,
        description="User's email address (must be unique)",
        examples=["john.doe@example.com"],
    )

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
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

    @field_validator("email", mode="before")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """
        Convert email to lowercase for consistency.

        Parameters
        ----------
        value : str
            The email value to normalize.

        Returns
        -------
        str
            Lowercase email address.
        """
        return value.lower() if value else value


class RegisterResponse(BaseModel):
    """
    Response schema for successful user registration.

    Parameters
    ----------
    id : str
        User's UUID as string.
    email : str
        User's email address.
    username : str
        User's username.
    message : str
        Success message.

    Examples
    --------
    >>> response = RegisterResponse(
    ...     id="550e8400-e29b-41d4-a716-446655440000",
    ...     email="john@example.com",
    ...     username="john_doe",
    ...     message="User registered successfully",
    ... )
    """

    id: str = Field(
        ...,
        description="User's unique identifier (UUID)",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )

    email: str = Field(
        ...,
        description="User's email address",
        examples=["john.doe@example.com"],
    )

    username: str = Field(
        ...,
        description="User's username",
        examples=["john_doe"],
    )

    message: str = Field(
        default="User registered successfully",
        description="Success message",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "john.doe@example.com",
                "username": "john_doe",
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
        User's email or username for authentication.
    password : str
        User's password.

    Examples
    --------
    >>> request = LoginRequest(
    ...     identifier="john@example.com", password="MySecurePass123!"
    ... )
    """

    identifier: str = Field(
        ...,
        min_length=3,
        description="Email address or username",
        examples=["john.doe@example.com", "john_doe"],
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password",
        examples=["MySecurePassword123!"],
    )

    @field_validator("identifier", mode="before")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        """
        Normalize identifier for login.

        If identifier contains '@', treat as email and convert to lowercase.
        Otherwise, keep as-is for username matching.

        Parameters
        ----------
        value : str
            The identifier value to normalize.

        Returns
        -------
        str
            Normalized identifier.
        """
        if value and "@" in value:
            return value.lower()
        return value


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
    ...         "email": "john@example.com",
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
                "email": "john.doe@example.com",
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
                    "email": "john.doe@example.com",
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
