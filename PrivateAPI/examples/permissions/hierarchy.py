"""Hierarchical permission checkers for manager and admin roles."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("manager_or_owner")
def is_manager_or_owner(user: UserContext, resource: Any) -> bool:
    """
    Check if user is a manager or owner of the resource.

    Access hierarchy (from highest to lowest):
    1. Super Admin - Full access to all resources
    2. Admin - Full access to all resources
    3. Manager - Access to resources where user is in manager_ids
    4. Team Manager - Access to resources in teams they manage
    5. Owner - Access to resources they own

    Args:
        user: The authenticated user context
        resource: The resource being accessed

    Returns:
        bool: True if user is super admin, admin, manager, team manager, or owner

    Examples:
        >>> from app.models.base import BaseFastForgeDocument
        >>> from app.core.decorators import crud_model
        >>> from app.core.enums.crud import CRUDOperation
        >>> from app.core.registry import EndpointConfig
        >>> from app.core.enums.auth import AuthLevel
        >>>
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="manager_or_owner",
        ...         ),
        ...         CRUDOperation.DELETE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="manager_or_owner",
        ...         ),
        ...     }
        ... )
        >>> class Task(BaseFastForgeDocument):
        ...     title: str
        ...     description: str | None = None
        ...     manager_ids: list[str] = []
        ...     team_id: str | None = None
        ...     status: str = "pending"

    Notes:
        - Super admins and admins always have access
        - Managers (in manager_ids) have access
        - Team managers (users managing the resource's team) have access
        - Owner always has access
        - Requires UserContext to have managed_team_ids for team manager check
    """
    from app.core.context.types import UserRole

    # Admins have unrestricted access
    if user.role == UserRole.ADMIN:
        return True

    # Check if user is the owner
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Check if user is a manager for this resource
    if hasattr(resource, "manager_ids") and user.id in resource.manager_ids:
        return True

    # Check if user manages the team this resource belongs to
    # Note: This requires UserContext to be extended with managed_team_ids
    if hasattr(resource, "team_id") and hasattr(user, "managed_team_ids"):
        if resource.team_id and resource.team_id in user.managed_team_ids:
            return True

    # Deny access by default
    return False


@permission_checker("project_admin")
def is_project_admin(user: UserContext, resource: Any) -> bool:
    """
    Check if user has admin privileges for a project.

    Access levels:
    - Site admins (super admin, admin): Full access to all projects
    - Project admins (in admin_ids): Full access to specific projects
    - Department heads: Access to projects in their department

    Args:
        user: The authenticated user context
        resource: The project resource

    Returns:
        bool: True if user has admin privileges for the project

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="project_admin",
        ...         ),
        ...         CRUDOperation.DELETE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="project_admin",
        ...         ),
        ...     }
        ... )
        >>> class DepartmentResource(BaseFastForgeDocument):
        ...     name: str
        ...     department_id: str
        ...     admin_ids: list[str] = []
        ...     resource_type: str = "equipment"

    Notes:
        - Site-wide admins always have access
        - Project-specific admins (in admin_ids) have access
        - Department heads need department_head_for attribute in UserContext
        - Resource must have department_id for department head check
    """
    from app.core.context.types import UserRole

    # Site-wide admins have full access
    if user.role == UserRole.ADMIN:
        return True

    # Project-specific admins have access
    if hasattr(resource, "admin_ids") and user.id in resource.admin_ids:
        return True

    # Department heads can access projects in their department
    # Note: Requires UserContext to be extended with department_head_for
    if hasattr(resource, "department_id") and hasattr(user, "department_head_for"):
        if resource.department_id and resource.department_id in user.department_head_for:
            return True

    # Deny access by default
    return False
