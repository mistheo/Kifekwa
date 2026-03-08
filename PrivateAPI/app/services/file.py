"""
File service for secure file upload, validation, and management.

This module provides comprehensive file handling with:
- MIME type validation
- File size validation
- Content validation
- Secure storage
- Checksum verification
"""

from __future__ import annotations

import hashlib
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import magic

from app.config.settings import get_settings
from app.core.exceptions.files import (
    FileAccessDeniedException,
    FileCorruptedException,
    FileDeletionFailedException,
    FileNotFoundException,
    FileSizeExceededException,
    FileUploadFailedException,
    InvalidFileExtensionException,
    InvalidFileTypeException,
    MaliciousFileDetectedException,
)
from app.models.file import File
from app.services.image_processor import ImageProcessor

if TYPE_CHECKING:
    from beanie import PydanticObjectId
    from fastapi import UploadFile


class FileService:
    """
    Service for file upload and management operations.

    This service handles:
    - File validation (MIME type, size, extension)
    - Secure file storage with UUID-based filenames
    - Checksum calculation for integrity
    - Metadata extraction
    - Access control verification

    Examples
    --------
    >>> service = FileService()
    >>> file_doc = await service.upload_file(upload_file, user_id, is_public=False)
    >>> downloaded = await service.download_file(file_doc.public_id, user_id)
    """

    # MIME type categories
    IMAGE_MIME_TYPES = [
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "image/svg+xml",
    ]

    DOCUMENT_MIME_TYPES = [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/plain",
        "text/csv",
    ]

    ALLOWED_MIME_TYPES = IMAGE_MIME_TYPES + DOCUMENT_MIME_TYPES

    # Magic number signatures for content validation
    MAGIC_NUMBERS = {
        "image/jpeg": [b"\xff\xd8\xff"],
        "image/png": [b"\x89PNG\r\n\x1a\n"],
        "image/gif": [b"GIF87a", b"GIF89a"],
        "application/pdf": [b"%PDF"],
    }

    def __init__(self) -> None:
        """Initialize file service with settings."""
        self.settings = get_settings()
        self.upload_dir = Path(self.settings.UPLOAD_DIR)
        self.max_file_size = self.settings.MAX_FILE_SIZE
        self.allowed_extensions = self.settings.allowed_extensions_list
        self.image_processor = ImageProcessor()

    async def upload_file(
        self,
        upload_file: UploadFile,
        owner_id: PydanticObjectId,
        is_public: bool = False,
        custom_metadata: dict | None = None,
    ) -> File:
        """
        Upload and validate a file.

        Parameters
        ----------
        upload_file : UploadFile
            FastAPI UploadFile object.
        owner_id : PydanticObjectId
            ID of the user uploading the file.
        is_public : bool
            Whether the file should be publicly accessible.
        custom_metadata : dict | None
            Additional metadata to store.

        Returns
        -------
        File
            Created File document.

        Raises
        ------
        FileSizeExceededException
            If file size exceeds maximum allowed.
        InvalidFileExtensionException
            If file extension is not allowed.
        InvalidFileTypeException
            If MIME type is not allowed.
        MaliciousFileDetectedException
            If file content appears malicious.
        FileUploadFailedException
            If upload process fails.
        """
        try:
            # Ensure upload directory exists
            self._ensure_upload_directory()

            # Validate filename
            if not upload_file.filename:
                msg = "No filename provided"
                raise FileUploadFailedException(msg)

            # Extract extension
            file_extension = self._extract_extension(upload_file.filename)

            # Validate extension
            self._validate_extension(file_extension)

            # Read file content
            content = await upload_file.read()
            file_size = len(content)

            # Validate file size
            self._validate_size(file_size)

            # Detect MIME type from content
            mime_type = self._detect_mime_type(content, upload_file.filename)

            # Validate MIME type
            self._validate_mime_type(mime_type)

            # Validate content (magic numbers)
            self._validate_content(content, mime_type)

            # Calculate checksum
            checksum = self._calculate_checksum(content)

            # Generate unique filename
            stored_filename = self._generate_unique_filename(file_extension)

            # Create subdirectory structure (year/month)
            subdir = self._create_subdirectory()

            # Full filepath
            filepath = subdir / stored_filename

            # Save file to disk
            self._save_to_disk(content, filepath)

            # Extract metadata
            metadata = self._extract_metadata(content, mime_type)
            if custom_metadata:
                metadata.update(custom_metadata)

            # Process images (optimization and thumbnails)
            thumbnails_dict: dict[str, str] = {}
            optimized_path_str: str | None = None

            if mime_type.startswith("image/") and self.settings.ENABLE_IMAGE_OPTIMIZATION:
                # Optimize image
                if self.settings.ENABLE_IMAGE_OPTIMIZATION:
                    optimized_path = self.image_processor.optimize_image(filepath)
                    optimized_path_str = str(optimized_path)
                    # Update metadata with optimized info
                    metadata["optimized"] = True
                    metadata["optimized_size"] = optimized_path.stat().st_size

                # Generate thumbnails
                if self.settings.GENERATE_THUMBNAILS:
                    thumbnails = self.image_processor.generate_thumbnails(filepath)
                    # Convert Path objects to strings for storage
                    thumbnails_dict = {size: str(path) for size, path in thumbnails.items()}
                    metadata["thumbnail_count"] = len(thumbnails_dict)

            # Create File document
            file_doc = File(
                filename=upload_file.filename,
                stored_filename=stored_filename,
                filepath=str(filepath),
                mime_type=mime_type,
                file_extension=file_extension,
                file_size=file_size,
                checksum=checksum,
                metadata=metadata,
                thumbnails=thumbnails_dict,
                optimized_path=optimized_path_str,
                is_public=is_public,
                owner_id=owner_id,
                created_by=owner_id,
            )

            # Save to database
            await file_doc.insert()

            return file_doc

        except (
            FileSizeExceededException,
            InvalidFileExtensionException,
            InvalidFileTypeException,
            MaliciousFileDetectedException,
        ):
            # Re-raise validation exceptions
            raise
        except Exception as e:
            # Wrap unexpected errors
            raise FileUploadFailedException(str(e))

    async def download_file(
        self, file_id: UUID, user_id: PydanticObjectId | None = None
    ) -> tuple[Path, File]:
        """
        Download a file with access control.

        Parameters
        ----------
        file_id : UUID
            Public ID of the file.
        user_id : PydanticObjectId | None
            ID of the user downloading (None for public access).

        Returns
        -------
        tuple[Path, File]
            Tuple of (file path, File document).

        Raises
        ------
        FileNotFoundException
            If file doesn't exist.
        FileAccessDeniedException
            If user lacks permission.
        FileCorruptedException
            If file integrity check fails.
        """
        # Find file document
        file_doc = await File.find_one(File.public_id == file_id, File.is_active)

        if not file_doc:
            raise FileNotFoundException(str(file_id))

        # Check access permissions
        if not file_doc.is_public:
            if user_id is None:
                raise FileAccessDeniedException(str(file_id))
            if file_doc.owner_id != user_id:
                # TODO: Add admin override check
                raise FileAccessDeniedException(str(file_id))

        # Verify file exists on disk
        filepath = Path(file_doc.filepath)
        if not filepath.exists():
            raise FileNotFoundException(str(file_id))

        # Verify checksum
        await self._verify_integrity(filepath, file_doc.checksum)

        # Increment download counter
        file_doc.increment_download_count()
        await file_doc.save()

        return filepath, file_doc

    async def delete_file(
        self, file_id: UUID, user_id: PydanticObjectId, hard_delete: bool = False
    ) -> None:
        """
        Delete a file (soft or hard delete).

        Parameters
        ----------
        file_id : UUID
            Public ID of the file.
        user_id : PydanticObjectId
            ID of the user requesting deletion.
        hard_delete : bool
            Whether to permanently delete (default: soft delete).

        Raises
        ------
        FileNotFoundException
            If file doesn't exist.
        FileAccessDeniedException
            If user lacks permission.
        FileDeletionFailedException
            If deletion fails.
        """
        # Find file document
        file_doc = await File.find_one(File.public_id == file_id)

        if not file_doc:
            raise FileNotFoundException(str(file_id))

        # Check ownership
        if file_doc.owner_id != user_id:
            # TODO: Add admin override check
            raise FileAccessDeniedException(str(file_id))

        if hard_delete:
            # Delete from disk
            try:
                # Delete main file
                filepath = Path(file_doc.filepath)
                if filepath.exists():
                    filepath.unlink()

                # Delete optimized version
                if file_doc.optimized_path:
                    optimized_path = Path(file_doc.optimized_path)
                    if optimized_path.exists():
                        optimized_path.unlink()

                # Delete thumbnails
                for thumb_path_str in file_doc.thumbnails.values():
                    thumb_path = Path(thumb_path_str)
                    if thumb_path.exists():
                        thumb_path.unlink()

                # Try to remove thumbnail directory if empty
                if file_doc.thumbnails:
                    thumb_dir = Path(file_doc.filepath).parent / "thumbs"
                    if thumb_dir.exists() and not any(thumb_dir.iterdir()):
                        thumb_dir.rmdir()

            except Exception as e:
                raise FileDeletionFailedException(str(file_id), str(e))

            # Delete from database
            await file_doc.delete()
        else:
            # Soft delete
            await file_doc.soft_delete(deleted_by=user_id)

    async def update_file_metadata(
        self,
        file_id: UUID,
        user_id: PydanticObjectId,
        filename: str | None = None,
        is_public: bool | None = None,
        metadata: dict | None = None,
    ) -> File:
        """
        Update file metadata.

        Parameters
        ----------
        file_id : UUID
            Public ID of the file.
        user_id : PydanticObjectId
            ID of the user requesting update.
        filename : str | None
            New filename.
        is_public : bool | None
            Update public access flag.
        metadata : dict | None
            Update metadata.

        Returns
        -------
        File
            Updated File document.

        Raises
        ------
        FileNotFoundException
            If file doesn't exist.
        FileAccessDeniedException
            If user lacks permission.
        """
        # Find file document
        file_doc = await File.find_one(File.public_id == file_id, File.is_active)

        if not file_doc:
            raise FileNotFoundException(str(file_id))

        # Check ownership
        if file_doc.owner_id != user_id:
            raise FileAccessDeniedException(str(file_id))

        # Update fields
        if filename is not None:
            file_doc.filename = filename
        if is_public is not None:
            file_doc.is_public = is_public
        if metadata is not None:
            file_doc.metadata.update(metadata)

        # Save changes
        await file_doc.save()

        return file_doc

    async def list_user_files(
        self, user_id: PydanticObjectId, skip: int = 0, limit: int = 20
    ) -> tuple[list[File], int]:
        """
        List files owned by a user.

        Parameters
        ----------
        user_id : PydanticObjectId
            Owner's user ID.
        skip : int
            Number of files to skip (pagination).
        limit : int
            Maximum number of files to return.

        Returns
        -------
        tuple[list[File], int]
            Tuple of (files list, total count).
        """
        # Count total
        total = await File.find(File.owner_id == user_id, File.is_active).count()

        # Fetch paginated
        files = (
            await File.find(File.owner_id == user_id, File.is_active)
            .sort("-created_at")
            .skip(skip)
            .limit(limit)
            .to_list()
        )

        return files, total

    # ==========================================================================
    # PRIVATE METHODS
    # ==========================================================================

    def _ensure_upload_directory(self) -> None:
        """Create upload directory if it doesn't exist."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _extract_extension(self, filename: str) -> str:
        """
        Extract file extension from filename.

        Parameters
        ----------
        filename : str
            Original filename.

        Returns
        -------
        str
            File extension (lowercase, without dot).
        """
        extension = Path(filename).suffix.lower().lstrip(".")
        return extension if extension else ""

    def _validate_extension(self, extension: str) -> None:
        """
        Validate file extension against allowed list.

        Parameters
        ----------
        extension : str
            File extension.

        Raises
        ------
        InvalidFileExtensionException
            If extension not allowed.
        """
        if extension not in self.allowed_extensions:
            raise InvalidFileExtensionException(extension, self.allowed_extensions)

    def _validate_size(self, file_size: int) -> None:
        """
        Validate file size against maximum allowed.

        Parameters
        ----------
        file_size : int
            File size in bytes.

        Raises
        ------
        FileSizeExceededException
            If file size exceeds limit.
        """
        if file_size > self.max_file_size:
            raise FileSizeExceededException(file_size, self.max_file_size)

    def _detect_mime_type(self, content: bytes, filename: str) -> str:
        """
        Detect MIME type from file content using python-magic.

        Parameters
        ----------
        content : bytes
            File content.
        filename : str
            Original filename (fallback).

        Returns
        -------
        str
            Detected MIME type.
        """
        try:
            # Use python-magic for accurate detection
            mime = magic.Magic(mime=True)
            return mime.from_buffer(content)
        except Exception:
            # Fallback to mimetypes module
            mime_type, _ = mimetypes.guess_type(filename)
            return mime_type or "application/octet-stream"

    def _validate_mime_type(self, mime_type: str) -> None:
        """
        Validate MIME type against allowed list.

        Parameters
        ----------
        mime_type : str
            Detected MIME type.

        Raises
        ------
        InvalidFileTypeException
            If MIME type not allowed.
        """
        if mime_type not in self.ALLOWED_MIME_TYPES:
            raise InvalidFileTypeException(mime_type, self.ALLOWED_MIME_TYPES)

    def _validate_content(self, content: bytes, mime_type: str) -> None:
        """
        Validate file content using magic numbers.

        Parameters
        ----------
        content : bytes
            File content.
        mime_type : str
            Expected MIME type.

        Raises
        ------
        MaliciousFileDetectedException
            If content doesn't match expected format.
        """
        # Skip validation if no magic number defined
        if mime_type not in self.MAGIC_NUMBERS:
            return

        # Check if content starts with valid magic number
        magic_numbers = self.MAGIC_NUMBERS[mime_type]
        valid = any(content.startswith(magic) for magic in magic_numbers)

        if not valid:
            msg = f"Content doesn't match expected {mime_type} format"
            raise MaliciousFileDetectedException(msg)

    def _calculate_checksum(self, content: bytes) -> str:
        """
        Calculate SHA256 checksum.

        Parameters
        ----------
        content : bytes
            File content.

        Returns
        -------
        str
            Hexadecimal SHA256 checksum.
        """
        return hashlib.sha256(content).hexdigest()

    def _generate_unique_filename(self, extension: str) -> str:
        """
        Generate unique filename using UUID.

        Parameters
        ----------
        extension : str
            File extension.

        Returns
        -------
        str
            Unique filename.
        """
        unique_id = uuid4()
        return f"{unique_id}.{extension}" if extension else str(unique_id)

    def _create_subdirectory(self) -> Path:
        """
        Create subdirectory structure (year/month).

        Returns
        -------
        Path
            Path to subdirectory.
        """
        now = datetime.utcnow()
        subdir = self.upload_dir / str(now.year) / f"{now.month:02d}"
        subdir.mkdir(parents=True, exist_ok=True)
        return subdir

    def _save_to_disk(self, content: bytes, filepath: Path) -> None:
        """
        Save file content to disk.

        Parameters
        ----------
        content : bytes
            File content.
        filepath : Path
            Destination path.

        Raises
        ------
        FileUploadFailedException
            If save operation fails.
        """
        try:
            with open(filepath, "wb") as f:
                f.write(content)
        except Exception as e:
            msg = f"Failed to save file: {e}"
            raise FileUploadFailedException(msg)

    def _extract_metadata(self, content: bytes, mime_type: str) -> dict:
        """
        Extract metadata from file content.

        Parameters
        ----------
        content : bytes
            File content.
        mime_type : str
            MIME type.

        Returns
        -------
        dict
            Extracted metadata.
        """
        metadata: dict = {}

        # For images, extract dimensions
        if mime_type.startswith("image/"):
            try:
                from io import BytesIO

                from PIL import Image

                img = Image.open(BytesIO(content))
                metadata["width"] = img.width
                metadata["height"] = img.height
                metadata["format"] = img.format
                metadata["mode"] = img.mode
            except Exception:  # nosec B110
                pass  # Ignore extraction errors for metadata

        return metadata

    async def _verify_integrity(self, filepath: Path, expected_checksum: str) -> None:
        """
        Verify file integrity using checksum.

        Parameters
        ----------
        filepath : Path
            Path to file.
        expected_checksum : str
            Expected SHA256 checksum.

        Raises
        ------
        FileCorruptedException
            If checksum doesn't match.
        """
        with open(filepath, "rb") as f:
            content = f.read()
            actual_checksum = self._calculate_checksum(content)

        if actual_checksum != expected_checksum:
            raise FileCorruptedException(str(filepath), "checksum mismatch")
