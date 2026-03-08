"""
File-related custom exceptions.

This module provides specialized exceptions for file upload and management operations.
"""

from __future__ import annotations

from app.core.exceptions.base import FastForgeException


class FileException(FastForgeException):
    """Base exception for all file-related errors."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        """
        Initialize file exception.

        Parameters
        ----------
        message : str
            Error message.
        status_code : int
            HTTP status code (default: 400).
        """
        super().__init__(message=message)
        self.status_code = status_code


class FileSizeExceededException(FileException):
    """Exception raised when file size exceeds maximum allowed."""

    def __init__(self, file_size: int, max_size: int) -> None:
        """
        Initialize file size exceeded exception.

        Parameters
        ----------
        file_size : int
            Actual file size in bytes.
        max_size : int
            Maximum allowed size in bytes.
        """
        message = (
            f"File size ({file_size} bytes) exceeds maximum allowed " f"size ({max_size} bytes)"
        )
        super().__init__(message=message, status_code=413)


class InvalidFileTypeException(FileException):
    """Exception raised when file type is not allowed."""

    def __init__(self, mime_type: str, allowed_types: list[str]) -> None:
        """
        Initialize invalid file type exception.

        Parameters
        ----------
        mime_type : str
            Detected MIME type.
        allowed_types : list[str]
            List of allowed MIME types.
        """
        message = (
            f"File type '{mime_type}' is not allowed. " f"Allowed types: {', '.join(allowed_types)}"
        )
        super().__init__(message=message, status_code=415)


class InvalidFileExtensionException(FileException):
    """Exception raised when file extension is not allowed."""

    def __init__(self, extension: str, allowed_extensions: list[str]) -> None:
        """
        Initialize invalid file extension exception.

        Parameters
        ----------
        extension : str
            Detected file extension.
        allowed_extensions : list[str]
            List of allowed extensions.
        """
        message = (
            f"File extension '{extension}' is not allowed. "
            f"Allowed extensions: {', '.join(allowed_extensions)}"
        )
        super().__init__(message=message, status_code=415)


class FileNotFoundException(FileException):
    """Exception raised when file is not found."""

    def __init__(self, file_id: str) -> None:
        """
        Initialize file not found exception.

        Parameters
        ----------
        file_id : str
            File identifier (public_id or filename).
        """
        message = f"File '{file_id}' not found"
        super().__init__(message=message, status_code=404)


class FileAccessDeniedException(FileException):
    """Exception raised when user lacks permission to access file."""

    def __init__(self, file_id: str) -> None:
        """
        Initialize file access denied exception.

        Parameters
        ----------
        file_id : str
            File identifier.
        """
        message = f"Access denied to file '{file_id}'"
        super().__init__(message=message, status_code=403)


class FileCorruptedException(FileException):
    """Exception raised when file integrity check fails."""

    def __init__(self, file_id: str, reason: str = "checksum mismatch") -> None:
        """
        Initialize file corrupted exception.

        Parameters
        ----------
        file_id : str
            File identifier.
        reason : str
            Reason for corruption detection.
        """
        message = f"File '{file_id}' appears to be corrupted: {reason}"
        super().__init__(message=message, status_code=422)


class FileUploadFailedException(FileException):
    """Exception raised when file upload fails."""

    def __init__(self, reason: str) -> None:
        """
        Initialize file upload failed exception.

        Parameters
        ----------
        reason : str
            Reason for upload failure.
        """
        message = f"File upload failed: {reason}"
        super().__init__(message=message, status_code=500)


class FileDeletionFailedException(FileException):
    """Exception raised when file deletion fails."""

    def __init__(self, file_id: str, reason: str) -> None:
        """
        Initialize file deletion failed exception.

        Parameters
        ----------
        file_id : str
            File identifier.
        reason : str
            Reason for deletion failure.
        """
        message = f"Failed to delete file '{file_id}': {reason}"
        super().__init__(message=message, status_code=500)


class MaliciousFileDetectedException(FileException):
    """Exception raised when malicious content is detected."""

    def __init__(self, reason: str = "potential security threat") -> None:
        """
        Initialize malicious file detected exception.

        Parameters
        ----------
        reason : str
            Reason for detection.
        """
        message = f"File rejected: {reason}"
        super().__init__(message=message, status_code=422)
