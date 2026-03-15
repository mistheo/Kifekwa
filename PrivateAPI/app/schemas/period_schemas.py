"""
Period Pydantic schemas for Kifekwa API.

This module contains request/response schemas for the Period CRUD endpoints,
including validation for date ranges and hex color format.
"""

from __future__ import annotations

from datetime import date, datetime
from re import match
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.event import RecurrenceRule
from app.models.period import PeriodCategory

# =============================================================================
# REQUEST SCHEMAS
# =============================================================================


class PeriodCreate(BaseModel):
    """
    Request schema for creating a new period.

    Validates that end_date is >= start_date and that color is in valid hex format.

    Attributes
    ----------
    title : str
        Period title. Required, 1-200 characters.
    description : str
        Period description. Optional, max 2000 characters.
    start_date : date
        Start date of the period. Required.
    end_date : date
        End date (inclusive). Required, must be >= start_date.
    color : str
        Period color in hex format (#RRGGBB). Default #FFD6A5.
    category : PeriodCategory
        Period category. Default CUSTOM.
    visibility : Literal["private", "shared"]
        Visibility setting. Default "private".
    shared_with_groups : list[str]
        Group public_ids that can view (required when visibility is "shared").
    recurrence : RecurrenceRule | None
        Optional recurrence rule for repeating periods.

    Examples
    --------
    >>> period = PeriodCreate(
    ...     title="Summer Vacation",
    ...     start_date=date(2026, 7, 1),
    ...     end_date=date(2026, 7, 31),
    ... )
    """

    title: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            description="Period title",
            examples=["Summer Vacation", "Sprint 12", "Exam Week"],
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

    start_date: Annotated[
        date,
        Field(
            description="Period start date",
            examples=["2026-07-01"],
        ),
    ]

    end_date: Annotated[
        date,
        Field(
            description="Period end date (inclusive)",
            examples=["2026-07-31"],
        ),
    ]

    color: Annotated[
        str,
        Field(
            default="#FFD6A5",
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Period color in hex format (#RRGGBB)",
            examples=["#FFD6A5", "#CDB4DB", "#A8D8EA"],
        ),
    ]

    category: Annotated[
        PeriodCategory,
        Field(
            default=PeriodCategory.CUSTOM,
            description="Period category",
        ),
    ]

    visibility: Annotated[
        Literal["private", "shared"],
        Field(
            default="private",
            description="Visibility: 'private' (owner only) or 'shared' (with groups)",
        ),
    ]

    shared_with_groups: Annotated[
        list[str],
        Field(
            default_factory=list,
            description="Group public_ids that can view (required when visibility is 'shared')",
        ),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Optional recurrence rule for repeating periods",
        ),
    ]

    @field_validator("color", mode="before")
    @classmethod
    def validate_and_normalize_color(cls, value: str) -> str:
        """Validate hex color format and normalize to uppercase."""
        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "color must be in hex format #RRGGBB"
            raise ValueError(msg)
        return value.upper()

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        """Validate that end_date is >= start_date."""
        if self.end_date < self.start_date:
            msg = "end_date must be on or after start_date"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_shared_visibility(self) -> Self:
        """Validate shared_with_groups is populated when visibility is 'shared'."""
        if self.visibility == "shared" and not self.shared_with_groups:
            msg = "At least one group must be specified when visibility is 'shared'"
            raise ValueError(msg)
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Summer Vacation",
                "description": "Family vacation to the beach",
                "start_date": "2026-07-01",
                "end_date": "2026-07-31",
                "color": "#FFD6A5",
                "category": "travel",
                "visibility": "private",
            }
        }
    }


class PeriodUpdate(BaseModel):
    """
    Request schema for updating an existing period.

    All fields are optional - only provided fields will be updated.

    Attributes
    ----------
    title : str | None
        Period title. 1-200 characters if provided.
    description : str | None
        Period description. Max 2000 characters if provided.
    start_date : date | None
        Start date of the period.
    end_date : date | None
        End date (inclusive). Must be >= start_date if both provided.
    color : str | None
        Period color in hex format (#RRGGBB) if provided.
    category : PeriodCategory | None
        Period category.
    visibility : Literal["private", "shared"] | None
        Visibility setting.
    shared_with_groups : list[str] | None
        Group public_ids that can view.
    recurrence : RecurrenceRule | None
        Recurrence rule.

    Examples
    --------
    >>> update = PeriodUpdate(title="Extended Vacation", end_date=date(2026, 8, 15))
    """

    title: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=200,
            description="Period title",
        ),
    ]

    description: Annotated[
        str | None,
        Field(
            default=None,
            max_length=2000,
            description="Period description",
        ),
    ]

    start_date: Annotated[
        date | None,
        Field(
            default=None,
            description="Period start date",
        ),
    ]

    end_date: Annotated[
        date | None,
        Field(
            default=None,
            description="Period end date (inclusive)",
        ),
    ]

    color: Annotated[
        str | None,
        Field(
            default=None,
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Period color in hex format (#RRGGBB)",
        ),
    ]

    category: Annotated[
        PeriodCategory | None,
        Field(
            default=None,
            description="Period category",
        ),
    ]

    visibility: Annotated[
        Literal["private", "shared"] | None,
        Field(
            default=None,
            description="Visibility setting",
        ),
    ]

    shared_with_groups: Annotated[
        list[str] | None,
        Field(
            default=None,
            description="Group public_ids that can view",
        ),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(
            default=None,
            description="Recurrence rule",
        ),
    ]

    @field_validator("color", mode="before")
    @classmethod
    def validate_and_normalize_color(cls, value: str | None) -> str | None:
        """Validate hex color format and normalize to uppercase if provided."""
        if value is None:
            return None
        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "color must be in hex format #RRGGBB"
            raise ValueError(msg)
        return value.upper()

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        """Validate date range if both dates are provided."""
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            msg = "end_date must be on or after start_date"
            raise ValueError(msg)
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Extended Vacation",
                "end_date": "2026-08-15",
            }
        }
    }


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================


class PeriodResponse(BaseModel):
    """
    Response schema for a single period.

    Contains all period fields plus metadata fields from the database.

    Attributes
    ----------
    id : str
        Period's unique identifier (public_id as UUID string).
    title : str
        Period title.
    description : str
        Period description.
    start_date : date
        Period start date.
    end_date : date
        Period end date (inclusive).
    color : str
        Period color in hex format.
    category : PeriodCategory
        Period category.
    visibility : str
        Visibility setting.
    shared_with_groups : list[str]
        Group public_ids that can view.
    recurrence : RecurrenceRule | None
        Recurrence rule if any.
    created_at : datetime
        Period creation timestamp.
    updated_at : datetime
        Period last update timestamp.
    owner_id : str | None
        Public ID of the period owner.
    """

    id: Annotated[
        str,
        Field(
            description="Period's unique identifier (UUID)",
            examples=["550e8400-e29b-41d4-a716-446655440000"],
        ),
    ]

    title: Annotated[
        str,
        Field(description="Period title"),
    ]

    description: Annotated[
        str,
        Field(description="Period description"),
    ]

    start_date: Annotated[
        date,
        Field(description="Period start date"),
    ]

    end_date: Annotated[
        date,
        Field(description="Period end date (inclusive)"),
    ]

    color: Annotated[
        str,
        Field(description="Period color in hex format (#RRGGBB)"),
    ]

    category: Annotated[
        PeriodCategory,
        Field(description="Period category"),
    ]

    visibility: Annotated[
        str,
        Field(description="Visibility setting"),
    ]

    shared_with_groups: Annotated[
        list[str],
        Field(description="Group public_ids that can view"),
    ]

    recurrence: Annotated[
        RecurrenceRule | None,
        Field(description="Recurrence rule if any"),
    ]

    created_at: Annotated[
        datetime,
        Field(description="Period creation timestamp"),
    ]

    updated_at: Annotated[
        datetime,
        Field(description="Period last update timestamp"),
    ]

    owner_id: Annotated[
        str | None,
        Field(
            default=None,
            description="Public ID of the period owner",
        ),
    ]

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "title": "Summer Vacation",
                "description": "Family vacation",
                "start_date": "2026-07-01",
                "end_date": "2026-07-31",
                "color": "#FFD6A5",
                "category": "travel",
                "visibility": "private",
                "shared_with_groups": [],
                "recurrence": None,
                "created_at": "2026-03-10T10:00:00Z",
                "updated_at": "2026-03-10T10:00:00Z",
                "owner_id": "660e8400-e29b-41d4-a716-446655440001",
            }
        },
    }


class PeriodListResponse(BaseModel):
    """
    Response schema for a paginated list of periods.

    Contains a list of periods and pagination metadata.

    Attributes
    ----------
    items : list[PeriodResponse]
        List of period responses.
    metadata : dict[str, Any]
        Pagination metadata (total, page, limit, pages).
    """

    items: Annotated[
        list[PeriodResponse],
        Field(description="List of periods"),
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
                        "title": "Summer Vacation",
                        "description": "",
                        "start_date": "2026-07-01",
                        "end_date": "2026-07-31",
                        "color": "#FFD6A5",
                        "category": "travel",
                        "visibility": "private",
                        "shared_with_groups": [],
                        "recurrence": None,
                        "created_at": "2026-03-10T10:00:00Z",
                        "updated_at": "2026-03-10T10:00:00Z",
                        "owner_id": None,
                    }
                ],
                "metadata": {"total": 1, "page": 1, "limit": 20, "pages": 1},
            }
        }
    }
