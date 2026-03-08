"""
Authentication and authorization exception classes.

This module defines exceptions for authentication and authorization errors
in the kifekwa framework.
"""

from __future__ import annotations


class AuthException(Exception):  # noqa: N818
    """Base exception for authentication errors."""

    def __init__(self, value: str | None = None, message: str = "Authentication failed") -> None:
        self.value = value
        self.message = message
        super().__init__(value, message)


class InvalidTokenException(AuthException):
    """Exception raised when JWT token is invalid."""

    def __init__(self, value: str | None = None, message: str = "Invalid token") -> None:
        super().__init__(value, message)


class TokenExpiredException(AuthException):
    """Exception raised when JWT token has expired."""

    def __init__(self, value: str | None = None, message: str = "Token has expired") -> None:
        super().__init__(value, message)


class InvalidCredentialsException(AuthException):
    """Exception raised when login credentials are invalid."""

    def __init__(self, value: str | None = None, message: str = "Invalid credentials") -> None:
        super().__init__(value, message)


class UnauthorizedException(AuthException):
    """Exception raised when user is not authenticated."""

    def __init__(
        self, value: str | None = None, message: str = "Unauthorized - authentication required"
    ) -> None:
        super().__init__(value, message)


class TooManyAttemptsException(AuthException):
    """Exception raised when too many login attempts detected."""

    def __init__(
        self,
        value: str | None = None,
        message: str = "Too many failed login attempts",
        remaining_time: int = 0,
    ) -> None:
        self.remaining_time = remaining_time
        super().__init__(value, message)
