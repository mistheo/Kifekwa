"""
Event service for Kifekwa application.

This module provides business logic for event operations including
CRUD, filtering by date range/group/invited user, and permission-based access control.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.event import Event, EventOccurrenceOverride
from app.models.group import Group
from app.models.group_membership import GroupMembership, MembershipStatus
from app.models.user import User
from app.schemas.event_schemas import (
    EventCreate,
    EventListResponse,
    EventResponse,
    EventUpdate,
    OccurrenceOverrideRequest,
)
from app.services.recurrence_service import RecurrenceService


class EventService:
    """
    Service class for event operations.

    Provides methods for creating, reading, updating, and deleting events
    with permission-based access control. Events can be seen by:
    - The owner (creator)
    - Users explicitly invited (via invited_users)
    - Members of invited groups (via invited_groups)

    All methods are static and async, following the established service patterns.
    """

    # =========================================================================
    # CREATE OPERATIONS
    # =========================================================================

    @staticmethod
    async def create(
        event_data: EventCreate,
        created_by: PydanticObjectId,
    ) -> EventResponse:
        """
        Create a new event.

        Parameters
        ----------
        event_data : EventCreate
            Event creation data from request body.
        created_by : PydanticObjectId
            ID of the user creating the event.

        Returns
        -------
        EventResponse
            Response DTO containing the created event.

        Raises
        ------
        HTTPException (400)
            If no groups specified, groups don't exist, or user is not a member.
        HTTPException (500)
            If event creation fails.

        Examples
        --------
        >>> event_data = EventCreate(
        ...     title="Team Meeting",
        ...     start_datetime=datetime(2026, 3, 15, 14, 0),
        ...     end_datetime=datetime(2026, 3, 15, 15, 0),
        ... )
        >>> response = await EventService.create(event_data, user.id)
        >>> print(response.title)
        'Team Meeting'

        Notes
        -----
        - owner_id is automatically set by BaseFastForgeDocument's
          @before_event(Insert) hook from created_by
        - Any authenticated user can create events
        - Validators in EventCreate ensure start < end
        - At least one group must be specified in invited_groups
        - User must be an active member of all invited groups
        """
        # Validate invited groups before creating event
        await EventService._validate_invited_groups(
            event_data.invited_groups,
            created_by,
        )

        event = Event(
            title=event_data.title,
            description=event_data.description,
            start_datetime=event_data.start_datetime,
            end_datetime=event_data.end_datetime,
            all_day=event_data.all_day,
            location=event_data.location,
            color=event_data.color,
            recurrence=event_data.recurrence,
            invited_users=event_data.invited_users,
            invited_groups=event_data.invited_groups,
            notification_rules=event_data.notification_rules,
            status=event_data.status,
            created_by=created_by,
        )

        try:
            await event.insert()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create event: {e!s}",
            ) from e

        return EventService._to_response(event)

    # =========================================================================
    # READ OPERATIONS
    # =========================================================================

    @staticmethod
    async def get(
        public_id: UUID,
        user_id: PydanticObjectId,
    ) -> Event:
        """
        Get an event by public_id with permission check.

        Parameters
        ----------
        public_id : UUID
            The event's public identifier.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        Event
            The event document if found and user has access.

        Raises
        ------
        HTTPException (404)
            If event not found.
        HTTPException (403)
            If user doesn't have permission to view.

        Examples
        --------
        >>> event = await EventService.get(event_uuid, user.id)
        >>> print(event.title)

        Notes
        -----
        User can view event if:
        - User is the event owner
        - User's public_id is in invited_users
        - User is member of any group in invited_groups
        """
        event = await Event.find_by_public_id(public_id)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with id '{public_id}' not found",
            )

        if not await EventService._can_view_event(event, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to view this event",
            )

        return event

    @staticmethod
    async def list_events(
        user_id: PydanticObjectId,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        group_id: UUID | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> EventListResponse:
        """
        List events visible to user with optional filters.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the requesting user.
        start_date : datetime | None, optional
            Filter events starting from this date.
        end_date : datetime | None, optional
            Filter events ending before this date.
        group_id : UUID | None, optional
            Filter events for a specific group.
        page : int, optional
            Page number for pagination. Default 1.
        limit : int, optional
            Items per page. Default 20.

        Returns
        -------
        EventListResponse
            Paginated list of events with metadata.

        Examples
        --------
        >>> response = await EventService.list_events(
        ...     user_id=user.id,
        ...     start_date=datetime(2026, 3, 1),
        ...     end_date=datetime(2026, 3, 31),
        ...     page=1,
        ...     limit=20,
        ... )
        >>> print(f"Found {response.metadata['total']} events")

        Notes
        -----
        - Returns events where user is owner OR invited OR member of invited group
        - Filters are applied with AND logic
        - Results sorted by start_datetime ascending
        """
        # Get user's public_id for invited_users check
        user = await User.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        user_public_id = str(user.public_id)

        # Get all groups user is a member of
        user_group_public_ids = await EventService._get_user_group_public_ids(user_id)

        # Build base visibility query (OR conditions)
        # User can see events where:
        # 1. They are the owner
        # 2. Their public_id is in invited_users
        # 3. Any of their groups' public_ids is in invited_groups
        visibility_conditions: list[dict[str, Any]] = [
            {"owner_id": user_id},
            {"invited_users": user_public_id},
        ]

        if user_group_public_ids:
            visibility_conditions.append(
                {"invited_groups": {"$in": user_group_public_ids}}
            )

        # Build main query
        query: dict[str, Any] = {
            "is_active": True,
            "$or": visibility_conditions,
        }

        # Apply date filters
        if start_date is not None:
            query["start_datetime"] = {"$gte": start_date}

        if end_date is not None:
            if "start_datetime" in query:
                query["start_datetime"]["$lte"] = end_date
            else:
                query["start_datetime"] = {"$lte": end_date}

        # Apply group filter
        if group_id is not None:
            query["invited_groups"] = str(group_id)

        # Calculate pagination
        skip = (page - 1) * limit

        # Execute query with sorting
        total = await Event.find(query).count()
        events = await (
            Event.find(query)
            .sort("+start_datetime")
            .skip(skip)
            .limit(limit)
            .to_list()
        )

        # Convert to response DTOs
        items = [EventService._to_response(e) for e in events]

        # Calculate pagination metadata
        pages = (total + limit - 1) // limit if limit > 0 else 0

        return EventListResponse(
            items=items,
            metadata={
                "total": total,
                "page": page,
                "limit": limit,
                "pages": pages,
            },
        )

    # =========================================================================
    # UPDATE OPERATIONS
    # =========================================================================

    @staticmethod
    async def update(
        public_id: UUID,
        update_data: EventUpdate,
        user_id: PydanticObjectId,
    ) -> EventResponse:
        """
        Update an event (owner only).

        Parameters
        ----------
        public_id : UUID
            The event's public identifier.
        update_data : EventUpdate
            Partial update data.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        EventResponse
            Response DTO containing the updated event.

        Raises
        ------
        HTTPException (404)
            If event not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (400)
            If invited_groups validation fails or update would create invalid
            datetime range.
        HTTPException (500)
            If update fails.

        Examples
        --------
        >>> update = EventUpdate(title="Updated Meeting")
        >>> response = await EventService.update(event_uuid, update, user.id)
        >>> print(response.title)
        'Updated Meeting'

        Notes
        -----
        - Only owner can update events
        - All fields in EventUpdate are optional
        - Datetime validation occurs if both start and end are updated
        """
        event = await Event.find_by_public_id(public_id)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with id '{public_id}' not found",
            )

        if not event.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to update this event",
            )

        # Get update data (exclude None values)
        update_dict = update_data.model_dump(exclude_unset=True)

        # Validate invited_groups if being updated
        if "invited_groups" in update_dict:
            await EventService._validate_invited_groups(
                update_dict["invited_groups"],
                user_id,
            )

        # Validate datetime range if updating dates
        new_start = update_dict.get("start_datetime", event.start_datetime)
        new_end = update_dict.get("end_datetime", event.end_datetime)

        if new_end <= new_start:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="end_datetime must be after start_datetime",
            )

        # Apply updates
        for field, value in update_dict.items():
            setattr(event, field, value)

        try:
            await event.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update event: {e!s}",
            ) from e

        return EventService._to_response(event)

    # =========================================================================
    # DELETE OPERATIONS
    # =========================================================================

    @staticmethod
    async def delete(
        public_id: UUID,
        user_id: PydanticObjectId,
    ) -> None:
        """
        Soft delete an event (owner only).

        Parameters
        ----------
        public_id : UUID
            The event's public identifier.
        user_id : PydanticObjectId
            ID of the requesting user.

        Raises
        ------
        HTTPException (404)
            If event not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (500)
            If deletion fails.

        Examples
        --------
        >>> await EventService.delete(event_uuid, user.id)

        Notes
        -----
        - Only owner can delete events
        - Uses soft delete (sets is_active=False)
        - Deleted events can be restored if needed
        """
        event = await Event.find_by_public_id(public_id)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with id '{public_id}' not found",
            )

        if not event.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to delete this event",
            )

        try:
            await event.soft_delete(deleted_by=user_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete event: {e!s}",
            ) from e

    # =========================================================================
    # OCCURRENCE OPERATIONS
    # =========================================================================

    @staticmethod
    async def update_occurrence(
        public_id: UUID,
        occurrence_date: date,
        override_data: OccurrenceOverrideRequest,
        user_id: PydanticObjectId,
    ) -> EventResponse:
        """
        Update a single occurrence of a recurring event.

        Stores the modifications in the event's `overrides` sub-document,
        keyed by the occurrence date. This allows modifying individual
        occurrences without affecting the parent event or other occurrences.

        Parameters
        ----------
        public_id : UUID
            The event's public identifier.
        occurrence_date : date
            The date of the occurrence to modify.
        override_data : OccurrenceOverrideRequest
            The override data to apply.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        EventResponse
            Response DTO containing the updated event with the new override.

        Raises
        ------
        HTTPException (404)
            If event not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (400)
            If event is not recurring or the date is not a valid occurrence.
        HTTPException (500)
            If update fails.

        Examples
        --------
        >>> override = OccurrenceOverrideRequest(title="Special Meeting")
        >>> response = await EventService.update_occurrence(
        ...     event_uuid,
        ...     date(2026, 3, 22),
        ...     override,
        ...     user.id,
        ... )

        Notes
        -----
        - Only owner can modify occurrences
        - Event must be recurring (have a recurrence rule)
        - The occurrence date must be a valid occurrence (not excluded)
        - Overrides are stored as a dict with ISO date string keys
        """
        event = await Event.find_by_public_id(public_id)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with id '{public_id}' not found",
            )

        if not event.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to modify this event",
            )

        # Verify event is recurring
        if event.recurrence is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot modify occurrence of a non-recurring event",
            )

        # Verify the date is a valid occurrence (not excluded)
        if occurrence_date in event.recurrence.excluded_dates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The date {occurrence_date} is excluded from this event",
            )

        # Create or update the override
        date_key = occurrence_date.isoformat()
        override_dict = override_data.model_dump(exclude_unset=True)

        if date_key in event.overrides:
            # Merge with existing override
            existing = event.overrides[date_key]
            for field, value in override_dict.items():
                setattr(existing, field, value)
            event.overrides[date_key] = existing
        else:
            # Create new override
            event.overrides[date_key] = EventOccurrenceOverride(**override_dict)

        try:
            await event.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update occurrence: {e!s}",
            ) from e

        return EventService._to_response(event)

    @staticmethod
    async def delete_occurrence(
        public_id: UUID,
        occurrence_date: date,
        user_id: PydanticObjectId,
    ) -> EventResponse:
        """
        Delete a single occurrence of a recurring event.

        Adds the occurrence date to the event's `excluded_dates` list in
        the recurrence rule. This prevents the occurrence from appearing
        in future queries.

        Parameters
        ----------
        public_id : UUID
            The event's public identifier.
        occurrence_date : date
            The date of the occurrence to delete.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        EventResponse
            Response DTO containing the updated event.

        Raises
        ------
        HTTPException (404)
            If event not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (400)
            If event is not recurring or the date is already excluded.
        HTTPException (500)
            If update fails.

        Examples
        --------
        >>> response = await EventService.delete_occurrence(
        ...     event_uuid,
        ...     date(2026, 3, 22),
        ...     user.id,
        ... )

        Notes
        -----
        - Only owner can delete occurrences
        - Event must be recurring (have a recurrence rule)
        - The date is added to excluded_dates in the recurrence rule
        - Any existing override for this date is also removed
        """
        event = await Event.find_by_public_id(public_id)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with id '{public_id}' not found",
            )

        if not event.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to modify this event",
            )

        # Verify event is recurring
        if event.recurrence is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete occurrence of a non-recurring event",
            )

        # Check if date is already excluded
        if occurrence_date in event.recurrence.excluded_dates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The date {occurrence_date} is already excluded",
            )

        # Add date to excluded_dates
        event.recurrence.excluded_dates.append(occurrence_date)

        # Remove any existing override for this date
        date_key = occurrence_date.isoformat()
        if date_key in event.overrides:
            del event.overrides[date_key]

        try:
            await event.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete occurrence: {e!s}",
            ) from e

        return EventService._to_response(event)

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    @staticmethod
    async def _can_view_event(
        event: Event,
        user_id: PydanticObjectId,
    ) -> bool:
        """
        Check if user can view the event.

        Parameters
        ----------
        event : Event
            The event to check access for.
        user_id : PydanticObjectId
            The user requesting access.

        Returns
        -------
        bool
            True if user has view permission, False otherwise.

        Notes
        -----
        User can view if:
        1. User is the owner
        2. User's public_id is in invited_users
        3. User is member of any group in invited_groups
        """
        # Check 1: Is user the owner?
        if event.is_owner(user_id):
            return True

        # Check 2: Is user in invited_users?
        user = await User.get(user_id)
        if user and str(user.public_id) in event.invited_users:
            return True

        # Check 3: Is user member of any invited group?
        if event.invited_groups:
            user_group_public_ids = await EventService._get_user_group_public_ids(
                user_id
            )

            if user_group_public_ids:
                event_group_public_ids: set[str] = set(event.invited_groups)
                user_group_set: set[str] = set(user_group_public_ids)

                # Check intersection
                if user_group_set & event_group_public_ids:
                    return True

        return False

    @staticmethod
    async def _get_user_group_public_ids(
        user_id: PydanticObjectId,
    ) -> list[str]:
        """
        Get all group public_ids where user is an active member.

        Parameters
        ----------
        user_id : PydanticObjectId
            The user's ID.

        Returns
        -------
        list[str]
            List of group public_ids (UUID strings).
        """
        memberships = await GroupMembership.find(
            GroupMembership.user_id == user_id,
            GroupMembership.is_active == True,  # noqa: E712
            GroupMembership.status == MembershipStatus.ACTIVE,
        ).to_list()

        if not memberships:
            return []

        group_ids = [m.group_id for m in memberships]

        groups = await Group.find(
            {"_id": {"$in": group_ids}},
            Group.is_active == True,  # noqa: E712
        ).to_list()

        return [str(g.public_id) for g in groups]

    @staticmethod
    async def _validate_groups_exist(
        group_public_ids: list[str],
    ) -> tuple[list[str], list[str]]:
        """
        Validate that all group public_ids exist in the database.

        Parameters
        ----------
        group_public_ids : list[str]
            List of group public_ids (UUID strings) to validate.

        Returns
        -------
        tuple[list[str], list[str]]
            Tuple of (existing_group_ids, non_existing_group_ids).
        """
        if not group_public_ids:
            return [], []

        # Convert strings to UUIDs for query
        uuids: list[UUID] = []
        invalid_ids: list[str] = []
        for gid in group_public_ids:
            try:
                uuids.append(UUID(gid))
            except (ValueError, AttributeError):
                invalid_ids.append(gid)

        # Query for existing groups
        existing_groups = await Group.find(
            {"public_id": {"$in": uuids}},
            Group.is_active == True,  # noqa: E712
        ).to_list()

        existing_ids = {str(g.public_id) for g in existing_groups}
        non_existing = [
            gid for gid in group_public_ids if gid not in existing_ids
        ]

        return list(existing_ids), non_existing

    @staticmethod
    async def _validate_user_group_membership(
        user_id: PydanticObjectId,
        group_public_ids: list[str],
    ) -> tuple[list[str], list[str]]:
        """
        Validate that user is an active member of all specified groups.

        Parameters
        ----------
        user_id : PydanticObjectId
            The user's ID.
        group_public_ids : list[str]
            List of group public_ids to check membership for.

        Returns
        -------
        tuple[list[str], list[str]]
            Tuple of (user_is_member_of, user_is_not_member_of).
        """
        if not group_public_ids:
            return [], []

        # Get all groups user is a member of
        user_group_ids = await EventService._get_user_group_public_ids(user_id)
        user_group_set = set(user_group_ids)

        member_of: list[str] = []
        not_member_of: list[str] = []

        for gid in group_public_ids:
            if gid in user_group_set:
                member_of.append(gid)
            else:
                not_member_of.append(gid)

        return member_of, not_member_of

    @staticmethod
    async def _validate_invited_groups(
        group_public_ids: list[str],
        user_id: PydanticObjectId,
    ) -> None:
        """
        Validate invited groups for event creation/update.

        Checks:
        1. At least one group must be specified
        2. All groups must exist
        3. User must be a member of all groups

        Parameters
        ----------
        group_public_ids : list[str]
            List of group public_ids to validate.
        user_id : PydanticObjectId
            The user performing the action.

        Raises
        ------
        HTTPException (400)
            If validation fails.
        """
        # Check 1: At least one group required
        if not group_public_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one group must be specified for the event",
            )

        # Check 2: All groups must exist
        _, non_existing = await EventService._validate_groups_exist(
            group_public_ids
        )
        if non_existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The following groups do not exist: {', '.join(non_existing)}",
            )

        # Check 3: User must be member of all groups
        _, not_member_of = await EventService._validate_user_group_membership(
            user_id, group_public_ids
        )
        if not_member_of:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are not a member of the following groups: {', '.join(not_member_of)}",
            )

    @staticmethod
    def _to_response(
        event: Event,
        is_occurrence: bool = False,
        occurrence_date: date | None = None,
    ) -> EventResponse:
        """
        Convert Event model to EventResponse DTO.

        Parameters
        ----------
        event : Event
            The event document.
        is_occurrence : bool, optional
            Whether this is a virtual occurrence of a recurring event.
            Default False.
        occurrence_date : date | None, optional
            The specific date of this occurrence (for recurring events).
            Default None.

        Returns
        -------
        EventResponse
            The response DTO.

        Notes
        -----
        When is_occurrence is True and occurrence_date is provided:
        - Datetimes are adjusted to the occurrence date
        - Overrides for that date are applied (title, description, etc.)
        """
        # Base values from the event
        title = event.title
        description = event.description
        start_dt = event.start_datetime
        end_dt = event.end_datetime
        location = event.location
        color = event.color
        event_status = event.status

        if is_occurrence and occurrence_date is not None:
            # Calculate the time delta between original date and occurrence
            original_date = event.start_datetime.date()
            days_diff = (occurrence_date - original_date).days

            # Adjust start and end datetimes
            start_dt = event.start_datetime + timedelta(days=days_diff)
            end_dt = event.end_datetime + timedelta(days=days_diff)

            # Apply overrides if they exist for this occurrence date
            date_key = occurrence_date.isoformat()
            if date_key in event.overrides:
                override = event.overrides[date_key]
                if override.title is not None:
                    title = override.title
                if override.description is not None:
                    description = override.description
                if override.start_datetime is not None:
                    start_dt = override.start_datetime
                if override.end_datetime is not None:
                    end_dt = override.end_datetime
                if override.location is not None:
                    location = override.location
                if override.color is not None:
                    color = override.color
                if override.status is not None:
                    event_status = override.status

        return EventResponse(
            id=str(event.public_id),
            title=title,
            description=description,
            start_datetime=start_dt,
            end_datetime=end_dt,
            all_day=event.all_day,
            location=location,
            color=color,
            recurrence=event.recurrence,
            invited_users=event.invited_users,
            invited_groups=event.invited_groups,
            notification_rules=event.notification_rules,
            status=event_status,
            created_at=event.created_at,
            updated_at=event.updated_at,
            owner_id=str(event.owner_id) if event.owner_id else None,
            overrides=event.overrides,
            is_occurrence=is_occurrence,
            occurrence_date=occurrence_date,
        )

    @staticmethod
    async def list_events_with_expansion(
        user_id: PydanticObjectId,
        start_date: datetime,
        end_date: datetime,
        group_id: UUID | None = None,
    ) -> EventListResponse:
        """
        List events with recurring event expansion.

        For calendar views, this method expands recurring events into
        individual virtual occurrences within the date range.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the requesting user.
        start_date : datetime
            Start of the date range (required).
        end_date : datetime
            End of the date range (required).
        group_id : UUID | None, optional
            Filter events for a specific group.

        Returns
        -------
        EventListResponse
            List of events including expanded occurrences, sorted by date.

        Notes
        -----
        - One-time events are returned as-is with is_occurrence=False
        - Recurring events are expanded into virtual occurrences
        - Each occurrence has is_occurrence=True and occurrence_date set
        - Results are sorted by start_datetime
        """
        # Get user's public_id for invited_users check
        user = await User.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        user_public_id = str(user.public_id)

        # Get all groups user is a member of
        user_group_public_ids = await EventService._get_user_group_public_ids(user_id)

        # Build visibility conditions
        visibility_conditions: list[dict[str, Any]] = [
            {"owner_id": user_id},
            {"invited_users": user_public_id},
        ]

        if user_group_public_ids:
            visibility_conditions.append(
                {"invited_groups": {"$in": user_group_public_ids}}
            )

        # Build query for events that might appear in the range
        # For recurring events, we need to fetch events that START before range_end
        # because they might have occurrences within the range
        query: dict[str, Any] = {
            "is_active": True,
            "$or": visibility_conditions,
        }

        # Apply group filter
        if group_id is not None:
            query["invited_groups"] = str(group_id)

        # For recurring events, we need a broader query
        # We'll filter in-memory after expansion
        # Get events that either:
        # 1. Are non-recurring and fall within the range
        # 2. Are recurring and start before range_end
        query["$or"] = [
            # Non-recurring events in range
            {
                "$and": [
                    {"$or": visibility_conditions},
                    {"recurrence": None},
                    {"start_datetime": {"$gte": start_date, "$lte": end_date}},
                ]
            },
            # Recurring events that might have occurrences in range
            {
                "$and": [
                    {"$or": visibility_conditions},
                    {"recurrence": {"$ne": None}},
                    {"start_datetime": {"$lte": end_date}},
                ]
            },
        ]

        # Apply group filter if specified
        if group_id is not None:
            query["invited_groups"] = str(group_id)

        # Execute query
        events = await (
            Event.find(query)
            .sort("+start_datetime")
            .limit(1000)
            .to_list()
        )

        # Expand recurring events and collect all occurrences
        all_items: list[EventResponse] = []

        for event in events:
            if event.recurrence is None:
                # Non-recurring event - add directly
                all_items.append(EventService._to_response(event))
            else:
                # Recurring event - compute and expand occurrences
                occurrences = RecurrenceService.compute_occurrences(
                    rule=event.recurrence,
                    event_start=event.start_datetime,
                    range_start=start_date,
                    range_end=end_date,
                )

                all_items.extend(
                    EventService._to_response(
                        event,
                        is_occurrence=True,
                        occurrence_date=occ_date,
                    )
                    for occ_date in occurrences
                )

        # Sort all items by start_datetime
        all_items.sort(key=lambda x: x.start_datetime)

        return EventListResponse(
            items=all_items,
            metadata={
                "total": len(all_items),
                "page": 1,
                "limit": len(all_items),
                "pages": 1,
                "expanded": True,
            },
        )
