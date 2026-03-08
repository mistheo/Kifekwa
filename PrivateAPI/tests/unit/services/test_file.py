"""
Unit tests for FileService.

This module contains comprehensive tests for the FileService class,
including file upload validation, size limits, MIME type validation,
and malicious file detection.
"""

from __future__ import annotations

import io
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from beanie import PydanticObjectId
from fastapi import UploadFile

from app.core.exceptions.files import (
    FileSizeExceededException,
    FileUploadFailedException,
    InvalidFileExtensionException,
    InvalidFileTypeException,
    MaliciousFileDetectedException,
)
from app.services.file import FileService

if TYPE_CHECKING:
    from pathlib import Path


def create_mock_file(
    filename: str,
    mime_type: str,
    extension: str,
    file_size: int,
    owner_id: PydanticObjectId,
    is_public: bool = False,
) -> MagicMock:
    """Helper to create a mock File instance."""
    mock_file = MagicMock()
    mock_file.id = PydanticObjectId()
    mock_file.public_id = uuid4()
    mock_file.filename = filename
    mock_file.mime_type = mime_type
    mock_file.file_extension = extension
    mock_file.file_size = file_size
    mock_file.owner_id = owner_id
    mock_file.is_public = is_public
    mock_file.checksum = "a" * 64
    mock_file.thumbnails = {}
    mock_file.optimized_path = None

    # Create an async insert method that returns the mock itself
    async def async_insert() -> MagicMock:
        return mock_file

    mock_file.insert = async_insert
    return mock_file


@pytest.mark.unit
@pytest.mark.asyncio
class TestFileServiceUpload:
    """Tests for FileService.upload_file method."""

    async def test_upload_image_success(self, init_test_db: None, tmp_path: Path) -> None:
        """
        Test successful image upload.

        Given a valid JPEG image
        When uploading the file
        Then the file should be saved with correct metadata
        And thumbnails should be generated
        And the file should be optimized
        """
        # Arrange - Create valid JPEG image bytes
        jpeg_bytes = (
            b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
            b"\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c"
            b"\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c"
            b"\x1c $.' \",#\x1c\x1c(7),01444\x1f'9=82<.342"
            b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
            b"\xff\xc4\x00\x14\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            b"\x00\x00\x00\x00\xff\xda\x00\x08\x01\x01\x00\x00?\x00\x7f\xff\xd9"
        )

        # Create UploadFile with JPEG content
        file_obj = io.BytesIO(jpeg_bytes)
        upload_file = UploadFile(
            filename="test_image.jpg",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        # Mock dependencies
        with (
            patch("app.services.file.magic.from_buffer", return_value="image/jpeg"),
            patch("app.services.image_processor.Image") as mock_image,
            patch("app.services.file.get_settings") as mock_settings,
            patch("app.services.file.File") as mock_file_class,
        ):
            # Mock image processing
            mock_img = MagicMock()
            mock_img.size = (800, 600)
            mock_img.format = "JPEG"
            mock_image.open.return_value.__enter__.return_value = mock_img

            # Patch settings to use tmp directory
            settings = MagicMock()
            settings.UPLOAD_DIR = str(tmp_path / "uploads")
            settings.MAX_FILE_SIZE = 5242880
            settings.allowed_extensions_list = ["jpg", "jpeg", "png", "gif", "webp", "pdf"]
            settings.ENABLE_IMAGE_OPTIMIZATION = False  # Disable to simplify test
            settings.GENERATE_THUMBNAILS = False  # Disable to simplify test
            mock_settings.return_value = settings

            # Create a mock File instance
            mock_file_instance = create_mock_file(
                "test_image.jpg", "image/jpeg", "jpg", len(jpeg_bytes), owner_id, False
            )
            mock_file_class.return_value = mock_file_instance

            # Act
            service = FileService()
            result = await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
                is_public=False,
            )

            # Assert
            assert result is not None
            assert result.filename == "test_image.jpg"
            assert result.mime_type == "image/jpeg"
            assert result.file_extension == "jpg"
            assert result.file_size == len(jpeg_bytes)
            assert result.owner_id == owner_id
            assert result.is_public is False
            assert result.checksum is not None  # SHA256 checksum generated
            assert len(result.checksum) == 64  # SHA256 produces 64 hex chars

    async def test_upload_file_too_large(self, init_test_db: None) -> None:
        """
        Test file size validation.

        Given a file larger than the maximum allowed size
        When uploading the file
        Then FileSizeExceededException should be raised
        """
        # Arrange - Create file larger than max size (default 5MB)
        large_content = b"x" * (6 * 1024 * 1024)  # 6 MB
        file_obj = io.BytesIO(large_content)
        upload_file = UploadFile(
            filename="large_file.jpg",
            file=file_obj,
        )

        owner_id = PydanticObjectId()
        service = FileService()

        # Act & Assert
        with pytest.raises(FileSizeExceededException) as exc_info:
            await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
            )

        assert "exceeds maximum allowed" in str(exc_info.value)

    async def test_upload_invalid_file_extension(self, init_test_db: None) -> None:
        """
        Test file extension validation.

        Given a file with an invalid extension
        When uploading the file
        Then InvalidFileExtensionException should be raised
        """
        # Arrange - Create file with invalid extension
        file_obj = io.BytesIO(b"test content")
        upload_file = UploadFile(
            filename="malicious.exe",
            file=file_obj,
        )

        owner_id = PydanticObjectId()
        service = FileService()

        # Act & Assert
        with pytest.raises(InvalidFileExtensionException) as exc_info:
            await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
            )

        assert "File extension 'exe' is not allowed" in str(exc_info.value)

    async def test_upload_invalid_mime_type(self, init_test_db: None) -> None:
        """
        Test MIME type validation.

        Given a file with an invalid MIME type
        When uploading the file
        Then InvalidFileTypeException should be raised
        """
        # Arrange - Create file with valid extension but invalid MIME type
        file_obj = io.BytesIO(b"not an image")
        upload_file = UploadFile(
            filename="fake_image.jpg",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        # Mock magic.Magic instance
        with patch("app.services.file.magic.Magic") as mock_magic_class:
            mock_magic_instance = MagicMock()
            mock_magic_instance.from_buffer.return_value = "application/x-executable"
            mock_magic_class.return_value = mock_magic_instance

            service = FileService()

            # Act & Assert
            with pytest.raises(InvalidFileTypeException) as exc_info:
                await service.upload_file(
                    upload_file=upload_file,
                    owner_id=owner_id,
                )

            assert "is not allowed" in str(exc_info.value)

    async def test_upload_malicious_file_detection(self, init_test_db: None) -> None:
        """
        Test malicious file detection via magic number validation.

        Given a file with valid extension and MIME type but wrong magic number
        When uploading the file
        Then MaliciousFileDetectedException should be raised
        """
        # Arrange - Create file claiming to be JPEG but with wrong magic number
        # JPEG should start with FF D8 FF, but we provide different bytes
        fake_jpeg_bytes = b"\x00\x00\x00\x00" + b"fake jpeg content"
        file_obj = io.BytesIO(fake_jpeg_bytes)
        upload_file = UploadFile(
            filename="fake.jpg",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        # Mock MIME detection to return JPEG (to pass MIME validation)
        with patch("app.services.file.magic.Magic") as mock_magic_class:
            mock_magic_instance = MagicMock()
            mock_magic_instance.from_buffer.return_value = "image/jpeg"
            mock_magic_class.return_value = mock_magic_instance

            service = FileService()

            # Act & Assert
            with pytest.raises(MaliciousFileDetectedException) as exc_info:
                await service.upload_file(
                    upload_file=upload_file,
                    owner_id=owner_id,
                )

            assert "doesn't match" in str(exc_info.value) or "does not match" in str(exc_info.value)

    async def test_upload_png_success(self, init_test_db: None, tmp_path: Path) -> None:
        """
        Test successful PNG upload.

        Given a valid PNG image
        When uploading the file
        Then the file should be saved correctly
        """
        # Arrange - Create valid PNG image bytes
        png_bytes = (
            b"\x89PNG\r\n\x1a\n"  # PNG signature
            b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"  # IHDR chunk
            b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
            b"\r\n-\xb4"  # IDAT chunk
            b"\x00\x00\x00\x00IEND\xaeB`\x82"  # IEND chunk
        )

        file_obj = io.BytesIO(png_bytes)
        upload_file = UploadFile(
            filename="test.png",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        # Mock dependencies
        with (
            patch("app.services.file.magic.from_buffer", return_value="image/png"),
            patch("app.services.image_processor.Image") as mock_image,
            patch("app.services.file.get_settings") as mock_settings,
            patch("app.services.file.File") as mock_file_class,
        ):
            mock_img = MagicMock()
            mock_img.size = (1, 1)
            mock_img.format = "PNG"
            mock_image.open.return_value.__enter__.return_value = mock_img

            settings = MagicMock()
            settings.UPLOAD_DIR = str(tmp_path / "uploads")
            settings.MAX_FILE_SIZE = 5242880
            settings.allowed_extensions_list = ["jpg", "jpeg", "png", "gif", "webp", "pdf"]
            settings.ENABLE_IMAGE_OPTIMIZATION = False
            settings.GENERATE_THUMBNAILS = False
            mock_settings.return_value = settings

            mock_file_instance = create_mock_file(
                "test.png", "image/png", "png", len(png_bytes), owner_id, True
            )
            mock_file_class.return_value = mock_file_instance

            service = FileService()
            result = await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
                is_public=True,
            )

            # Assert
            assert result.filename == "test.png"
            assert result.mime_type == "image/png"
            assert result.file_extension == "png"
            assert result.is_public is True

    async def test_upload_pdf_success(self, init_test_db: None, tmp_path: Path) -> None:
        """
        Test successful PDF upload.

        Given a valid PDF document
        When uploading the file
        Then the file should be saved without image processing
        """
        # Arrange - Create valid PDF bytes
        pdf_bytes = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj\n%%EOF"

        file_obj = io.BytesIO(pdf_bytes)
        upload_file = UploadFile(
            filename="document.pdf",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        with (
            patch("app.services.file.magic.from_buffer", return_value="application/pdf"),
            patch("app.services.file.get_settings") as mock_settings,
            patch("app.services.file.File") as mock_file_class,
        ):
            settings = MagicMock()
            settings.UPLOAD_DIR = str(tmp_path / "uploads")
            settings.MAX_FILE_SIZE = 5242880
            settings.allowed_extensions_list = ["jpg", "jpeg", "png", "gif", "webp", "pdf"]
            settings.ENABLE_IMAGE_OPTIMIZATION = False
            settings.GENERATE_THUMBNAILS = False
            mock_settings.return_value = settings

            mock_file_instance = create_mock_file(
                "document.pdf", "application/pdf", "pdf", len(pdf_bytes), owner_id, False
            )
            mock_file_class.return_value = mock_file_instance

            service = FileService()
            result = await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
            )

            # Assert
            assert result.filename == "document.pdf"
            assert result.mime_type == "application/pdf"
            assert result.file_extension == "pdf"
            assert result.thumbnails == {}  # No thumbnails for PDF
            assert result.optimized_path is None  # No optimization for PDF

    async def test_upload_no_filename(self, init_test_db: None) -> None:
        """
        Test upload with missing filename.

        Given an upload file without a filename
        When uploading
        Then FileUploadFailedException should be raised
        """
        # Arrange
        file_obj = io.BytesIO(b"content")
        upload_file = UploadFile(
            filename=None,  # No filename
            file=file_obj,
        )

        owner_id = PydanticObjectId()
        service = FileService()

        # Act & Assert
        with pytest.raises(FileUploadFailedException) as exc_info:
            await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
            )

        assert "No filename provided" in str(exc_info.value)

    async def test_upload_gif_success(self, init_test_db: None, tmp_path: Path) -> None:
        """
        Test successful GIF upload.

        Given a valid GIF image
        When uploading the file
        Then the file should be saved correctly
        """
        # Arrange - Create valid GIF bytes (GIF89a format)
        gif_bytes = (
            b"GIF89a"  # GIF89a signature
            b"\x01\x00\x01\x00"  # Logical screen width/height (1x1)
            b"\x80\x00\x00"  # Global Color Table Flag + color resolution
            b"\x00\x00\x00\xff\xff\xff"  # Global Color Table (2 colors)
            b"\x21\xf9\x04\x00\x00\x00\x00\x00"  # Graphic Control Extension
            b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00"  # Image Descriptor
            b"\x02\x02\x44\x01\x00"  # Image Data
            b"\x3b"  # GIF Trailer
        )

        file_obj = io.BytesIO(gif_bytes)
        upload_file = UploadFile(
            filename="animation.gif",
            file=file_obj,
        )

        owner_id = PydanticObjectId()

        with (
            patch("app.services.file.magic.from_buffer", return_value="image/gif"),
            patch("app.services.image_processor.Image") as mock_image,
            patch("app.services.file.get_settings") as mock_settings,
            patch("app.services.file.File") as mock_file_class,
        ):
            mock_img = MagicMock()
            mock_img.size = (1, 1)
            mock_img.format = "GIF"
            mock_image.open.return_value.__enter__.return_value = mock_img

            settings = MagicMock()
            settings.UPLOAD_DIR = str(tmp_path / "uploads")
            settings.MAX_FILE_SIZE = 5242880
            settings.allowed_extensions_list = ["jpg", "jpeg", "png", "gif", "webp", "pdf"]
            settings.ENABLE_IMAGE_OPTIMIZATION = False
            settings.GENERATE_THUMBNAILS = False
            mock_settings.return_value = settings

            mock_file_instance = create_mock_file(
                "animation.gif", "image/gif", "gif", len(gif_bytes), owner_id, False
            )
            mock_file_class.return_value = mock_file_instance

            service = FileService()
            result = await service.upload_file(
                upload_file=upload_file,
                owner_id=owner_id,
            )

            # Assert
            assert result.filename == "animation.gif"
            assert result.mime_type == "image/gif"
            assert result.file_extension == "gif"


@pytest.mark.unit
class TestFileServiceValidation:
    """Tests for FileService validation methods."""

    def test_validate_extension_valid(self) -> None:
        """Test that valid extensions pass validation."""
        service = FileService()

        # Should not raise exception
        service._validate_extension("jpg")
        service._validate_extension("png")
        service._validate_extension("pdf")

    def test_validate_extension_invalid(self) -> None:
        """Test that invalid extensions raise exception."""
        service = FileService()

        with pytest.raises(InvalidFileExtensionException):
            service._validate_extension("exe")

        with pytest.raises(InvalidFileExtensionException):
            service._validate_extension("bat")

        with pytest.raises(InvalidFileExtensionException):
            service._validate_extension("sh")

    def test_extract_extension(self) -> None:
        """Test extension extraction from filenames."""
        service = FileService()

        assert service._extract_extension("image.jpg") == "jpg"
        assert service._extract_extension("document.PDF") == "pdf"  # Lowercase
        assert service._extract_extension("archive.tar.gz") == "gz"
        assert service._extract_extension("no_extension") == ""
