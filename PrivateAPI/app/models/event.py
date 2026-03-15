"""
Event model for Kifekwa application.

This module contains the Event model and related sub-models for managing
calendar events with support for recurrence, invitations, and notifications.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from enum import Enum
from re import match
from typing import Annotated, ClassVar, Self

from pydantic import BaseModel, Field, field_validator, model_validator
from pymongo import ASCENDING, IndexModel

from app.models.base import BaseFastForgeDocument as BFFDocument

# =============================================================================
# CONSTANTS
# =============================================================================

# Day of week range for validation (0=Monday, 6=Sunday)
MIN_DAY_OF_WEEK = 0
MAX_DAY_OF_WEEK = 6

# =============================================================================
# ENUMS
# =============================================================================


class EventStatus(str, Enum):
    """
    Status of an event.

    Attributes
    ----------
    CONFIRMED : str
        Event is confirmed and will take place.
    TENTATIVE : str
        Event is tentatively scheduled, pending confirmation.
    CANCELLED : str
        Event has been cancelled.
    """

    CONFIRMED = "confirmed"
    TENTATIVE = "tentative"
    CANCELLED = "cancelled"


class RecurrenceFrequency(str, Enum):
    """
    Frequency of event recurrence.

    Attributes
    ----------
    DAILY : str
        Event repeats every N days.
    WEEKLY : str
        Event repeats every N weeks.
    MONTHLY : str
        Event repeats every N months.
    YEARLY : str
        Event repeats every N years.
    """

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class MonthlyMode(str, Enum):
    """
    Mode for monthly recurrence calculation.

    Attributes
    ----------
    DAY_OF_MONTH : str
        Repeat on the same day of month (e.g., every 15th).
    WEEKDAY_OF_MONTH : str
        Repeat on the Nth weekday of month (e.g., 2nd Tuesday).
    """

    DAY_OF_MONTH = "day_of_month"
    WEEKDAY_OF_MONTH = "weekday_of_month"


# =============================================================================
# EMBEDDED DOCUMENTS
# =============================================================================


class RecurrenceRule(BaseModel):
    """
    Recurrence rule for repeating events.

    Defines how an event repeats over time. Supports daily, weekly,
    monthly, and yearly patterns with configurable intervals.

    Attributes
    ----------
    frequency : RecurrenceFrequency
        How often the event repeats (daily, weekly, monthly, yearly).
    interval : int
        Number of frequency units between occurrences. Default 1.
    days_of_week : list[int]
        Days of week for weekly recurrence (0=Monday...6=Sunday).
    monthly_mode : MonthlyMode
        How to calculate monthly recurrence. Default DAY_OF_MONTH.
    weekday_ordinal : int | None
        Nth occurrence of weekday in month (1-5) for WEEKDAY_OF_MONTH mode.
    end_date : date | None
        Date after which recurrence stops. None means indefinite.
    max_occurrences : int | None
        Maximum number of occurrences. None means unlimited.
    excluded_dates : list[date]
        Specific dates to skip in the recurrence pattern.

    Examples
    --------
    Every Monday:
    >>> rule = RecurrenceRule(frequency=RecurrenceFrequency.WEEKLY, days_of_week=[0])

    Every 2nd Tuesday of the month:
    >>> rule = RecurrenceRule(
    ...     frequency=RecurrenceFrequency.MONTHLY,
    ...     monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
    ...     days_of_week=[1],
    ...     weekday_ordinal=2,
    ... )
    """

    frequency: Annotated[
        RecurrenceFrequency,
        Field(
            description="Recurrence frequency (daily, weekly, monthly, yearly)",
        ),
    ]

    interval: Annotated[
        int,
        Field(
            default=1,
            ge=1,
            le=365,
            description="Interval between occurrences",
            examples=[1, 2, 7],
        ),
    ]

    days_of_week: Annotated[
        list[int],
        Field(
            default_factory=list,
            description="Days of week for weekly recurrence (0=Monday...6=Sunday)",
            examples=[[0], [0, 2, 4], [1, 3]],
        ),
    ]

    monthly_mode: Annotated[
        MonthlyMode,
        Field(
            default=MonthlyMode.DAY_OF_MONTH,
            description="Monthly recurrence calculation mode",
        ),
    ]

    weekday_ordinal: Annotated[
        int | None,
        Field(
            default=None,
            ge=1,
            le=5,
            description="Nth weekday of month (1-5) for WEEKDAY_OF_MONTH mode",
            examples=[1, 2, 3],
        ),
    ]

    end_date: Annotated[
        date | None,
        Field(
            default=None,
            description="Date after which recurrence stops",
        ),
    ]

    max_occurrences: Annotated[
        int | None,
        Field(
            default=None,
            ge=1,
            description="Maximum number of occurrences",
            examples=[10, 52],
        ),
    ]

    excluded_dates: Annotated[
        list[date],
        Field(
            default_factory=list,
            description="Dates to exclude from recurrence",
        ),
    ]

    @field_validator("days_of_week")
    @classmethod
    def validate_days_of_week(cls, v: list[int]) -> list[int]:
        """
        Validate days_of_week values are 0-6.

        Parameters
        ----------
        v : list[int]
            List of day indices.

        Returns
        -------
        list[int]
            Sorted, deduplicated list of valid day indices.

        Raises
        ------
        ValueError
            If any day index is not in range 0-6.
        """
        for day in v:
            if day < MIN_DAY_OF_WEEK or day > MAX_DAY_OF_WEEK:
                msg = (
                    f"days_of_week values must be {MIN_DAY_OF_WEEK}-"
                    f"{MAX_DAY_OF_WEEK} (Monday-Sunday), got: {day}"
                )
                raise ValueError(msg)
        return sorted(set(v))

    @model_validator(mode="after")
    def validate_recurrence_coherence(self) -> Self:
        """
        Validate coherence between recurrence rule fields.

        Ensures that:
        - For WEEKDAY_OF_MONTH mode: weekday_ordinal must be set and
          days_of_week must contain exactly one day.

        Returns
        -------
        Self
            The validated RecurrenceRule instance.

        Raises
        ------
        ValueError
            If fields are inconsistent for the selected mode.
        """
        if self.monthly_mode == MonthlyMode.WEEKDAY_OF_MONTH:
            if self.weekday_ordinal is None:
                msg = (
                    "weekday_ordinal is required when monthly_mode "
                    "is WEEKDAY_OF_MONTH"
                )
                raise ValueError(msg)
            if len(self.days_of_week) != 1:
                msg = (
                    "days_of_week must contain exactly one day when "
                    "monthly_mode is WEEKDAY_OF_MONTH"
                )
                raise ValueError(msg)
        return self


class NotifRule(BaseModel):
    """
    Notification rule for an event.

    Defines when notifications should be sent before an event starts.
    Notifications are sent to all invited participants (users and groups).

    Attributes
    ----------
    offset_minutes : int
        Minutes before event start to send notification. Must be >= 0.

    Examples
    --------
    Notify everyone 15 minutes before:
    >>> rule = NotifRule(offset_minutes=15)

    Notify everyone 1 hour before:
    >>> rule = NotifRule(offset_minutes=60)
    """

    offset_minutes: Annotated[
        int,
        Field(
            ge=0,
            description="Minutes before event to send notification",
            examples=[15, 30, 60, 1440],
        ),
    ]


class EventOccurrenceOverride(BaseModel):
    """
    Override for a specific occurrence of a recurring event.

    Stores modifications to a single occurrence without affecting
    the parent recurring event or other occurrences.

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
        Override color for this occurrence.
    status : EventStatus | None
        Override status for this occurrence (e.g., CANCELLED).

    Examples
    --------
    Cancel a specific occurrence:
    >>> override = EventOccurrenceOverride(status=EventStatus.CANCELLED)

    Change time for one occurrence:
    >>> override = EventOccurrenceOverride(
    ...     start_datetime=datetime(2026, 3, 15, 15, 0),
    ...     end_datetime=datetime(2026, 3, 15, 16, 0),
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
            description="Override color for this occurrence",
        ),
    ]

    status: Annotated[
        EventStatus | None,
        Field(
            default=None,
            description="Override status for this occurrence",
        ),
    ]


# =============================================================================
# EVENT MODEL
# =============================================================================


class Event(BFFDocument):
    """
    Event model for calendar events with support for recurrence and notifications.

    Events are the core calendar entries in Kifekwa. They can be one-time
    or recurring, can have invitees (users and groups), and support
    configurable notification rules.

    Attributes
    ----------
    title : str
        Event title. Required, 1-200 characters.
    description : str
        Event description. Default empty, max 2000 characters.
    start_datetime : datetime
        Start date and time of the event. Required, UTC.
    end_datetime : datetime
        End date and time. Required, must be after start_datetime, UTC.
    all_day : bool
        Whether this is an all-day event. Default False.
    location : str
        Event location (text). Default empty, max 500 characters.
    color : str
        Event color in hex format (#RRGGBB). Default #A8D8EA (sky blue).
    recurrence : RecurrenceRule | None
        Recurrence configuration. None for one-time events.
    invited_users : list[str]
        List of invited user public_ids.
    invited_groups : list[str]
        List of invited group public_ids.
    notification_rules : list[NotifRule]
        Notification rules for this event.
    status : EventStatus
        Event status. Default CONFIRMED.

    Notes
    -----
    - Uses soft delete (is_active field from BaseFastForgeDocument)
    - Owner can update/delete; authenticated users can create/read
    - start_datetime must be before end_datetime (validated)
    - All datetime fields are stored in UTC
    """

    # =========================================================================
    # CLASS CONFIGURATION
    # =========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - events are deactivated, not permanently removed."""

    # =========================================================================
    # BASIC FIELDS
    # =========================================================================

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

    # =========================================================================
    # DATE/TIME FIELDS
    # =========================================================================

    start_datetime: Annotated[
        datetime,
        Field(
            description="Event start date and time (UTC)",
        ),
    ]

    end_datetime: Annotated[
        datetime,
        Field(
            description="Event end date and time (UTC, must be after start)",
        ),
    ]

    all_day: Annotated[
        bool,
        Field(
            default=False,
            description="Whether this is an all-day event",
        ),
    ]

    # =========================================================================
    # LOCATION AND APPEARANCE
    # =========================================================================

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
            examples=["#A8D8EA", "#FFD6A5", "#CDB4DB", "#CAFFBF"],
        ),
    ]

    # =========================================================================
    # RECURRENCE
    # =========================================================================

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Recurrence rule (None for one-time events)",
        ),
    ]

    # =========================================================================
    # INVITATIONS
    # =========================================================================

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
            description="List of invited group public_ids",
        ),
    ]

    # =========================================================================
    # NOTIFICATIONS
    # =========================================================================

    notification_rules: Annotated[
        list[NotifRule],
        Field(
            default_factory=list,
            description="Notification rules for this event",
        ),
    ]

    # =========================================================================
    # OCCURRENCE OVERRIDES
    # =========================================================================

    overrides: Annotated[
        dict[str, EventOccurrenceOverride],
        Field(
            default_factory=dict,
            description="Overrides for specific occurrences (key: ISO date string)",
        ),
    ]

    # =========================================================================
    # STATUS
    # =========================================================================

    status: Annotated[
        EventStatus,
        Field(
            default=EventStatus.CONFIRMED,
            description="Event status",
        ),
    ]

    # =========================================================================
    # VALIDATORS
    # =========================================================================

    @field_validator("color", mode="before")
    @classmethod
    def validate_hex_color(cls, value: str) -> str:
        """
        Validate and normalize color to uppercase hex format.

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

    @field_validator("start_datetime", "end_datetime", mode="before")
    @classmethod
    def ensure_timezone_aware(cls, value: datetime | str) -> datetime:
        """
        Ensure datetime fields are timezone-aware (UTC).

        Parameters
        ----------
        value : datetime | str
            Datetime value or ISO format string.

        Returns
        -------
        datetime
            Timezone-aware datetime in UTC.
        """
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    @model_validator(mode="after")
    def validate_datetime_range(self) -> Self:
        """
        Validate that end_datetime is after start_datetime.

        Returns
        -------
        Self
            The validated Event instance.

        Raises
        ------
        ValueError
            If end_datetime is not after start_datetime.
        """
        if self.end_datetime <= self.start_datetime:
            msg = "end_datetime must be after start_datetime"
            raise ValueError(msg)
        return self

    # =========================================================================
    # BEANIE SETTINGS
    # =========================================================================

    class Settings:
        """Beanie document settings for Event collection."""

        name = "events"
        """MongoDB collection name."""

        indexes: ClassVar[list[IndexModel]] = [
            # Index for user's events (most common query)
            IndexModel(
                [("owner_id", ASCENDING)],
                name="idx_owner_id",
            ),
            # Index for date range queries
            IndexModel(
                [("start_datetime", ASCENDING)],
                name="idx_start_datetime",
            ),
            # Composite index for user's events by date
            IndexModel(
                [("owner_id", ASCENDING), ("start_datetime", ASCENDING)],
                name="idx_owner_start",
            ),
            # Index for finding events user is invited to
            IndexModel(
                [("invited_users", ASCENDING)],
                name="idx_invited_users",
            ),
            # Index for finding events by group invitation
            IndexModel(
                [("invited_groups", ASCENDING)],
                name="idx_invited_groups",
            ),
            # Index for filtering by status
            IndexModel(
                [("status", ASCENDING)],
                name="idx_status",
            ),
            # Composite for active events by owner with date
            IndexModel(
                [
                    ("owner_id", ASCENDING),
                    ("is_active", ASCENDING),
                    ("start_datetime", ASCENDING),
                ],
                name="idx_owner_active_start",
            ),
        ]
