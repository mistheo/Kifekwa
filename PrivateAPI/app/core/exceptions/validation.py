"""
Custom exceptions for validation operations in kifekwa framework.

These exceptions handle errors related to data validation.

"""

from typing import Any

from .base import FastForgeException


class ValidationException(FastForgeException):
    """
    Raised when validation of data fails.

    Parameters
    ----------
    field_name : str
        Name of the field that failed validation.
    reason : str
        Reason why the validation failed.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise ValidationException("email", "Invalid email format")
    """

    def __init__(
        self,
        field_name: str,
        reason: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"Validation failed for '{field_name}': {reason}"
        super().__init__(message, details)
        self.field_name = field_name
        self.reason = reason


class MultipleValidationException(FastForgeException):
    """
    Raised when multiple fields fail validation.

    Parameters
    ----------
    errors : dict[str, str]
        Dictionary mapping field names to validation error reasons.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise MultipleValidationException(
    ...     {"email": "Invalid format", "password": "Too short"}
    ... )
    """

    def __init__(
        self,
        errors: dict[str, str],
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"Validation failed for {len(errors)} field(s)"
        super().__init__(message, details)
        self.errors = errors
