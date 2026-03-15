"""
Period service for Kifekwa application.

This module provides business logic for period operations including
CRUD, visibility-based access control, and date range filtering.
"""

from __future__ import annotations

from datetime import date  # noqa: TC003
from typing import Any
from uuid import UUID

from beanie import PydanticObjectId  # noqa: TC002
from fastapi import HTTPException, status

from app.models.group import Group
from app.models.group_membership import GroupMembership, MembershipStatus
from app.models.period import Period, PeriodCategory
from app.schemas.period_schemas import (
    PeriodCreate,
    PeriodListResponse,
    PeriodResponse,
    PeriodUpdate,
)


class PeriodService:
    """
    Service class for period operations.

    Provides methods for creating, reading, updating, and deleting periods
    with visibility-based access control. Periods can be seen by:
    - The owner (creator) - always
    - Members of shared_with_groups (when visibility is "shared")

    All methods are static and async, following the established service patterns.
    """

    # =========================================================================
    # CREATE OPERATIONS
    # =========================================================================

    @staticmethod
    async def create(
        period_data: PeriodCreate,
        created_by: PydanticObjectId,
    ) -> PeriodResponse:
        """
        Create a new period.

        Parameters
        ----------
        period_data : PeriodCreate
            Period creation data from request body.
        created_by : PydanticObjectId
            ID of the user creating the period.

        Returns
        -------
        PeriodResponse
            Response DTO containing the created period.

        Raises
        ------
        HTTPException (400)
            If shared groups validation fails.
        HTTPException (500)
            If period creation fails.

        Notes
        -----
        - owner_id is automatically set by BaseFastForgeDocument's hook
        - If visibility is "shared", validates user is member of all specified groups
        """
        # Validate shared groups if visibility is shared
        if period_data.visibility == "shared":
            await PeriodService._validate_shared_groups(
                period_data.shared_with_groups,
                created_by,
            )

        period = Period(
            title=period_data.title,
            description=period_data.description,
            start_date=period_data.start_date,
            end_date=period_data.end_date,
            color=period_data.color,
            category=period_data.category,
            visibility=period_data.visibility,
            shared_with_groups=period_data.shared_with_groups,
            recurrence=period_data.recurrence,
            created_by=created_by,
        )

        try:
            await period.insert()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create period: {e!s}",
            ) from e

        return PeriodService._to_response(period)

    # =========================================================================
    # READ OPERATIONS
    # =========================================================================

    @staticmethod
    async def get(
        public_id: UUID,
        user_id: PydanticObjectId,
    ) -> PeriodResponse:
        """
        Get a period by public_id with visibility check.

        Parameters
        ----------
        public_id : UUID
            The period's public identifier.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        PeriodResponse
            Response DTO if found and user has access.

        Raises
        ------
        HTTPException (404)
            If period not found.
        HTTPException (403)
            If user doesn't have permission to view.

        Notes
        -----
        User can view period if:
        - User is the period owner
        - Period visibility is "shared" AND user is member of any shared_with_groups
        """
        period = await Period.find_by_public_id(public_id)

        if period is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Period with id '{public_id}' not found",
            )

        if not await PeriodService._can_view_period(period, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to view this period",
            )

        return PeriodService._to_response(period)

    @staticmethod
    async def list_periods(
        user_id: PydanticObjectId,
        start_date: date | None = None,
        end_date: date | None = None,
        category: PeriodCategory | None = None,
        visibility: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> PeriodListResponse:
        """
        List periods visible to user with optional filters.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the requesting user.
        start_date : date | None, optional
            Filter periods that end on or after this date.
        end_date : date | None, optional
            Filter periods that start on or before this date.
        category : PeriodCategory | None, optional
            Filter by category.
        visibility : str | None, optional
            Filter by visibility ("private" or "shared").
        page : int, optional
            Page number for pagination. Default 1.
        limit : int, optional
            Items per page. Default 20.

        Returns
        -------
        PeriodListResponse
            Paginated list of periods with metadata.

        Notes
        -----
        - Returns periods where user is owner OR member of shared groups
        - Date filters use overlap logic: period overlaps with [start_date, end_date]
        - Results sorted by start_date ascending
        """
        # Get all groups user is a member of
        user_group_public_ids = await PeriodService._get_user_group_public_ids(user_id)

        # Build visibility conditions
        # User can see periods where:
        # 1. They are the owner (any visibility)
        # 2. Visibility is "shared" AND user is in one of the shared groups
        visibility_conditions: list[dict[str, Any]] = [
            {"owner_id": user_id},
        ]

        if user_group_public_ids:
            visibility_conditions.append({
                "visibility": "shared",
                "shared_with_groups": {"$in": user_group_public_ids},
            })

        # Build main query
        query: dict[str, Any] = {
            "is_active": True,
            "$or": visibility_conditions,
        }

        # Apply date range filter (overlap logic)
        # Period overlaps with range if: period.start <= range.end AND period.end >= range.start
        if start_date is not None:
            query["end_date"] = {"$gte": start_date}

        if end_date is not None:
            query["start_date"] = {"$lte": end_date}

        # Apply category filter
        if category is not None:
            query["category"] = category.value

        # Apply visibility filter
        if visibility is not None:
            query["visibility"] = visibility

        # Calculate pagination
        skip = (page - 1) * limit

        # Execute query with sorting
        total = await Period.find(query).count()
        periods = await (
            Period.find(query)
            .sort("+start_date")
            .skip(skip)
            .limit(limit)
            .to_list()
        )

        # Convert to response DTOs
        items = [PeriodService._to_response(p) for p in periods]

        # Calculate pagination metadata
        pages = (total + limit - 1) // limit if limit > 0 else 0

        return PeriodListResponse(
            items=items,
            metadata={
                "total": total,
                "page": page,
                "limit": limit,
                "pages": pages,
            },
        )

    @staticmethod
    async def get_periods_in_range(
        user_id: PydanticObjectId,
        start_date: date,
        end_date: date,
    ) -> PeriodListResponse:
        """
        Get periods that overlap with a date range (for calendar display).

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the requesting user.
        start_date : date
            Start of the date range.
        end_date : date
            End of the date range.

        Returns
        -------
        PeriodListResponse
            List of periods overlapping with the range.

        Notes
        -----
        Uses overlap logic: period overlaps if
        period.start <= range.end AND period.end >= range.start
        """
        # Get user's groups
        user_group_public_ids = await PeriodService._get_user_group_public_ids(user_id)

        # Build visibility conditions
        visibility_conditions: list[dict[str, Any]] = [
            {"owner_id": user_id},
        ]

        if user_group_public_ids:
            visibility_conditions.append({
                "visibility": "shared",
                "shared_with_groups": {"$in": user_group_public_ids},
            })

        # Build query with overlap logic
        query: dict[str, Any] = {
            "is_active": True,
            "$or": visibility_conditions,
            "start_date": {"$lte": end_date},
            "end_date": {"$gte": start_date},
        }

        # Execute query
        periods = await (
            Period.find(query)
            .sort("+start_date")
            .limit(500)  # Reasonable limit for calendar view
            .to_list()
        )

        items = [PeriodService._to_response(p) for p in periods]

        return PeriodListResponse(
            items=items,
            metadata={
                "total": len(items),
                "page": 1,
                "limit": len(items),
                "pages": 1,
            },
        )

    # =========================================================================
    # UPDATE OPERATIONS
    # =========================================================================

    @staticmethod
    async def update(
        public_id: UUID,
        update_data: PeriodUpdate,
        user_id: PydanticObjectId,
    ) -> PeriodResponse:
        """
        Update a period (owner only).

        Parameters
        ----------
        public_id : UUID
            The period's public identifier.
        update_data : PeriodUpdate
            Partial update data.
        user_id : PydanticObjectId
            ID of the requesting user.

        Returns
        -------
        PeriodResponse
            Response DTO containing the updated period.

        Raises
        ------
        HTTPException (404)
            If period not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (400)
            If update validation fails.
        HTTPException (500)
            If update fails.
        """
        period = await Period.find_by_public_id(public_id)

        if period is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Period with id '{public_id}' not found",
            )

        if not period.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to update this period",
            )

        # Get update data (exclude None values)
        update_dict = update_data.model_dump(exclude_unset=True)

        # Validate shared_with_groups if being updated or visibility changed to shared
        new_visibility = update_dict.get("visibility", period.visibility)
        new_groups = update_dict.get("shared_with_groups", period.shared_with_groups)

        if new_visibility == "shared" and (
            "shared_with_groups" in update_dict or "visibility" in update_dict
        ):
            await PeriodService._validate_shared_groups(new_groups, user_id)

        # Validate date range if updating dates
        new_start = update_dict.get("start_date", period.start_date)
        new_end = update_dict.get("end_date", period.end_date)

        if new_end < new_start:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="end_date must be on or after start_date",
            )

        # Apply updates
        for field, value in update_dict.items():
            setattr(period, field, value)

        try:
            await period.save()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update period: {e!s}",
            ) from e

        return PeriodService._to_response(period)

    # =========================================================================
    # DELETE OPERATIONS
    # =========================================================================

    @staticmethod
    async def delete(
        public_id: UUID,
        user_id: PydanticObjectId,
    ) -> None:
        """
        Soft delete a period (owner only).

        Parameters
        ----------
        public_id : UUID
            The period's public identifier.
        user_id : PydanticObjectId
            ID of the requesting user.

        Raises
        ------
        HTTPException (404)
            If period not found.
        HTTPException (403)
            If user is not the owner.
        HTTPException (500)
            If deletion fails.
        """
        period = await Period.find_by_public_id(public_id)

        if period is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Period with id '{public_id}' not found",
            )

        if not period.is_owner(user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to delete this period",
            )

        try:
            await period.soft_delete(deleted_by=user_id)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete period: {e!s}",
            ) from e

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    @staticmethod
    async def _can_view_period(
        period: Period,
        user_id: PydanticObjectId,
    ) -> bool:
        """
        Check if user can view the period.

        Parameters
        ----------
        period : Period
            The period to check access for.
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
        2. Period is shared AND user is member of any shared group
        """
        # Check 1: Is user the owner?
        if period.is_owner(user_id):
            return True

        # Check 2: Is period shared and user in shared groups?
        if period.visibility == "shared" and period.shared_with_groups:
            user_group_public_ids = await PeriodService._get_user_group_public_ids(
                user_id
            )

            if user_group_public_ids:
                shared_set = set(period.shared_with_groups)
                user_set = set(user_group_public_ids)

                # Check intersection
                if shared_set & user_set:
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
    async def _validate_shared_groups(
        group_public_ids: list[str],
        user_id: PydanticObjectId,
    ) -> None:
        """
        Validate shared groups for period creation/update.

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
                detail="At least one group must be specified when visibility is 'shared'",
            )

        # Check 2: All groups must exist
        uuids: list[UUID] = []
        for gid in group_public_ids:
            try:
                uuids.append(UUID(gid))
            except (ValueError, AttributeError):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid group ID format: {gid}",
                ) from None

        existing_groups = await Group.find(
            {"public_id": {"$in": uuids}},
            Group.is_active == True,  # noqa: E712
        ).to_list()

        existing_ids = {str(g.public_id) for g in existing_groups}
        non_existing = [gid for gid in group_public_ids if gid not in existing_ids]

        if non_existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"The following groups do not exist: {', '.join(non_existing)}",
            )

        # Check 3: User must be member of all groups
        user_group_ids = await PeriodService._get_user_group_public_ids(user_id)
        user_group_set = set(user_group_ids)

        not_member_of = [gid for gid in group_public_ids if gid not in user_group_set]

        if not_member_of:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are not a member of: {', '.join(not_member_of)}",
            )

    @staticmethod
    def _to_response(period: Period) -> PeriodResponse:
        """
        Convert Period model to PeriodResponse DTO.

        Parameters
        ----------
        period : Period
            The period document.

        Returns
        -------
        PeriodResponse
            The response DTO.
        """
        return PeriodResponse(
            id=str(period.public_id),
            title=period.title,
            description=period.description,
            start_date=period.start_date,
            end_date=period.end_date,
            color=period.color,
            category=period.category,
            visibility=period.visibility,
            shared_with_groups=period.shared_with_groups,
            recurrence=period.recurrence,
            created_at=period.created_at,
            updated_at=period.updated_at,
            owner_id=str(period.owner_id) if period.owner_id else None,
        )
