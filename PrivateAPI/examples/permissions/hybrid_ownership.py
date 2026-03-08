"""Hybrid ownership permission checkers for user and group ownership."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from beanie import PydanticObjectId

from app.core.decorators import permission_checker
from app.core.enums.group_auth import GroupAuthLevel
from app.services.group_auth import GroupAuthService

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("user_or_group_owner")
async def is_user_or_group_owner(user: UserContext, resource: Any) -> bool:
    """
    Check if user is owner via direct ownership or group ownership.

    Hybrid ownership allows resources to be owned by either:
    - Individual users (via owner_id)
    - Groups (via group_id) where group owner has ownership rights

    Access is granted if:
    - User is an admin (full access)
    - User is the direct owner (owner_id matches)
    - User is the owner of the resource's group

    Args:
        user: The authenticated user context
        resource: The resource being accessed

    Returns:
        bool: True if user has ownership rights

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.DELETE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="user_or_group_owner",
        ...         ),
        ...     }
        ... )
        >>> class SharedDocument(BaseFastForgeDocument):
        ...     title: str
        ...     content: str
        ...     group_id: PydanticObjectId | None = None

    Notes:
        - Admins always have access
        - Direct owner_id takes precedence
        - Group ownership requires group_id field
        - Only GROUP_OWNER role grants ownership rights
    """
    from app.core.context.types import UserRole

    # Admins have full access
    if user.role == UserRole.ADMIN:
        return True

    # Check direct user ownership
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Check group ownership
    if hasattr(resource, "group_id") and resource.group_id is not None:
        return await GroupAuthService.verify_resource_group_access(
            user, resource, GroupAuthLevel.GROUP_OWNER
        )

    return False


@permission_checker("user_or_group_admin")
async def is_user_or_group_admin(user: UserContext, resource: Any) -> bool:
    """
    Check if user has admin rights via ownership or group admin role.

    Access is granted if:
    - User is an admin (full access)
    - User is the direct owner (owner_id matches)
    - User is admin or owner of the resource's group

    Args:
        user: The authenticated user context
        resource: The resource being accessed

    Returns:
        bool: True if user has admin rights

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="user_or_group_admin",
        ...         ),
        ...     }
        ... )
        >>> class SharedProject(BaseFastForgeDocument):
        ...     name: str
        ...     group_id: PydanticObjectId | None = None

    Notes:
        - Admins always have access
        - Direct owner has admin rights
        - Group admin and owner roles grant admin rights
        - Regular members and guests do not have admin rights
    """
    from app.core.context.types import UserRole

    # Admins have full access
    if user.role == UserRole.ADMIN:
        return True

    # Check direct user ownership (owners have admin rights)
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Check group admin privileges
    if hasattr(resource, "group_id") and resource.group_id is not None:
        return await GroupAuthService.verify_resource_group_access(
            user, resource, GroupAuthLevel.GROUP_ADMIN
        )

    return False


@permission_checker("user_or_group_member")
async def is_user_or_group_member(user: UserContext, resource: Any) -> bool:
    """
    Check if user has member access via ownership or group membership.

    Access is granted if:
    - User is an admin (full access)
    - User is the direct owner (owner_id matches)
    - User is any member of the resource's group (GUEST, MEMBER, ADMIN, OWNER)

    Args:
        user: The authenticated user context
        resource: The resource being accessed

    Returns:
        bool: True if user has member access

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.GET_ONE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="user_or_group_member",
        ...         ),
        ...     }
        ... )
        >>> class SharedResource(BaseFastForgeDocument):
        ...     name: str
        ...     group_id: PydanticObjectId | None = None

    Notes:
        - Admins always have access
        - Direct owner has member access
        - All group roles (GUEST, MEMBER, ADMIN, OWNER) grant member access
        - Non-members are denied access
    """
    from app.core.context.types import UserRole

    # Admins have full access
    if user.role == UserRole.ADMIN:
        return True

    # Check direct user ownership
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Check group membership (any role)
    if hasattr(resource, "group_id") and resource.group_id is not None:
        return await GroupAuthService.verify_resource_group_access(
            user, resource, GroupAuthLevel.GROUP_MEMBER
        )

    return False


@permission_checker("user_owner_or_group_member")
async def is_user_owner_or_group_member(user: UserContext, resource: Any) -> bool:
    """
    Check if user is direct owner OR a group member (stricter than user_or_group_member).

    This permission requires either:
    - Direct user ownership (owner_id matches), OR
    - Active group membership (any role)

    Unlike user_or_group_member, this does NOT grant access to group owners
    if they are not the direct owner. Useful for resources where individual
    ownership matters even within a group context.

    Access is granted if:
    - User is an admin (full access)
    - User is the direct owner (owner_id matches)
    - User is a member of the resource's group AND not relying on group ownership alone

    Args:
        user: The authenticated user context
        resource: The resource being accessed

    Returns:
        bool: True if user is direct owner or group member

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="user_owner_or_group_member",
        ...         ),
        ...     }
        ... )
        >>> class PersonalGroupDocument(BaseFastForgeDocument):
        ...     title: str
        ...     content: str
        ...     group_id: PydanticObjectId | None = None

    Notes:
        - Admins always have access
        - Individual owner_id is checked first
        - Group membership is secondary check
        - Use this when individual ownership should be respected even in groups
    """
    from app.core.context.types import UserRole

    # Admins have full access
    if user.role == UserRole.ADMIN:
        return True

    # Check direct user ownership first
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Check if user is a group member (but not relying on group ownership alone)
    if hasattr(resource, "group_id") and resource.group_id is not None:
        user_id = PydanticObjectId(user.id)
        group_id = resource.group_id
        return await GroupAuthService.is_group_member(user_id, group_id)

    return False
