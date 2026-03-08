"""Query parameter models for API endpoints."""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field, field_validator


class SortOrder(str, Enum):
    """Sort order enumeration."""

    ASC = "asc"
    DESC = "desc"


class PaginationParams(BaseModel):
    """
    Pagination parameters for list endpoints.

    Attributes
    ----------
    page : int
        Page number (1-indexed). Default: 1.
    limit : int
        Number of items per page. Default: 10, max: 100.
    skip : int
        Number of items to skip (computed from page and limit).

    Examples
    --------
    Default pagination:

    >>> params = PaginationParams()
    >>> params.page
    1
    >>> params.limit
    10
    >>> params.skip
    0

    Custom pagination:

    >>> params = PaginationParams(page=3, limit=20)
    >>> params.skip
    40

    Notes
    -----
    - Page numbers start at 1
    - Skip is automatically computed as (page - 1) * limit
    - Maximum limit is 100 items per page
    """

    page: Annotated[
        int,
        Query(
            ge=1,
            description="Page number (1-indexed)",
            examples=[1],
        ),
    ] = 1
    limit: Annotated[
        int,
        Query(
            ge=1,
            le=100,
            description="Number of items per page",
            examples=[10],
        ),
    ] = 10

    @property
    def skip(self) -> int:
        """Calculate number of items to skip based on page and limit."""
        return (self.page - 1) * self.limit

    @field_validator("page", mode="before")
    @classmethod
    def validate_page(cls, v: int | str) -> int:
        """Validate and convert page number."""
        try:
            page = int(v)
            if page < 1:
                return 1
            return page  # noqa: TRY300
        except (ValueError, TypeError):
            return 1

    @field_validator("limit", mode="before")
    @classmethod
    def validate_limit(cls, v: int | str) -> int:
        """Validate and convert limit."""
        try:
            limit = int(v)
            if limit < 1:
                return 10
            if limit > 100:  # noqa: PLR2004
                return 100
            return limit  # noqa: TRY300
        except (ValueError, TypeError):
            return 10


class SortParams(BaseModel):
    """
    Sort parameters for list endpoints.

    Attributes
    ----------
    sort_by : str | None
        Field name to sort by.
    sort_order : SortOrder
        Sort direction (asc or desc). Default: asc.

    Examples
    --------
    Sort by username ascending:

    >>> params = SortParams(sort_by="username")
    >>> params.sort_by
    'username'
    >>> params.sort_order
    <SortOrder.ASC: 'asc'>

    Sort by created_at descending:

    >>> params = SortParams(sort_by="created_at", sort_order=SortOrder.DESC)
    >>> params.sort_order
    <SortOrder.DESC: 'desc'>

    Notes
    -----
    - Default sort order is ascending
    - Sort field must be in model's sortable_fields configuration
    """

    sort_by: Annotated[
        str | None,
        Query(
            description="Field to sort by",
            examples=["username", "created_at"],
        ),
    ] = None
    sort_order: Annotated[
        SortOrder,
        Query(
            description="Sort direction (asc or desc)",
            examples=["asc", "desc"],
        ),
    ] = SortOrder.ASC

    @field_validator("sort_order", mode="before")
    @classmethod
    def validate_sort_order(cls, v: str | SortOrder) -> SortOrder:
        """Validate and convert sort order."""
        if isinstance(v, SortOrder):
            return v
        if isinstance(v, str):
            v_lower = v.lower()
            if v_lower in ("asc", "ascending", "1"):
                return SortOrder.ASC
            if v_lower in ("desc", "descending", "-1"):
                return SortOrder.DESC
        return SortOrder.ASC


class FilterParams(BaseModel):
    """
    Filter parameters for list endpoints.

    Supports dynamic filtering with key-value pairs where keys are field names
    and values are the filter criteria.

    Attributes
    ----------
    filters : dict[str, str | int | bool | None]
        Dictionary of field filters. Keys are field names, values are filter values.

    Examples
    --------
    Filter by email:

    >>> params = FilterParams(filters={"email": "user@example.com"})
    >>> params.filters
    {'email': 'user@example.com'}

    Multiple filters:

    >>> params = FilterParams(filters={"is_active": True, "role": "admin"})
    >>> params.filters
    {'is_active': True, 'role': 'admin'}

    Notes
    -----
    - Filter fields must be in model's filterable_fields configuration
    - Supports exact match filtering
    - Can be extended for advanced filtering (ranges, contains, etc.)
    """

    filters: dict[str, str | int | bool | None] = Field(
        default_factory=dict,
        description="Dynamic filters as key-value pairs",
    )

    @classmethod
    def from_query_params(cls, **kwargs: str | int | bool | None) -> FilterParams:
        """
        Create FilterParams from FastAPI query parameters.

        Parameters
        ----------
        **kwargs : str | int | bool | None
            Query parameters as keyword arguments.

        Returns
        -------
        FilterParams
            Filter parameters instance.

        Examples
        --------
        >>> params = FilterParams.from_query_params(
        ...     email="test@example.com", is_active=True
        ... )
        >>> params.filters
        {'email': 'test@example.com', 'is_active': True}
        """
        # Remove None values and pagination/sort params
        excluded_keys = {"page", "limit", "skip", "sort_by", "sort_order", "group_id", "my_groups"}
        filters: dict[str, str | int | bool | None] = {
            k: v for k, v in kwargs.items() if v is not None and k not in excluded_keys
        }
        return cls(filters=filters)


class GroupFilterParams(BaseModel):
    """
    Group-based filter parameters for list endpoints.

    Allows filtering resources by group ownership, supporting both
    specific group filtering and "my groups" filtering.

    Attributes
    ----------
    group_id : str | None
        Filter by specific group ID. If provided, only resources belonging
        to this group will be returned.
    my_groups : bool
        If True, filter to show only resources from groups where the current
        user is a member. Default: False.

    Examples
    --------
    Filter by specific group:

    >>> params = GroupFilterParams(group_id="507f1f77bcf86cd799439011")
    >>> params.group_id
    '507f1f77bcf86cd799439011'

    Filter by user's groups:

    >>> params = GroupFilterParams(my_groups=True)
    >>> params.my_groups
    True

    Notes
    -----
    - group_id and my_groups are mutually exclusive
    - my_groups requires authenticated user context
    - Only works with models that have a group_id field
    """

    group_id: Annotated[
        str | None,
        Query(
            description="Filter by specific group ID",
            examples=["507f1f77bcf86cd799439011"],
        ),
    ] = None

    my_groups: Annotated[
        bool,
        Query(
            description="Filter resources from groups where user is a member",
            examples=[True, False],
        ),
    ] = False

    @field_validator("group_id", mode="before")
    @classmethod
    def validate_group_id(cls, v: str | None) -> str | None:
        """Validate group ID format."""
        if v is None:
            return None
        # Strip whitespace
        v = v.strip()
        if not v:
            return None
        # Basic validation: should be 24 hex characters for ObjectId
        if len(v) != 24:  # noqa: PLR2004
            msg = "group_id must be a valid 24-character hex string"
            raise ValueError(msg)
        return v
