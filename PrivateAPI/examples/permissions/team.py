"""Team-based permission checkers."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("team_member")
def is_team_member(user: UserContext, resource: Any) -> bool:
    """
    Check if user is a team member with access to the resource.

    Access is granted if:
    - User is an admin or super admin (full access)
    - User is the owner of the resource
    - User is in the resource's team_member_ids list

    Args:
        user: The authenticated user context
        resource: The resource being accessed (must have team_member_ids attribute)

    Returns:
        bool: True if user is a team member, owner, or admin; False otherwise

    Examples:
        >>> from app.core.decorators import crud_model
        >>> from app.core.enums.crud import CRUDOperation
        >>> from app.core.registry import EndpointConfig
        >>> from app.core.enums.auth import AuthLevel
        >>>
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.READ: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="team_member",
        ...         ),
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="team_member",
        ...         ),
        ...     }
        ... )
        >>> class Project(BaseFastForgeDocument):
        ...     name: str
        ...     description: str | None = None
        ...     team_member_ids: list[str] = []
        ...     status: str = "active"

    Notes:
        - Admins always have access regardless of team membership
        - Owner always has access to their own resources
        - The resource must have a team_member_ids attribute (list of user IDs)
        - Returns False if the resource doesn't have the required attribute
    """
    from app.core.context.types import UserRole

    # Admins have full access to all resources
    if user.role == UserRole.ADMIN:
        return True

    # Owner has access to their own resources
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Team members have access
    if hasattr(resource, "team_member_ids") and user.id in resource.team_member_ids:
        return True

    # Deny access by default
    return False
