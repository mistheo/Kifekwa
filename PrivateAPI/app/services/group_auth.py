"""
Group authentication and authorization service for kifekwa framework.

This module provides services for verifying group membership, roles,
and permissions for group-based access control.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from beanie import PydanticObjectId

from app.core.enums.group_auth import GroupAuthLevel
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus

if TYPE_CHECKING:
    from app.core.context.types import UserContext
    from app.models.base import BaseFastForgeDocument


class GroupAuthService:
    """
    Service for group-based authentication and authorization.

    Provides methods to verify group membership, check roles, and validate
    permissions for group-related operations.

    Examples
    --------
    Check if user is a member of a group:

    >>> service = GroupAuthService()
    >>> is_member = await service.is_group_member(user_context, group_id)

    Check if user has admin privileges:

    >>> is_admin = await service.is_group_admin(user_context, group_id)

    Verify access level:

    >>> has_access = await service.verify_group_access(
    ...     user_context, group_id, GroupAuthLevel.GROUP_ADMIN
    ... )
    """

    @staticmethod
    async def get_user_membership(
        user_id: PydanticObjectId,
        group_id: PydanticObjectId,
    ) -> GroupMembership | None:
        """
        Get user's membership in a specific group.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the user
        group_id : PydanticObjectId
            ID of the group

        Returns
        -------
        GroupMembership | None
            The membership record if found, None otherwise

        Examples
        --------
        >>> membership = await GroupAuthService.get_user_membership(user.id, group.id)
        >>> if membership:
        ...     print(f"User role: {membership.role}")
        """
        return await GroupMembership.find_one(
            GroupMembership.user_id == user_id,
            GroupMembership.group_id == group_id,
            GroupMembership.is_active == True,  # noqa: E712
        )

    @staticmethod
    async def is_group_member(
        user_id: PydanticObjectId,
        group_id: PydanticObjectId,
        require_active: bool = True,
    ) -> bool:
        """
        Check if user is a member of the group.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the user
        group_id : PydanticObjectId
            ID of the group
        require_active : bool, optional
            If True, only count ACTIVE memberships. Default is True.

        Returns
        -------
        bool
            True if user is a member, False otherwise

        Examples
        --------
        >>> is_member = await GroupAuthService.is_group_member(user.id, group.id)
        >>> if is_member:
        ...     print("Access granted")
        """
        query_conditions = [
            GroupMembership.user_id == user_id,
            GroupMembership.group_id == group_id,
            GroupMembership.is_active == True,  # noqa: E712
        ]

        if require_active:
            query_conditions.append(GroupMembership.status == MembershipStatus.ACTIVE)

        membership = await GroupMembership.find_one(*query_conditions)
        return membership is not None

    @staticmethod
    async def is_group_admin(
        user_id: PydanticObjectId,
        group_id: PydanticObjectId,
    ) -> bool:
        """
        Check if user has admin privileges in the group.

        Admin privileges include ADMIN and OWNER roles.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the user
        group_id : PydanticObjectId
            ID of the group

        Returns
        -------
        bool
            True if user is admin or owner, False otherwise

        Examples
        --------
        >>> is_admin = await GroupAuthService.is_group_admin(user.id, group.id)
        >>> if is_admin:
        ...     print("Admin access granted")
        """
        membership = await GroupMembership.find_one(
            GroupMembership.user_id == user_id,
            GroupMembership.group_id == group_id,
            GroupMembership.is_active == True,  # noqa: E712
            GroupMembership.status == MembershipStatus.ACTIVE,
        )

        if membership is None:
            return False

        return membership.role in (GroupRole.ADMIN, GroupRole.OWNER)

    @staticmethod
    async def is_group_owner(
        user_id: PydanticObjectId,
        group_id: PydanticObjectId,
    ) -> bool:
        """
        Check if user is the owner of the group.

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the user
        group_id : PydanticObjectId
            ID of the group

        Returns
        -------
        bool
            True if user is the owner, False otherwise

        Examples
        --------
        >>> is_owner = await GroupAuthService.is_group_owner(user.id, group.id)
        >>> if is_owner:
        ...     print("Owner access granted")
        """
        membership = await GroupMembership.find_one(
            GroupMembership.user_id == user_id,
            GroupMembership.group_id == group_id,
            GroupMembership.is_active == True,  # noqa: E712
            GroupMembership.status == MembershipStatus.ACTIVE,
            GroupMembership.role == GroupRole.OWNER,
        )

        return membership is not None

    @staticmethod
    async def has_group_role(
        user_id: PydanticObjectId,
        group_id: PydanticObjectId,
        required_role: GroupRole,
    ) -> bool:
        """
        Check if user has at least the required role in the group.

        Uses GroupRole hierarchy: GUEST < MEMBER < ADMIN < OWNER

        Parameters
        ----------
        user_id : PydanticObjectId
            ID of the user
        group_id : PydanticObjectId
            ID of the group
        required_role : GroupRole
            Minimum required role

        Returns
        -------
        bool
            True if user has the required role or higher, False otherwise

        Examples
        --------
        >>> has_role = await GroupAuthService.has_group_role(
        ...     user.id, group.id, GroupRole.MEMBER
        ... )
        >>> if has_role:
        ...     print("User has member privileges or higher")
        """
        membership = await GroupAuthService.get_user_membership(user_id, group_id)

        if membership is None:
            return False

        # Only active memberships count
        if membership.status != MembershipStatus.ACTIVE:
            return False

        # Check role hierarchy
        role_hierarchy = {
            GroupRole.GUEST: 0,
            GroupRole.MEMBER: 1,
            GroupRole.ADMIN: 2,
            GroupRole.OWNER: 3,
        }

        user_role_level = role_hierarchy[membership.role]
        required_role_level = role_hierarchy[required_role]

        return user_role_level >= required_role_level

    @staticmethod
    async def verify_group_access(
        user_context: UserContext,
        group_id: PydanticObjectId,
        auth_level: GroupAuthLevel,
    ) -> bool:
        """
        Verify if user has required access level for a group.

        Parameters
        ----------
        user_context : UserContext
            Current user context
        group_id : PydanticObjectId
            ID of the group to check access for
        auth_level : GroupAuthLevel
            Required authentication level

        Returns
        -------
        bool
            True if user has required access, False otherwise

        Examples
        --------
        >>> has_access = await GroupAuthService.verify_group_access(
        ...     current_user, group.id, GroupAuthLevel.GROUP_ADMIN
        ... )
        >>> if has_access:
        ...     print("Access granted")

        Notes
        -----
        - GROUP_MEMBER: Any active member (GUEST, MEMBER, ADMIN, OWNER)
        - GROUP_ADMIN: ADMIN or OWNER role required
        - GROUP_OWNER: OWNER role required
        """
        # Convert user ID from string to PydanticObjectId
        user_id = PydanticObjectId(user_context.id)

        if auth_level == GroupAuthLevel.GROUP_MEMBER:
            return await GroupAuthService.is_group_member(user_id, group_id)

        if auth_level == GroupAuthLevel.GROUP_ADMIN:
            return await GroupAuthService.is_group_admin(user_id, group_id)

        if auth_level == GroupAuthLevel.GROUP_OWNER:
            return await GroupAuthService.is_group_owner(user_id, group_id)

        return False

    @staticmethod
    async def verify_resource_group_access(
        user_context: UserContext,
        resource: BaseFastForgeDocument,
        auth_level: GroupAuthLevel,
    ) -> bool:
        """
        Verify if user has required access level for a resource's group.

        This method extracts the group_id from the resource and verifies access.
        The resource must have a group_id attribute.

        Parameters
        ----------
        user_context : UserContext
            Current user context
        resource : BaseFastForgeDocument
            Resource to check group access for
        auth_level : GroupAuthLevel
            Required authentication level

        Returns
        -------
        bool
            True if user has required access, False otherwise

        Raises
        ------
        AttributeError
            If resource doesn't have a group_id attribute

        Examples
        --------
        >>> has_access = await GroupAuthService.verify_resource_group_access(
        ...     current_user, project, GroupAuthLevel.GROUP_MEMBER
        ... )
        >>> if has_access:
        ...     print("User can access this project")

        Notes
        -----
        - Resource must have a group_id attribute (PydanticObjectId)
        - If group_id is None, returns False
        """
        if not hasattr(resource, "group_id"):
            msg = f"Resource {type(resource).__name__} does not have a " f"group_id attribute"
            raise AttributeError(msg)

        group_id = resource.group_id

        if group_id is None:
            return False

        return await GroupAuthService.verify_group_access(user_context, group_id, auth_level)
