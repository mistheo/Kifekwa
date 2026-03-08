"""
Custom exceptions for kifekwa framework.

These exceptions handle error related to model operations
"""

from typing import Any

from .base import FastForgeException


class SoftDeleteNotActivatedException(FastForgeException):
    """
    Raised when attempting soft-delete operations on a model without soft-delete enabled.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise SoftDeleteNotActivatedException("Article")
    """

    def __init__(
        self,
        model_name: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name} does not have soft-delete activated"
        super().__init__(message, details)
        self.model_name = model_name


class InvalidDocumentAttributeException(FastForgeException):
    """
    Raised when a document attribute is invalid or fails validation.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    attribute_name : str
        Name of the invalid attribute.
    reason : str
        Reason why the attribute is invalid.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise InvalidDocumentAttributeException(
    ...     "Article", "title", "Title cannot be empty"
    ... )
    """

    def __init__(
        self,
        model_name: str,
        attribute_name: str,
        reason: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name}.{attribute_name} is invalid: {reason}"
        super().__init__(message, details)
        self.model_name = model_name
        self.attribute_name = attribute_name
        self.reason = reason


class DocumentNotFoundException(FastForgeException):
    """
    Raised when a document is not found in the database.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    identifier : str
        The identifier used to search for the document.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise DocumentNotFoundException(
    ...     "Article", "550e8400-e29b-41d4-a716-446655440000"
    ... )
    """

    def __init__(
        self,
        model_name: str,
        identifier: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name} with identifier '{identifier}' not found"
        super().__init__(message, details)
        self.model_name = model_name
        self.identifier = identifier


class SoftDeletedDocumentException(FastForgeException):
    """
    Raised when attempting to access a soft-deleted document.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    identifier : str
        The identifier of the soft-deleted document.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise SoftDeletedDocumentException(
    ...     "Article", "550e8400-e29b-41d4-a716-446655440000"
    ... )
    """

    def __init__(
        self,
        model_name: str,
        identifier: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name} with identifier '{identifier}' has been deleted"
        super().__init__(message, details)
        self.model_name = model_name
        self.identifier = identifier


class DocumentAlreadyDeletedException(FastForgeException):
    """
    Raised when attempting to soft-delete an already deleted document.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    identifier : str
        The identifier of the document.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise DocumentAlreadyDeletedException("Article", "550e8400-...")
    """

    def __init__(
        self,
        model_name: str,
        identifier: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name} with identifier '{identifier}' is already deleted"
        super().__init__(message, details)
        self.model_name = model_name
        self.identifier = identifier


class DocumentNotDeletedException(FastForgeException):
    """
    Raised when attempting to restore a document that is not deleted.

    Parameters
    ----------
    model_name : str
        Name of the model/collection.
    identifier : str
        The identifier of the document.
    details : dict[str, Any] | None, optional
        Additional context information.

    Examples
    --------
    >>> raise DocumentNotDeletedException("Article", "550e8400-...")
    """

    def __init__(
        self,
        model_name: str,
        identifier: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        message = f"{model_name} with identifier '{identifier}' is not deleted"
        super().__init__(message, details)
        self.model_name = model_name
        self.identifier = identifier
