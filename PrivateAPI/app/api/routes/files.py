"""
File upload and management API routes.

This module provides endpoints for:
- File upload with validation
- File download with access control
- File metadata management
- File listing and deletion
"""

from __future__ import annotations

from uuid import UUID

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse

from app.core.context.types import UserContext
from app.core.deps import get_current_user
from app.schemas.file import (
    FileDetailResponse,
    FileListResponse,
    FileUpdateRequest,
    FileUploadResponse,
)
from app.services.file import FileService

router = APIRouter(prefix="/files", tags=["files"])


@router.post(
    "/upload",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a file",
    description="Upload a file with validation (MIME type, size, content)",
)
async def upload_file(
    file: UploadFile = File(..., description="File to upload"),  # noqa: B008
    is_public: bool = False,
    current_user: UserContext = Depends(get_current_user),
) -> FileUploadResponse:
    """
    Upload a file.

    Parameters
    ----------
    file : UploadFile
        File to upload.
    is_public : bool
        Whether the file should be publicly accessible (default: False).
    current_user : UserContext
        Current authenticated user.

    Returns
    -------
    FileUploadResponse
        Upload confirmation with file details.

    Raises
    ------
    FileSizeExceededException (413)
        File size exceeds maximum allowed.
    InvalidFileExtensionException (415)
        File extension not allowed.
    InvalidFileTypeException (415)
        MIME type not allowed.
    MaliciousFileDetectedException (422)
        File content appears malicious.
    FileUploadFailedException (500)
        Upload process failed.
    """
    service = FileService()
    file_doc = await service.upload_file(
        upload_file=file,
        owner_id=PydanticObjectId(current_user.id),
        is_public=is_public,
    )

    return FileUploadResponse(
        public_id=file_doc.public_id,
        filename=file_doc.filename,
        mime_type=file_doc.mime_type,
        file_size=file_doc.file_size,
        checksum=file_doc.checksum,
        is_public=file_doc.is_public,
        created_at=file_doc.created_at,
        thumbnails=file_doc.thumbnails,
        optimized_path=file_doc.optimized_path,
    )


@router.get(
    "/download/{file_id}",
    response_class=FileResponse,
    summary="Download a file",
    description="Download a file with access control and integrity verification",
)
async def download_file(
    file_id: UUID,
    current_user: UserContext | None = Depends(get_current_user),
) -> FileResponse:
    """
    Download a file.

    Parameters
    ----------
    file_id : UUID
        Public ID of the file.
    current_user : UserContext | None
        Current user (None for public files).

    Returns
    -------
    FileResponse
        File download response.

    Raises
    ------
    FileNotFoundException (404)
        File doesn't exist.
    FileAccessDeniedException (403)
        User lacks permission to access file.
    FileCorruptedException (422)
        File integrity check failed.
    """
    service = FileService()
    user_id = PydanticObjectId(current_user.id) if current_user else None
    filepath, file_doc = await service.download_file(file_id, user_id)

    return FileResponse(
        path=str(filepath),
        filename=file_doc.filename,
        media_type=file_doc.mime_type,
    )


@router.get(
    "/{file_id}",
    response_model=FileDetailResponse,
    summary="Get file details",
    description="Get detailed information about a file",
)
async def get_file_details(
    file_id: UUID,
    current_user: UserContext = Depends(get_current_user),
) -> FileDetailResponse:
    """
    Get file details.

    Parameters
    ----------
    file_id : UUID
        Public ID of the file.
    current_user : UserContext
        Current authenticated user.

    Returns
    -------
    FileDetailResponse
        Detailed file information.

    Raises
    ------
    FileNotFoundException (404)
        File doesn't exist.
    FileAccessDeniedException (403)
        User lacks permission to access file.
    """
    service = FileService()
    user_id = PydanticObjectId(current_user.id)
    _, file_doc = await service.download_file(file_id, user_id)

    return FileDetailResponse(
        public_id=file_doc.public_id,
        filename=file_doc.filename,
        stored_filename=file_doc.stored_filename,
        mime_type=file_doc.mime_type,
        file_extension=file_doc.file_extension,
        file_size=file_doc.file_size,
        file_size_formatted=file_doc.get_size_formatted(),
        checksum=file_doc.checksum,
        download_count=file_doc.download_count,
        last_downloaded_at=file_doc.last_downloaded_at,
        metadata=file_doc.metadata,
        is_public=file_doc.is_public,
        is_active=file_doc.is_active,
        created_at=file_doc.created_at,
        updated_at=file_doc.updated_at,
        owner_id=str(file_doc.owner_id),
        thumbnails=file_doc.thumbnails,
        optimized_path=file_doc.optimized_path,
    )


@router.get(
    "/",
    response_model=FileListResponse,
    summary="List user files",
    description="Get paginated list of files owned by current user",
)
async def list_user_files(
    page: int = 1,
    limit: int = 20,
    current_user: UserContext = Depends(get_current_user),
) -> FileListResponse:
    """
    List user's files.

    Parameters
    ----------
    page : int
        Page number (default: 1).
    limit : int
        Items per page (default: 20).
    current_user : UserContext
        Current authenticated user.

    Returns
    -------
    FileListResponse
        Paginated list of files.
    """
    service = FileService()
    user_id = PydanticObjectId(current_user.id)

    skip = (page - 1) * limit
    files, total = await service.list_user_files(user_id, skip=skip, limit=limit)

    file_responses = [
        FileDetailResponse(
            public_id=f.public_id,
            filename=f.filename,
            stored_filename=f.stored_filename,
            mime_type=f.mime_type,
            file_extension=f.file_extension,
            file_size=f.file_size,
            file_size_formatted=f.get_size_formatted(),
            checksum=f.checksum,
            download_count=f.download_count,
            last_downloaded_at=f.last_downloaded_at,
            metadata=f.metadata,
            is_public=f.is_public,
            is_active=f.is_active,
            created_at=f.created_at,
            updated_at=f.updated_at,
            owner_id=str(f.owner_id),
            thumbnails=f.thumbnails,
            optimized_path=f.optimized_path,
        )
        for f in files
    ]

    return FileListResponse(
        total=total,
        page=page,
        limit=limit,
        files=file_responses,
    )


@router.patch(
    "/{file_id}",
    response_model=FileDetailResponse,
    summary="Update file metadata",
    description="Update file metadata (filename, public flag, custom metadata)",
)
async def update_file_metadata(
    file_id: UUID,
    update_data: FileUpdateRequest,
    current_user: UserContext = Depends(get_current_user),
) -> FileDetailResponse:
    """
    Update file metadata.

    Parameters
    ----------
    file_id : UUID
        Public ID of the file.
    update_data : FileUpdateRequest
        Update data.
    current_user : UserContext
        Current authenticated user.

    Returns
    -------
    FileDetailResponse
        Updated file details.

    Raises
    ------
    FileNotFoundException (404)
        File doesn't exist.
    FileAccessDeniedException (403)
        User lacks permission to modify file.
    """
    service = FileService()
    user_id = PydanticObjectId(current_user.id)

    file_doc = await service.update_file_metadata(
        file_id=file_id,
        user_id=user_id,
        filename=update_data.filename,
        is_public=update_data.is_public,
        metadata=update_data.metadata,
    )

    return FileDetailResponse(
        public_id=file_doc.public_id,
        filename=file_doc.filename,
        stored_filename=file_doc.stored_filename,
        mime_type=file_doc.mime_type,
        file_extension=file_doc.file_extension,
        file_size=file_doc.file_size,
        file_size_formatted=file_doc.get_size_formatted(),
        checksum=file_doc.checksum,
        download_count=file_doc.download_count,
        last_downloaded_at=file_doc.last_downloaded_at,
        metadata=file_doc.metadata,
        is_public=file_doc.is_public,
        is_active=file_doc.is_active,
        created_at=file_doc.created_at,
        updated_at=file_doc.updated_at,
        owner_id=str(file_doc.owner_id),
        thumbnails=file_doc.thumbnails,
        optimized_path=file_doc.optimized_path,
    )


@router.delete(
    "/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a file",
    description="Delete a file (soft delete by default, hard delete with query param)",
)
async def delete_file(
    file_id: UUID,
    hard_delete: bool = False,
    current_user: UserContext = Depends(get_current_user),
) -> None:
    """
    Delete a file.

    Parameters
    ----------
    file_id : UUID
        Public ID of the file.
    hard_delete : bool
        Permanently delete file (default: False for soft delete).
    current_user : UserContext
        Current authenticated user.

    Raises
    ------
    FileNotFoundException (404)
        File doesn't exist.
    FileAccessDeniedException (403)
        User lacks permission to delete file.
    FileDeletionFailedException (500)
        Deletion process failed.
    """
    service = FileService()
    user_id = PydanticObjectId(current_user.id)

    await service.delete_file(file_id=file_id, user_id=user_id, hard_delete=hard_delete)
