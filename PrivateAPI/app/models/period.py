"""
Period model for Kifekwa application.

This module contains the Period model for managing date-range entries
that appear as visual bands on the calendar (vacations, sprints, exams, etc.).
"""

from __future__ import annotations

from datetime import date  # noqa: TC003
from enum import Enum
from re import match
from typing import Annotated, ClassVar, Literal, Self

from pydantic import Field, field_validator, model_validator
from pymongo import ASCENDING, IndexModel

from app.models.base import BaseFastForgeDocument as BFFDocument
from app.models.event import RecurrenceRule  # noqa: TC001

# =============================================================================
# ENUMS
# =============================================================================


class PeriodCategory(str, Enum):
    """
    Category of a period.

    Attributes
    ----------
    SCHOOL_HOLIDAYS : str
        School vacation periods.
    PUBLIC_HOLIDAYS : str
        Public/national holidays.
    WORK_SPRINT : str
        Work sprints or project phases.
    EXAMS : str
        Examination periods.
    TRAVEL : str
        Travel or vacation periods.
    CUSTOM : str
        Custom user-defined period.
    """

    SCHOOL_HOLIDAYS = "school_holidays"
    PUBLIC_HOLIDAYS = "public_holidays"
    WORK_SPRINT = "work_sprint"
    EXAMS = "exams"
    TRAVEL = "travel"
    CUSTOM = "custom"


# =============================================================================
# PERIOD MODEL
# =============================================================================


class Period(BFFDocument):
    """
    Period model for date-range calendar entries.

    Periods are date-only entries without specific times, displayed as
    colored bands on the calendar. They can be private (visible only to owner)
    or shared with groups.

    Attributes
    ----------
    title : str
        Period title. Required, 1-200 characters.
    description : str
        Period description. Default empty, max 2000 characters.
    start_date : date
        Start date of the period. Required.
    end_date : date
        End date (inclusive). Required, must be >= start_date.
    color : str
        Period color in hex format (#RRGGBB). Default #FFD6A5 (pastel peach).
    category : PeriodCategory
        Period category. Default CUSTOM.
    visibility : Literal["private", "shared"]
        Visibility setting. Default "private".
    shared_with_groups : list[str]
        List of group public_ids that can view this period (when visibility is "shared").
    recurrence : RecurrenceRule | None
        Optional yearly recurrence rule for repeating periods.

    Notes
    -----
    - Uses soft delete (is_active field from BaseFastForgeDocument)
    - Owner can update/delete; visibility determines who can view
    - start_date must be <= end_date (validated)
    - Periods do NOT have notifications (unlike Events)
    """

    # =========================================================================
    # CLASS CONFIGURATION
    # =========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - periods are deactivated, not permanently removed."""

    # =========================================================================
    # BASIC FIELDS
    # =========================================================================

    title: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            description="Period title",
            examples=["Summer Vacation", "Sprint 12", "Midterm Exams"],
        ),
    ]

    description: Annotated[
        str,
        Field(
            default="",
            max_length=2000,
            description="Period description",
        ),
    ]

    # =========================================================================
    # DATE FIELDS
    # =========================================================================

    start_date: Annotated[
        date,
        Field(
            description="Period start date",
        ),
    ]

    end_date: Annotated[
        date,
        Field(
            description="Period end date (inclusive)",
        ),
    ]

    # =========================================================================
    # APPEARANCE
    # =========================================================================

    color: Annotated[
        str,
        Field(
            default="#FFD6A5",
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Period color in hex format (#RRGGBB)",
            examples=["#FFD6A5", "#CDB4DB", "#A8D8EA", "#CAFFBF"],
        ),
    ]

    category: Annotated[
        PeriodCategory,
        Field(
            default=PeriodCategory.CUSTOM,
            description="Period category",
        ),
    ]

    # =========================================================================
    # VISIBILITY
    # =========================================================================

    visibility: Annotated[
        Literal["private", "shared"],
        Field(
            default="private",
            description="Visibility setting: 'private' (owner only) or 'shared' (with groups)",
        ),
    ]

    shared_with_groups: Annotated[
        list[str],
        Field(
            default_factory=list,
            description="List of group public_ids that can view (when visibility is 'shared')",
        ),
    ]

    # =========================================================================
    # RECURRENCE
    # =========================================================================

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Optional yearly recurrence rule",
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

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        """
        Validate that end_date is >= start_date.

        Returns
        -------
        Self
            The validated Period instance.

        Raises
        ------
        ValueError
            If end_date is before start_date.
        """
        if self.end_date < self.start_date:
            msg = "end_date must be on or after start_date"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_shared_groups(self) -> Self:
        """
        Validate shared_with_groups is populated when visibility is 'shared'.

        Returns
        -------
        Self
            The validated Period instance.

        Raises
        ------
        ValueError
            If visibility is 'shared' but no groups specified.
        """
        if self.visibility == "shared" and not self.shared_with_groups:
            msg = "At least one group must be specified when visibility is 'shared'"
            raise ValueError(msg)
        return self

    # =========================================================================
    # BEANIE SETTINGS
    # =========================================================================

    class Settings:
        """Beanie document settings for Period collection."""

        name = "periods"
        """MongoDB collection name."""

        indexes: ClassVar[list[IndexModel]] = [
            # Index for user's periods (most common query)
            IndexModel(
                [("owner_id", ASCENDING)],
                name="idx_owner_id",
            ),
            # Index for date range queries
            IndexModel(
                [("start_date", ASCENDING)],
                name="idx_start_date",
            ),
            IndexModel(
                [("end_date", ASCENDING)],
                name="idx_end_date",
            ),
            # Composite index for user's periods by date
            IndexModel(
                [("owner_id", ASCENDING), ("start_date", ASCENDING)],
                name="idx_owner_start",
            ),
            # Index for shared periods (groups lookup)
            IndexModel(
                [("shared_with_groups", ASCENDING)],
                name="idx_shared_groups",
            ),
            # Index for filtering by category
            IndexModel(
                [("category", ASCENDING)],
                name="idx_category",
            ),
            # Index for visibility filtering
            IndexModel(
                [("visibility", ASCENDING)],
                name="idx_visibility",
            ),
            # Composite for active periods by owner with date range
            IndexModel(
                [
                    ("owner_id", ASCENDING),
                    ("is_active", ASCENDING),
                    ("start_date", ASCENDING),
                    ("end_date", ASCENDING),
                ],
                name="idx_owner_active_dates",
            ),
        ]
