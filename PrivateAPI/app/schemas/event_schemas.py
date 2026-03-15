"""
Event Pydantic schemas for Kifekwa API.

This module contains request/response schemas for the Event CRUD endpoints,
including validation for datetime ranges and hex color format.
"""

from __future__ import annotations

from datetime import date, datetime
from re import match
from typing import Annotated, Any, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.event import (
    EventOccurrenceOverride,
    EventStatus,
    NotifRule,
    RecurrenceRule,
)

# =============================================================================
# REQUEST SCHEMAS
# =============================================================================


class EventCreate(BaseModel):
    """
    Request schema for creating a new event.

    Validates that end_datetime is after start_datetime and that
    color is in valid hex format (#RRGGBB).

    **Important:** At least one group must be specified in ``invited_groups``,
    and the creating user must be an active member of all specified groups.
    This validation is performed at the service layer.

    Attributes
    ----------
    title : str
        Event title. Required, 1-200 characters.
    description : str
        Event description. Optional, max 2000 characters.
    start_datetime : datetime
        Start date and time of the event. Required.
    end_datetime : datetime
        End date and time. Required, must be after start_datetime.
    all_day : bool
        Whether this is an all-day event. Default False.
    location : str
        Event location (text). Optional, max 500 characters.
    color : str
        Event color in hex format (#RRGGBB). Default #A8D8EA.
    recurrence : RecurrenceRule | None
        Recurrence configuration. None for one-time events.
    invited_users : list[str]
        List of invited user public_ids.
    invited_groups : list[str]
        List of invited group public_ids. **At least one required.**
        User must be a member of all groups.
    notification_rules : list[NotifRule]
        Notification rules for this event.
    status : EventStatus
        Event status. Default CONFIRMED.

    Examples
    --------
    >>> event = EventCreate(
    ...     title="Team Meeting",
    ...     start_datetime="2026-03-15T14:00:00Z",
    ...     end_datetime="2026-03-15T15:00:00Z",
    ...     invited_groups=["group-uuid-here"],
    ... )
    """

    title: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            description="Event title",
            examples=["Team Meeting", "Birthday Party", "Sprint Review"],
        ),
    ]

    description: Annotated[
        str,
        Field(
            default="",
            max_length=2000,
            description="Event description",
        ),
    ]

    start_datetime: Annotated[
        datetime,
        Field(
            description="Event start date and time",
            examples=["2026-03-15T14:00:00Z"],
        ),
    ]

    end_datetime: Annotated[
        datetime,
        Field(
            description="Event end date and time (must be after start)",
            examples=["2026-03-15T15:00:00Z"],
        ),
    ]

    all_day: Annotated[
        bool,
        Field(
            default=False,
            description="Whether this is an all-day event",
        ),
    ]

    location: Annotated[
        str,
        Field(
            default="",
            max_length=500,
            description="Event location (free text)",
            examples=["Conference Room A", "Online - Zoom", "Central Park"],
        ),
    ]

    color: Annotated[
        str,
        Field(
            default="#A8D8EA",
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Event color in hex format (#RRGGBB)",
            examples=["#A8D8EA", "#FFD6A5", "#CDB4DB"],
        ),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Recurrence rule (None for one-time events)",
        ),
    ]

    invited_users: Annotated[
        list[str],
        Field(
            default_factory=list,
            description="List of invited user public_ids",
        ),
    ]

    invited_groups: Annotated[
        list[str],
        Field(
            default_factory=list,
            description="List of invited group public_ids (at least one required, "
            "user must be member of all groups)",
        ),
    ]

    notification_rules: Annotated[
        list[NotifRule],
        Field(
            default_factory=list,
            description="Notification rules for this event",
        ),
    ]

    status: Annotated[
        EventStatus,
        Field(
            default=EventStatus.CONFIRMED,
            description="Event status",
        ),
    ]

    @field_validator("color", mode="before")
    @classmethod
    def validate_and_normalize_color(cls, value: str) -> str:
        """
        Validate hex color format and normalize to uppercase.

        Parameters
        ----------
        value : str
            Color value to validate.

        Returns
        -------
        str
            Uppercase hex color (#RRGGBB).

        Raises
        ------
        ValueError
            If color is not in valid hex format.
        """
        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "color must be in hex format #RRGGBB"
            raise ValueError(msg)
        return value.upper()

    @model_validator(mode="after")
    def validate_datetime_range(self) -> Self:
        """
        Validate that end_datetime is after start_datetime.

        Returns
        -------
        Self
            The validated EventCreate instance.

        Raises
        ------
        ValueError
            If end_datetime is not after start_datetime.
        """
        if self.end_datetime <= self.start_datetime:
            msg = "end_datetime must be after start_datetime"
            raise ValueError(msg)
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Team Meeting",
                "description": "Weekly sync with engineering team",
                "start_datetime": "2026-03-15T14:00:00Z",
                "end_datetime": "2026-03-15T15:00:00Z",
                "all_day": False,
                "location": "Conference Room A",
                "color": "#A8D8EA",
                "status": "confirmed",
            }
        }
    }


class EventUpdate(BaseModel):
    """
    Request schema for updating an existing event.

    All fields are optional - only provided fields will be updated.
    Validates color format if provided and datetime range if both are provided.

    Attributes
    ----------
    title : str | None
        Event title. 1-200 characters if provided.
    description : str | None
        Event description. Max 2000 characters if provided.
    start_datetime : datetime | None
        Start date and time of the event.
    end_datetime : datetime | None
        End date and time. Must be after start_datetime if both provided.
    all_day : bool | None
        Whether this is an all-day event.
    location : str | None
        Event location. Max 500 characters if provided.
    color : str | None
        Event color in hex format (#RRGGBB) if provided.
    recurrence : RecurrenceRule | None
        Recurrence configuration.
    invited_users : list[str] | None
        List of invited user public_ids.
    invited_groups : list[str] | None
        List of invited group public_ids.
    notification_rules : list[NotifRule] | None
        Notification rules for this event.
    status : EventStatus | None
        Event status.

    Examples
    --------
    >>> update = EventUpdate(title="Updated Title", color="#FFD6A5")
    """

    title: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=200,
            description="Event title",
            examples=["Team Meeting", "Birthday Party"],
        ),
    ]

    description: Annotated[
        str | None,
        Field(
            default=None,
            max_length=2000,
            description="Event description",
        ),
    ]

    start_datetime: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Event start date and time",
        ),
    ]

    end_datetime: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Event end date and time",
        ),
    ]

    all_day: Annotated[
        bool | None,
        Field(
            default=None,
            description="Whether this is an all-day event",
        ),
    ]

    location: Annotated[
        str | None,
        Field(
            default=None,
            max_length=500,
            description="Event location (free text)",
        ),
    ]

    color: Annotated[
        str | None,
        Field(
            default=None,
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Event color in hex format (#RRGGBB)",
            examples=["#A8D8EA", "#FFD6A5"],
        ),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Recurrence rule (None for one-time events)",
        ),
    ]

    invited_users: Annotated[
        list[str] | None,
        Field(
            default=None,
            description="List of invited user public_ids",
        ),
    ]

    invited_groups: Annotated[
        list[str] | None,
        Field(
            default=None,
            description="List of invited group public_ids",
        ),
    ]

    notification_rules: Annotated[
        list[NotifRule] | None,
        Field(
            default=None,
            description="Notification rules for this event",
        ),
    ]

    status: Annotated[
        EventStatus | None,
        Field(
            default=None,
            description="Event status",
        ),
    ]

    @field_validator("color", mode="before")
    @classmethod
    def validate_and_normalize_color(cls, value: str | None) -> str | None:
        """
        Validate hex color format and normalize to uppercase if provided.

        Parameters
        ----------
        value : str | None
            Color value to validate.

        Returns
        -------
        str | None
            Uppercase hex color (#RRGGBB) or None.

        Raises
        ------
        ValueError
            If color is provided but not in valid hex format.
        """
        if value is None:
            return None
        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "color must be in hex format #RRGGBB"
            raise ValueError(msg)
        return value.upper()

    @model_validator(mode="after")
    def validate_datetime_range(self) -> Self:
        """
        Validate datetime range if both start and end are provided.

        Returns
        -------
        Self
            The validated EventUpdate instance.

        Raises
        ------
        ValueError
            If both datetimes are provided and end is not after start.
        """
        if (
            self.start_datetime is not None
            and self.end_datetime is not None
            and self.end_datetime <= self.start_datetime
        ):
            msg = "end_datetime must be after start_datetime"
            raise ValueError(msg)
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Meeting Title",
                "color": "#FFD6A5",
            }
        }
    }


class OccurrenceOverrideRequest(BaseModel):
    """
    Request schema for modifying a single occurrence of a recurring event.

    All fields are optional - only provided fields will be used as overrides.
    This allows modifying a single occurrence without affecting the parent
    recurring event or other occurrences.

    Attributes
    ----------
    title : str | None
        Override title for this occurrence.
    description : str | None
        Override description for this occurrence.
    start_datetime : datetime | None
        Override start time for this occurrence.
    end_datetime : datetime | None
        Override end time for this occurrence.
    location : str | None
        Override location for this occurrence.
    color : str | None
        Override color in hex format (#RRGGBB).
    status : EventStatus | None
        Override status (e.g., CANCELLED to cancel just this occurrence).

    Examples
    --------
    >>> override = OccurrenceOverrideRequest(
    ...     title="Special Meeting",
    ...     location="Board Room",
    ... )
    """

    title: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=200,
            description="Override title for this occurrence",
        ),
    ]

    description: Annotated[
        str | None,
        Field(
            default=None,
            max_length=2000,
            description="Override description for this occurrence",
        ),
    ]

    start_datetime: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Override start time for this occurrence",
        ),
    ]

    end_datetime: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Override end time for this occurrence",
        ),
    ]

    location: Annotated[
        str | None,
        Field(
            default=None,
            max_length=500,
            description="Override location for this occurrence",
        ),
    ]

    color: Annotated[
        str | None,
        Field(
            default=None,
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Override color in hex format (#RRGGBB)",
        ),
    ]

    status: Annotated[
        EventStatus | None,
        Field(
            default=None,
            description="Override status for this occurrence",
        ),
    ]

    @field_validator("color", mode="before")
    @classmethod
    def validate_and_normalize_color(cls, value: str | None) -> str | None:
        """
        Validate hex color format and normalize to uppercase if provided.

        Parameters
        ----------
        value : str | None
            Color value to validate.

        Returns
        -------
        str | None
            Uppercase hex color (#RRGGBB) or None.

        Raises
        ------
        ValueError
            If color is provided but not in valid hex format.
        """
        if value is None:
            return None
        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "color must be in hex format #RRGGBB"
            raise ValueError(msg)
        return value.upper()

    @model_validator(mode="after")
    def validate_datetime_range(self) -> Self:
        """
        Validate datetime range if both start and end are provided.

        Returns
        -------
        Self
            The validated OccurrenceOverrideRequest instance.

        Raises
        ------
        ValueError
            If both datetimes are provided and end is not after start.
        """
        if (
            self.start_datetime is not None
            and self.end_datetime is not None
            and self.end_datetime <= self.start_datetime
        ):
            msg = "end_datetime must be after start_datetime"
            raise ValueError(msg)
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Special Meeting",
                "location": "Board Room",
                "status": "tentative",
            }
        }
    }


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================


class EventResponse(BaseModel):
    """
    Response schema for a single event.

    Contains all event fields plus metadata fields from the database.

    Attributes
    ----------
    id : str
        Event's unique identifier (public_id as UUID string).
    title : str
        Event title.
    description : str
        Event description.
    start_datetime : datetime
        Event start date and time.
    end_datetime : datetime
        Event end date and time.
    all_day : bool
        Whether this is an all-day event.
    location : str
        Event location.
    color : str
        Event color in hex format.
    recurrence : RecurrenceRule | None
        Recurrence configuration if any.
    invited_users : list[str]
        List of invited user public_ids.
    invited_groups : list[str]
        List of invited group public_ids.
    notification_rules : list[NotifRule]
        Notification rules for this event.
    status : EventStatus
        Event status.
    created_at : datetime
        Event creation timestamp.
    updated_at : datetime
        Event last update timestamp.
    owner_id : str | None
        Public ID of the event owner.

    Examples
    --------
    >>> response = EventResponse.model_validate(event_document)
    """

    id: Annotated[
        str,
        Field(
            description="Event's unique identifier (UUID)",
            examples=["550e8400-e29b-41d4-a716-446655440000"],
        ),
    ]

    title: Annotated[
        str,
        Field(
            description="Event title",
            examples=["Team Meeting"],
        ),
    ]

    description: Annotated[
        str,
        Field(
            description="Event description",
        ),
    ]

    start_datetime: Annotated[
        datetime,
        Field(
            description="Event start date and time",
        ),
    ]

    end_datetime: Annotated[
        datetime,
        Field(
            description="Event end date and time",
        ),
    ]

    all_day: Annotated[
        bool,
        Field(
            description="Whether this is an all-day event",
        ),
    ]

    location: Annotated[
        str,
        Field(
            description="Event location",
        ),
    ]

    color: Annotated[
        str,
        Field(
            description="Event color in hex format (#RRGGBB)",
        ),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            description="Recurrence configuration if any",
        ),
    ]

    invited_users: Annotated[
        list[str],
        Field(
            description="List of invited user public_ids",
        ),
    ]

    invited_groups: Annotated[
        list[str],
        Field(
            description="List of invited group public_ids",
        ),
    ]

    notification_rules: Annotated[
        list[NotifRule],
        Field(
            description="Notification rules for this event",
        ),
    ]

    status: Annotated[
        EventStatus,
        Field(
            description="Event status",
        ),
    ]

    created_at: Annotated[
        datetime,
        Field(
            description="Event creation timestamp",
        ),
    ]

    updated_at: Annotated[
        datetime,
        Field(
            description="Event last update timestamp",
        ),
    ]

    owner_id: Annotated[
        str | None,
        Field(
            default=None,
            description="Public ID of the event owner",
        ),
    ]

    # Occurrence overrides for recurring events
    overrides: Annotated[
        dict[str, EventOccurrenceOverride],
        Field(
            default_factory=dict,
            description="Overrides for specific occurrences (key: ISO date string)",
        ),
    ]

    # Occurrence fields for expanded recurring events
    is_occurrence: Annotated[
        bool,
        Field(
            default=False,
            description="True if this is a virtual occurrence of a recurring event",
        ),
    ]

    occurrence_date: Annotated[
        date | None,
        Field(
            default=None,
            description="The specific date of this occurrence (for recurring events)",
        ),
    ]

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "title": "Team Meeting",
                "description": "Weekly sync with engineering team",
                "start_datetime": "2026-03-15T14:00:00Z",
                "end_datetime": "2026-03-15T15:00:00Z",
                "all_day": False,
                "location": "Conference Room A",
                "color": "#A8D8EA",
                "recurrence": None,
                "invited_users": [],
                "invited_groups": [],
                "notification_rules": [],
                "status": "confirmed",
                "created_at": "2026-03-10T10:00:00Z",
                "updated_at": "2026-03-10T10:00:00Z",
                "owner_id": "660e8400-e29b-41d4-a716-446655440001",
                "overrides": {},
                "is_occurrence": False,
                "occurrence_date": None,
            }
        },
    }


class EventListResponse(BaseModel):
    """
    Response schema for a paginated list of events.

    Contains a list of events and pagination metadata.

    Attributes
    ----------
    items : list[EventResponse]
        List of event responses.
    metadata : dict[str, Any]
        Pagination metadata (total, page, limit, pages).

    Examples
    --------
    >>> list_response = EventListResponse(
    ...     items=[event1, event2],
    ...     metadata={"total": 100, "page": 1, "limit": 20, "pages": 5}
    ... )
    """

    items: Annotated[
        list[EventResponse],
        Field(
            description="List of events",
        ),
    ]

    metadata: Annotated[
        dict[str, Any],
        Field(
            description="Pagination metadata",
            examples=[{"total": 100, "page": 1, "limit": 20, "pages": 5}],
        ),
    ]

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "title": "Team Meeting",
                        "description": "",
                        "start_datetime": "2026-03-15T14:00:00Z",
                        "end_datetime": "2026-03-15T15:00:00Z",
                        "all_day": False,
                        "location": "",
                        "color": "#A8D8EA",
                        "recurrence": None,
                        "invited_users": [],
                        "invited_groups": [],
                        "notification_rules": [],
                        "status": "confirmed",
                        "created_at": "2026-03-10T10:00:00Z",
                        "updated_at": "2026-03-10T10:00:00Z",
                        "owner_id": None,
                    }
                ],
                "metadata": {"total": 1, "page": 1, "limit": 20, "pages": 1},
            }
        }
    }
