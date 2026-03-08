"""
Custom exceptions for kifekwa framework.

This module defines the exception hierarchy used throughout the framework.
All custom exceptions inherit from FastForgeException base class.
"""

from typing import Any


class FastForgeException(Exception):
    """
    Base exception for all kifekwa custom exceptions.

    All framework-specific exceptions should inherit from this class
    to enable consistent error handling and identification.

    Parameters
    ----------
    message : str
        Human-readable error message.
    details : dict[str, Any] | None, optional
        Additional context information for debugging.

    Attributes
    ----------
    message : str
        The error message.
    details : dict[str, Any]
        Additional error context.

    Examples
    --------
    >>> raise FastForgeException("Something went wrong", {"field": "email"})
    """

    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def __str__(self) -> str:
        """Return string representation of the exception."""
        if self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message
