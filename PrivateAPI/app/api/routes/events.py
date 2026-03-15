"""
Events API routes for Kifekwa application.

This module provides CRUD endpoints for event management including
creating, listing, updating, and deleting events with permission-based access.
"""

from __future__ import annotations

from datetime import date, datetime  # noqa: TC003
from uuid import UUID

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import RequiredUser  # noqa: TC001
from app.schemas.event_schemas import (
    EventCreate,
    EventListResponse,
    EventResponse,
    EventUpdate,
    OccurrenceOverrideRequest,
)
from app.services.event_service import EventService

router = APIRouter(
    prefix="/events",
    tags=["Events"],
)


# =============================================================================
# CREATE
# =============================================================================


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new event",
    description="Create a new event. The authenticated user becomes the owner.",
)
async def create_event(
    request: EventCreate,
    user: RequiredUser,
) -> EventResponse:
    """
    Create a new event.

    Parameters
    ----------
    request : EventCreate
        Event creation data.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    EventResponse
        The created event.
    """
    created_by = PydanticObjectId(user.id)
    return await EventService.create(request, created_by)


# =============================================================================
# LIST
# =============================================================================


@router.get(
    "",
    response_model=EventListResponse,
    summary="List events",
    description="Get a paginated list of events visible to the current user.",
)
async def list_events(
    user: RequiredUser,
    start_date: datetime | None = Query(
        None,
        description="Filter events starting from this date",
    ),
    end_date: datetime | None = Query(
        None,
        description="Filter events ending before this date",
    ),
    group_id: UUID | None = Query(
        None,
        description="Filter events for a specific group",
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
) -> EventListResponse:
    """
    List events with optional filters.

    Returns events where the user is owner, invited, or member of an invited group.

    Parameters
    ----------
    user : RequiredUser
        Authenticated user from JWT token.
    start_date : datetime | None
        Filter events starting from this date.
    end_date : datetime | None
        Filter events ending before this date.
    group_id : UUID | None
        Filter events for a specific group.
    page : int
        Page number (default: 1).
    limit : int
        Items per page (default: 20, max: 100).

    Returns
    -------
    EventListResponse
        Paginated list of events with metadata.
    """
    user_id = PydanticObjectId(user.id)
    return await EventService.list_events(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        group_id=group_id,
        page=page,
        limit=limit,
    )


@router.get(
    "/range",
    response_model=EventListResponse,
    summary="Get events in date range with recurrence expansion",
    description=(
        "Get events within a specific date range for calendar views. "
        "Recurring events are expanded into individual virtual occurrences. "
        "Each occurrence has is_occurrence=true and occurrence_date set."
    ),
)
async def get_events_in_range(
    user: RequiredUser,
    start_date: datetime = Query(
        ...,
        description="Start date (required)",
    ),
    end_date: datetime = Query(
        ...,
        description="End date (required)",
    ),
    group_id: UUID | None = Query(
        None,
        description="Filter by group",
    ),
) -> EventListResponse:
    """
    Get events within a date range with recurring event expansion.

    Optimized for calendar views. Recurring events are expanded into
    individual virtual occurrences within the date range.

    Parameters
    ----------
    user : RequiredUser
        Authenticated user from JWT token.
    start_date : datetime
        Start date of the range (required).
    end_date : datetime
        End date of the range (required).
    group_id : UUID | None
        Filter events for a specific group.

    Returns
    -------
    EventListResponse
        List of events in the date range, including expanded occurrences.
        - One-time events have is_occurrence=false
        - Recurring event occurrences have is_occurrence=true and occurrence_date set
        - All items are sorted by start_datetime

    Notes
    -----
    - Virtual occurrences share the same id as the parent recurring event
    - The start_datetime and end_datetime are adjusted for each occurrence
    - Use occurrence_date to identify specific instances
    """
    user_id = PydanticObjectId(user.id)
    return await EventService.list_events_with_expansion(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        group_id=group_id,
    )


# =============================================================================
# READ
# =============================================================================


@router.get(
    "/{event_id}",
    response_model=EventResponse,
    summary="Get event by ID",
    description="Retrieve a single event by its public ID.",
)
async def get_event(
    event_id: str,
    user: RequiredUser,
) -> EventResponse:
    """
    Get an event by its public ID.

    Parameters
    ----------
    event_id : str
        The event's public UUID.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    EventResponse
        The event details.

    Raises
    ------
    HTTPException (404)
        If event not found or invalid UUID.
    HTTPException (403)
        If user doesn't have permission to view.
    """
    try:
        public_id = UUID(event_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID '{event_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    event = await EventService.get(public_id, user_id)
    return EventService._to_response(event)  # noqa: SLF001


# =============================================================================
# UPDATE
# =============================================================================


@router.patch(
    "/{event_id}",
    response_model=EventResponse,
    summary="Update event",
    description="Update an event by ID (owner only).",
)
async def update_event(
    event_id: str,
    request: EventUpdate,
    user: RequiredUser,
) -> EventResponse:
    """
    Update an event.

    Only the event owner can update it.

    Parameters
    ----------
    event_id : str
        The event's public UUID.
    request : EventUpdate
        Partial update data.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    EventResponse
        The updated event.

    Raises
    ------
    HTTPException (404)
        If event not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    HTTPException (400)
        If datetime range is invalid after update.
    """
    try:
        public_id = UUID(event_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID '{event_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    return await EventService.update(public_id, request, user_id)


# =============================================================================
# DELETE
# =============================================================================


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete event",
    description="Delete an event by ID (owner only, uses soft delete).",
)
async def delete_event(
    event_id: str,
    user: RequiredUser,
) -> None:
    """
    Delete an event (soft delete).

    Only the event owner can delete it.

    Parameters
    ----------
    event_id : str
        The event's public UUID.
    user : RequiredUser
        Authenticated user from JWT token.

    Raises
    ------
    HTTPException (404)
        If event not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    """
    try:
        public_id = UUID(event_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID '{event_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    await EventService.delete(public_id, user_id)


# =============================================================================
# OCCURRENCE OPERATIONS
# =============================================================================


@router.patch(
    "/{event_id}/occurrences/{occurrence_date}",
    response_model=EventResponse,
    summary="Modify a single occurrence",
    description=(
        "Modify a single occurrence of a recurring event. "
        "The modifications are stored in the event's `overrides` sub-document, "
        "allowing changes to individual occurrences without affecting the parent event."
    ),
)
async def update_occurrence(
    event_id: str,
    occurrence_date: date,
    request: OccurrenceOverrideRequest,
    user: RequiredUser,
) -> EventResponse:
    """
    Modify a single occurrence of a recurring event.

    Stores the override in the event's `overrides` field, keyed by the
    occurrence date. This allows modifying individual occurrences without
    affecting the parent recurring event or other occurrences.

    Parameters
    ----------
    event_id : str
        The event's public UUID.
    occurrence_date : date
        The date of the occurrence to modify (ISO format: YYYY-MM-DD).
    request : OccurrenceOverrideRequest
        The override data to apply.
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    EventResponse
        The updated event with the new occurrence override.

    Raises
    ------
    HTTPException (404)
        If event not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    HTTPException (400)
        If event is not recurring or the date is excluded.
    """
    try:
        public_id = UUID(event_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID '{event_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    return await EventService.update_occurrence(
        public_id,
        occurrence_date,
        request,
        user_id,
    )


@router.delete(
    "/{event_id}/occurrences/{occurrence_date}",
    response_model=EventResponse,
    summary="Delete a single occurrence",
    description=(
        "Delete a single occurrence of a recurring event. "
        "The occurrence date is added to `excluded_dates` in the recurrence rule, "
        "preventing this occurrence from appearing in future queries."
    ),
)
async def delete_occurrence(
    event_id: str,
    occurrence_date: date,
    user: RequiredUser,
) -> EventResponse:
    """
    Delete a single occurrence of a recurring event.

    Adds the occurrence date to `excluded_dates` in the recurrence rule.
    Any existing override for this date is also removed.

    Parameters
    ----------
    event_id : str
        The event's public UUID.
    occurrence_date : date
        The date of the occurrence to delete (ISO format: YYYY-MM-DD).
    user : RequiredUser
        Authenticated user from JWT token.

    Returns
    -------
    EventResponse
        The updated event with the date added to excluded_dates.

    Raises
    ------
    HTTPException (404)
        If event not found or invalid UUID.
    HTTPException (403)
        If user is not the owner.
    HTTPException (400)
        If event is not recurring or the date is already excluded.
    """
    try:
        public_id = UUID(event_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID '{event_id}' not found",
        ) from None

    user_id = PydanticObjectId(user.id)
    return await EventService.delete_occurrence(
        public_id,
        occurrence_date,
        user_id,
    )
