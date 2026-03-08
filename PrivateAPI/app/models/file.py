"""
File model for secure file upload and storage.

This module provides the File document model for managing uploaded files
with metadata, validation, and access control.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import Field

from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from beanie import Indexed


class File(BaseFastForgeDocument):
    """
    File document model for uploaded files.

    Extends BaseFastForgeDocument to provide:
    - Automatic UUID generation (public_id)
    - Timestamps (created_at, updated_at)
    - Ownership tracking (owner_id, created_by)
    - Soft delete support (is_active)

    Attributes
    ----------
    filename : str
        Original filename as uploaded by user.
    stored_filename : str
        Unique filename stored on disk (UUID-based).
    filepath : str
        Full path to the stored file.
    mime_type : str
        MIME type of the file (e.g., image/jpeg, application/pdf).
    file_extension : str
        File extension (e.g., jpg, pdf).
    file_size : int
        File size in bytes.
    checksum : str
        SHA256 checksum for file integrity verification.
    download_count : int
        Number of times the file has been downloaded.
    last_downloaded_at : datetime | None
        Timestamp of last download.
    metadata : dict
        Additional metadata (image dimensions, document properties, etc.).
    is_public : bool
        Whether the file is publicly accessible without authentication.

    Examples
    --------
    >>> file = File(
    ...     filename="avatar.jpg",
    ...     stored_filename="550e8400-e29b-41d4-a716-446655440000.jpg",
    ...     filepath="uploads/2024/01/550e8400-e29b-41d4-a716-446655440000.jpg",
    ...     mime_type="image/jpeg",
    ...     file_extension="jpg",
    ...     file_size=1024000,
    ...     checksum="abc123...",
    ... )
    >>> await file.insert()
    """

    # Original filename
    filename: Indexed(str) = Field(  # type: ignore
        description="Original filename uploaded by user",
        max_length=255,
    )

    # Stored filename (UUID-based for security)
    stored_filename: str = Field(
        description="Unique stored filename (UUID-based)",
        max_length=255,
    )

    # Full filepath on disk
    filepath: str = Field(
        description="Full path to stored file",
        max_length=512,
    )

    # MIME type
    mime_type: Indexed(str) = Field(  # type: ignore[valid-type]
        description="MIME type of the file",
        max_length=127,
    )

    # File extension
    file_extension: Indexed(str) = Field(  # type: ignore[valid-type]
        description="File extension (lowercase, without dot)",
        max_length=10,
    )

    # File size in bytes
    file_size: int = Field(
        description="File size in bytes",
        ge=0,
    )

    # Checksum for integrity
    checksum: str = Field(
        description="SHA256 checksum for file integrity",
        max_length=64,
    )

    # Download tracking
    download_count: int = Field(
        default=0,
        description="Number of times file has been downloaded",
        ge=0,
    )

    last_downloaded_at: datetime | None = Field(
        default=None,
        description="Timestamp of last download",
    )

    # Additional metadata
    metadata: dict = Field(
        default_factory=dict,
        description="Additional file metadata (dimensions, properties, etc.)",
    )

    # Thumbnail paths
    thumbnails: dict[str, str] = Field(
        default_factory=dict,
        description="Thumbnail file paths by size (e.g., {'150x150': 'path/to/thumb.jpg'})",
    )

    # Optimized image path (for compressed version)
    optimized_path: str | None = Field(
        default=None,
        description="Path to optimized/compressed version of the image",
    )

    # Public access flag
    is_public: bool = Field(
        default=False,
        description="Whether file is publicly accessible",
    )

    class Settings:
        """Beanie document settings."""

        name = "files"
        use_state_management = True
        validate_on_save = True

    def increment_download_count(self) -> None:
        """
        Increment download counter and update last download timestamp.

        This method is called when a file is successfully downloaded.
        """
        self.download_count += 1
        self.last_downloaded_at = datetime.now(UTC)

    def is_image(self) -> bool:
        """
        Check if file is an image.

        Returns
        -------
        bool
            True if MIME type indicates an image.
        """
        return self.mime_type.startswith("image/")

    def is_document(self) -> bool:
        """
        Check if file is a document.

        Returns
        -------
        bool
            True if MIME type indicates a document (PDF, Word, etc.).
        """
        document_types = [
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ]
        return self.mime_type in document_types

    def get_size_formatted(self) -> str:
        """
        Get human-readable file size.

        Returns
        -------
        str
            Formatted file size (e.g., "1.5 MB").
        """
        BYTES_PER_UNIT = 1024.0
        size = float(self.file_size)
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < BYTES_PER_UNIT:
                return f"{size:.2f} {unit}"
            size /= BYTES_PER_UNIT
        return f"{size:.2f} PB"
