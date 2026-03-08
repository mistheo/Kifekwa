"""
File schemas for request/response validation.

This module provides Pydantic schemas for file upload and management operations.
"""

from __future__ import annotations

from datetime import datetime
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, Field


class FileUploadResponse(BaseModel):
    """
    Response schema for successful file upload.

    Attributes
    ----------
    public_id : UUID
        Public identifier for the file.
    filename : str
        Original filename.
    mime_type : str
        MIME type.
    file_size : int
        File size in bytes.
    checksum : str
        SHA256 checksum.
    is_public : bool
        Public access flag.
    created_at : datetime
        Upload timestamp.
    """

    public_id: UUID = Field(description="File public ID")
    filename: str = Field(description="Original filename")
    mime_type: str = Field(description="MIME type")
    file_size: int = Field(description="File size in bytes")
    checksum: str = Field(description="SHA256 checksum")
    is_public: bool = Field(description="Public access flag")
    created_at: datetime = Field(description="Upload timestamp")
    thumbnails: dict[str, str] = Field(default_factory=dict, description="Thumbnail paths by size")
    optimized_path: str | None = Field(default=None, description="Path to optimized image")

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar[dict] = {
            "example": {
                "public_id": "550e8400-e29b-41d4-a716-446655440000",
                "filename": "avatar.jpg",
                "mime_type": "image/jpeg",
                "file_size": 1024000,
                "checksum": "abc123...",
                "is_public": False,
                "created_at": "2024-01-15T10:30:00Z",
            }
        }


class FileDetailResponse(BaseModel):
    """
    Detailed file information response.

    Attributes
    ----------
    public_id : UUID
        Public identifier.
    filename : str
        Original filename.
    stored_filename : str
        Stored filename.
    mime_type : str
        MIME type.
    file_extension : str
        File extension.
    file_size : int
        File size in bytes.
    file_size_formatted : str
        Human-readable file size.
    checksum : str
        SHA256 checksum.
    download_count : int
        Number of downloads.
    last_downloaded_at : datetime | None
        Last download timestamp.
    metadata : dict
        Additional metadata.
    is_public : bool
        Public access flag.
    is_active : bool
        Soft delete flag.
    created_at : datetime
        Creation timestamp.
    updated_at : datetime
        Last update timestamp.
    owner_id : str
        Owner's user ID.
    """

    public_id: UUID
    filename: str
    stored_filename: str
    mime_type: str
    file_extension: str
    file_size: int
    file_size_formatted: str
    checksum: str
    download_count: int
    last_downloaded_at: datetime | None
    metadata: dict
    is_public: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime
    owner_id: str
    thumbnails: dict[str, str]
    optimized_path: str | None

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar[dict] = {
            "example": {
                "public_id": "550e8400-e29b-41d4-a716-446655440000",
                "filename": "avatar.jpg",
                "stored_filename": "550e8400-e29b-41d4-a716-446655440000.jpg",
                "mime_type": "image/jpeg",
                "file_extension": "jpg",
                "file_size": 1024000,
                "file_size_formatted": "1.00 MB",
                "checksum": "abc123...",
                "download_count": 42,
                "last_downloaded_at": "2024-01-15T14:30:00Z",
                "metadata": {"width": 1920, "height": 1080},
                "is_public": False,
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
                "owner_id": "507f1f77bcf86cd799439011",
            }
        }


class FileListResponse(BaseModel):
    """
    Paginated list of files.

    Attributes
    ----------
    total : int
        Total number of files.
    page : int
        Current page number.
    limit : int
        Items per page.
    files : list[FileDetailResponse]
        List of files.
    """

    total: int = Field(description="Total number of files")
    page: int = Field(description="Current page number")
    limit: int = Field(description="Items per page")
    files: list[FileDetailResponse] = Field(description="List of files")


class FileUpdateRequest(BaseModel):
    """
    Request schema for updating file metadata.

    Attributes
    ----------
    filename : str | None
        New filename (optional).
    is_public : bool | None
        Update public access flag (optional).
    metadata : dict | None
        Update metadata (optional).
    """

    filename: str | None = Field(default=None, description="New filename", max_length=255)
    is_public: bool | None = Field(default=None, description="Public access flag")
    metadata: dict | None = Field(default=None, description="Additional metadata")

    class Config:
        """Pydantic configuration."""

        json_schema_extra: ClassVar[dict] = {
            "example": {
                "filename": "new_avatar.jpg",
                "is_public": True,
                "metadata": {"description": "User profile picture"},
            }
        }
