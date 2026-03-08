"""Query builder for Beanie ODM."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from beanie import PydanticObjectId

from app.api.query.params import (
    FilterParams,
    GroupFilterParams,
    PaginationParams,
    SortOrder,
    SortParams,
)

if TYPE_CHECKING:
    from beanie import Document
    from beanie.odm.queries.find import FindMany

    from app.core.context.types import UserContext
    from app.core.registry import ModelConfig


class QueryBuilder:
    """
    Query builder for constructing Beanie ODM queries.

    Handles pagination, filtering, and sorting based on model configuration
    and query parameters.

    Attributes
    ----------
    model_class : type[Document]
        The Beanie document model class.
    config : ModelConfig
        Model configuration with allowed fields.

    Examples
    --------
    Basic usage:

    >>> from app.models.user import User
    >>> builder = QueryBuilder(User, config)
    >>> pagination = PaginationParams(page=1, limit=10)
    >>> query = builder.build_query(pagination=pagination)
    >>> users = await query.to_list()

    With filtering:

    >>> filters = FilterParams(filters={"is_active": True})
    >>> query = builder.build_query(pagination=pagination, filters=filters)

    With sorting:

    >>> sort = SortParams(sort_by="created_at", sort_order=SortOrder.DESC)
    >>> query = builder.build_query(pagination=pagination, sort=sort)

    Notes
    -----
    - Only allows filtering/sorting on configured fields
    - Validates field names against model config
    - Returns Beanie FindMany query for execution
    """

    def __init__(self, model_class: type[Document], config: ModelConfig) -> None:
        """
        Initialize the query builder.

        Parameters
        ----------
        model_class : type[Document]
            The Beanie document model class.
        config : ModelConfig
            Model configuration with allowed fields.
        """
        self.model_class = model_class
        self.config = config

    async def build_query(
        self,
        pagination: PaginationParams | None = None,
        filters: FilterParams | None = None,
        sort: SortParams | None = None,
        group_filters: GroupFilterParams | None = None,
        user: UserContext | None = None,
    ) -> FindMany[Any]:
        """
        Build a Beanie query with pagination, filtering, and sorting.

        Parameters
        ----------
        pagination : PaginationParams | None, optional
            Pagination parameters.
        filters : FilterParams | None, optional
            Filter parameters.
        sort : SortParams | None, optional
            Sort parameters.
        group_filters : GroupFilterParams | None, optional
            Group filter parameters.
        user : UserContext | None, optional
            Current user context (required for my_groups filtering).

        Returns
        -------
        FindMany[Any]
            Beanie query ready for execution.

        Examples
        --------
        >>> builder = QueryBuilder(User, config)
        >>> pagination = PaginationParams(page=2, limit=20)
        >>> filters = FilterParams(filters={"role": "admin"})
        >>> sort = SortParams(sort_by="username", sort_order=SortOrder.ASC)
        >>> query = await builder.build_query(
        ...     pagination=pagination, filters=filters, sort=sort
        ... )
        >>> users = await query.to_list()

        With group filtering:

        >>> group_filters = GroupFilterParams(group_id="507f1f77bcf86cd799439011")
        >>> query = await builder.build_query(group_filters=group_filters)
        """
        # Build combined filter criteria
        filter_criteria: dict[str, Any] = {}

        # Apply regular filters
        if filters and filters.filters:
            regular_criteria = self._build_filter_criteria(filters)
            filter_criteria.update(regular_criteria)

        # Apply group filters
        if group_filters:
            group_criteria = await self._build_group_filter_criteria(group_filters, user)
            filter_criteria.update(group_criteria)

        # Start with base query using combined filters
        if filter_criteria:
            query = self.model_class.find(filter_criteria)
        else:
            query = self.model_class.find()

        # Apply sorting
        if sort and sort.sort_by:
            sort_field = self._build_sort_field(sort)
            if sort_field:
                query = query.sort(sort_field)

        # Apply pagination
        if pagination:
            query = query.skip(pagination.skip).limit(pagination.limit)

        return query

    def _build_filter_criteria(self, filters: FilterParams) -> dict[str, Any]:
        """
        Build MongoDB filter criteria from filter parameters.

        Parameters
        ----------
        filters : FilterParams
            Filter parameters.

        Returns
        -------
        dict[str, Any]
            MongoDB filter criteria.

        Notes
        -----
        - Only includes fields that are in filterable_fields
        - Ignores invalid field names
        """
        criteria: dict[str, Any] = {}

        for field_name, value in filters.filters.items():
            # Check if field is allowed for filtering
            if field_name not in self.config.filterable_fields:
                continue

            # Check if field exists in model
            if field_name not in self.model_class.model_fields:
                continue

            # Add to criteria
            criteria[field_name] = value

        return criteria

    def _build_sort_field(self, sort: SortParams) -> str | None:
        """
        Build MongoDB sort specification from sort parameters.

        Parameters
        ----------
        sort : SortParams
            Sort parameters.

        Returns
        -------
        str | None
            MongoDB sort specification or None if invalid.

        Notes
        -----
        - Only allows sorting on sortable_fields
        - Returns format compatible with Beanie's sort()
        """
        if not sort.sort_by:
            return None

        # Check if field is allowed for sorting
        if sort.sort_by not in self.config.sortable_fields:
            return None

        # Check if field exists in model
        if sort.sort_by not in self.model_class.model_fields:
            return None

        # Build sort specification - prefix with +/- for Beanie
        direction_prefix = "-" if sort.sort_order == SortOrder.DESC else "+"
        return f"{direction_prefix}{sort.sort_by}"

    async def _build_group_filter_criteria(
        self,
        group_filters: GroupFilterParams,
        user: UserContext | None = None,
    ) -> dict[str, Any]:
        """
        Build MongoDB filter criteria for group-based filtering.

        Parameters
        ----------
        group_filters : GroupFilterParams
            Group filter parameters.
        user : UserContext | None, optional
            Current user context (required for my_groups filtering).

        Returns
        -------
        dict[str, Any]
            MongoDB filter criteria for group filtering.

        Notes
        -----
        - If group_id is provided, filters by that specific group
        - If my_groups=True, filters by all groups where user is a member
        - Requires model to have a group_id field
        - my_groups requires user context and GroupMembership model

        Examples
        --------
        Filter by specific group:

        >>> criteria = await builder._build_group_filter_criteria(
        ...     GroupFilterParams(group_id="507f1f77bcf86cd799439011")
        ... )
        >>> # Returns: {"group_id": PydanticObjectId("507f1f77bcf86cd799439011")}

        Filter by user's groups:

        >>> criteria = await builder._build_group_filter_criteria(
        ...     GroupFilterParams(my_groups=True), user=current_user
        ... )
        >>> # Returns: {"group_id": {"$in": [group_id_1, group_id_2, ...]}}
        """
        criteria: dict[str, Any] = {}

        # Check if model has group_id field
        if "group_id" not in self.model_class.model_fields:
            return criteria

        # Filter by specific group
        if group_filters.group_id:
            criteria["group_id"] = PydanticObjectId(group_filters.group_id)

        # Filter by user's groups
        elif group_filters.my_groups and user:
            from app.models.group_membership import GroupMembership, MembershipStatus

            # Fetch all group memberships for the user
            memberships = await GroupMembership.find(
                {
                    "user_id": PydanticObjectId(user.id),
                    "status": MembershipStatus.ACTIVE,
                }
            ).to_list()

            # Extract group IDs
            group_ids = [membership.group_id for membership in memberships]

            # Filter by these groups
            if group_ids:
                criteria["group_id"] = {"$in": group_ids}
            else:
                # User has no group memberships, so return no results
                # Use a filter that will never match
                criteria["group_id"] = None

        return criteria

    async def count_total(
        self,
        filters: FilterParams | None = None,
        group_filters: GroupFilterParams | None = None,
        user: UserContext | None = None,
    ) -> int:
        """
        Count total items matching the filter criteria.

        Parameters
        ----------
        filters : FilterParams | None, optional
            Filter parameters.
        group_filters : GroupFilterParams | None, optional
            Group filter parameters.
        user : UserContext | None, optional
            Current user context (required for my_groups filtering).

        Returns
        -------
        int
            Total number of matching items.

        Examples
        --------
        >>> total = await builder.count_total()
        >>> print(f"Total users: {total}")

        With filters:

        >>> filters = FilterParams(filters={"is_active": True})
        >>> total = await builder.count_total(filters=filters)

        With group filters:

        >>> group_filters = GroupFilterParams(group_id="507f1f77bcf86cd799439011")
        >>> total = await builder.count_total(group_filters=group_filters)
        """
        # Build combined filter criteria
        filter_criteria: dict[str, Any] = {}

        # Apply regular filters
        if filters and filters.filters:
            regular_criteria = self._build_filter_criteria(filters)
            filter_criteria.update(regular_criteria)

        # Apply group filters
        if group_filters:
            group_criteria = await self._build_group_filter_criteria(group_filters, user)
            filter_criteria.update(group_criteria)

        # Return count with combined filters
        if filter_criteria:
            return await self.model_class.find(filter_criteria).count()

        return await self.model_class.find().count()
