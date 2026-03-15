"""
Periods API routes for Kifekwa application.

This module provides CRUD endpoints for period management including
creating, listing, updating, and deleting periods with visibility-based access.
"""

from __future__ import annotations

from datetime import date  # noqa: TC003
from uuid import UUID

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import RequiredUser  # noqa: TC001
from app.models.period import PeriodCategory  # noqa: TC001
from app.schemas.period_schemas import (
    PeriodCreate,
    PeriodListResponse,
    PeriodResponse,
    PeriodUpdate,
)
from app.services.period_service import PeriodService

router = APIRouter(
    prefix="/periods",
    tags=["Periods"],
)


# =============================================================================
# CREATE
# =============================================================================


@router.post(
    "",
    response_model=PeriodResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new period",
    description="Create a new period. The authenticated user becomes the owner.",
)
async def create_period(
    request: PeriodCreate,
    user: RequiredUser,
) -> PeriodResponse:
    """
    Create a new period.

    Parameters
    ----------
    request : PeriodCreate
        Period creation data.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    PeriodResponse
        The created period.
    """
    created_by = PydanticObjectId(user.id)
    return await PeriodService.create(request, created_by)


# =============================================================================
# LIST
# =============================================================================


@router.get(
    "",
    response_model=PeriodListResponse,
    summary="List periods",
    description="Get a paginated list of periods visible to the current user.",
)
async def list_periods(
    user: RequiredUser,
    start_date: date | None = Query(
        None,
        description="Filter periods that end on or after this date",
    ),
    end_date: date | None = Query(
        None,
        description="Filter periods that start on or before this date",
    ),
    category: PeriodCategory | None = Query(
        None,
        description="Filter by category",
    ),
    visibility: str | None = Query(
        None,
        description="Filter by visibility ('private' or 'shared')",
    ),
    page: int = Query(
        1,
        ge=1,
        description="Page number",
    ),
    limit: int = Query(
        20,
        ge=1,
        le=100,
        description="Items per page",
    ),
) -> PeriodListResponse:
    """
    List periods with optional filters.

    Returns periods where the user is owner or member of shared groups.

    Parameters
    ----------
    user : RequiredUser
        Authenticated user from JWT token.
    start_date : date | None
        Filter periods that end on or after this date.
    end_date : date | None
        Filter periods that start on or before this date.
    category : PeriodCategory | None
        Filter by category.
    visibility : str | None
        Filter by visibility.
    page : int
        Page number (default: 1).
    limit : int
        Items per page (default: 20, max: 100).

    Returns
    -------
    PeriodListResponse
        Paginated list of periods with metadata.
    """
    user_id = PydanticObjectId(user.id)
    return await PeriodService.list_periods(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        visibility=visibility,
        page=page,
        limit=limit,
    )


@router.get(
    "/range",
    response_model=PeriodListResponse,
    summary="Get periods in date range",
    description=(
        "Get periods overlapping with a specific date range for calendar views. "
        "Includes both private periods (owned by user) and shared periods "
        "(where user is member of a shared group)."
    ),
)
async def get_periods_in_range(
    user: RequiredUser,
    start_date: date = Query(
        ...,
        description="Start date of the range",
    ),
    end_date: date = Query(
        ...,
        description="End date of the range",
    ),
) -> PeriodListResponse:
    """
    Get periods within a date range for calendar display.

    Parameters
    ----------
    user : RequiredUser
        Authenticated user from JWT token.
    start_date : date
        Start date of the range (required).
    end_date : date
        End date of the range (required).

    Returns
    -------
    PeriodListResponse
        List of periods overlapping with the date range.
    """
    user_id = PydanticObjectId(user.id)
    return await PeriodService.get_periods_in_range(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
    )


# =============================================================================
# READ
# =============================================================================


@router.get(
    "/{period_id}",
    response_model=PeriodResponse,
    summary="Get period by ID",
    description="Retrieve a single period by its public ID.",
)
async def get_period(
    period_id: str,
    user: RequiredUser,
) -> PeriodResponse:
    """
    Get a period by its public ID.

    Parameters
    ----------
    period_id : str
        The period's public UUID.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    PeriodResponse
        The period details.

    Raises
    ------
    HTTPException (404)
        If period not found or invalid UUID.
    HTTPException (403)
        If user doesn't have permission to view.
    """
    try:
        public_id = UUID(period_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Period with ID '{period_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    return await PeriodService.get(public_id, user_id)


# =============================================================================
# UPDATE
# =============================================================================


@router.patch(
    "/{period_id}",
    response_model=PeriodResponse,
    summary="Update period",
    description="Update a period by ID (owner only).",
)
async def update_period(
    period_id: str,
    request: PeriodUpdate,
    user: RequiredUser,
) -> PeriodResponse:
    """
    Update a period.

    Only the period owner can update it.

    Parameters
    ----------
    period_id : str
        The period's public UUID.
    request : PeriodUpdate
        Partial update data.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    PeriodResponse
        The updated period.

    Raises
    ------
    HTTPException (404)
        If period not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    HTTPException (400)
        If date range is invalid after update.
    """
    try:
        public_id = UUID(period_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Period with ID '{period_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    return await PeriodService.update(public_id, request, user_id)


# =============================================================================
# DELETE
# =============================================================================


@router.delete(
    "/{period_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete period",
    description="Delete a period by ID (owner only, uses soft delete).",
)
async def delete_period(
    period_id: str,
    user: RequiredUser,
) -> None:
    """
    Delete a period (soft delete).

    Only the period owner can delete it.

    Parameters
    ----------
    period_id : str
        The period's public UUID.
    user : RequiredUser
        Authenticated user from JWT token.

    Raises
    ------
    HTTPException (404)
        If period not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    """
    try:
        public_id = UUID(period_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Period with ID '{period_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    await PeriodService.delete(public_id, user_id)
