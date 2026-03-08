"""
Example: Project model with team_member permission.

This example demonstrates how to use the @permission_checker decorator
with a real model that requires team-based access control.

Features:
- Team members can view and edit projects
- Only owner can delete projects
- Admins have full access
"""

from datetime import datetime

# Import to register the permission checker
from examples.permissions.team import is_team_member  # noqa: F401

from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument


@crud_model(
    endpoints={
        # List all projects - authenticated users only
        CRUDOperation.GET_ALL: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            path="/projects",
            enabled=True,
        ),
        # View project details - requires team membership
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member",
            path="/projects/{id}",
            enabled=True,
        ),
        # Create new project - any authenticated user
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            path="/projects",
            enabled=True,
        ),
        # Update project - requires team membership
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member",
            path="/projects/{id}",
            enabled=True,
        ),
        # Delete project - owner only
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.OWNER,
            path="/projects/{id}",
            enabled=True,
        ),
    }
)
class Project(BaseFastForgeDocument):
    """
    Project model with team-based access control.

    Attributes:
        name: Project name
        description: Project description
        status: Project status (active, completed, archived)
        team_member_ids: List of user IDs who are team members
        start_date: Project start date
        end_date: Project end date (optional)
        budget: Project budget (owner/admin only)
        tags: Project tags for categorization

    Permissions:
        - GET_ALL: Any authenticated user can list projects
        - GET_ONE: Team members (via team_member permission)
        - CREATE: Any authenticated user can create
        - UPDATE: Team members (via team_member permission)
        - DELETE: Owner only

    Examples:
        >>> # Creating a project
        >>> project = Project(
        ...     name="Website Redesign",
        ...     description="Redesign company website",
        ...     team_member_ids=["user123", "user456"],
        ...     status="active",
        ... )
        >>> await project.insert()
        >>>
        >>> # Team member checking
        >>> from app.core.context.types import UserContext, UserRole
        >>> user = UserContext(id="user123", email="user@example.com", role=UserRole.USER)
        >>> has_access = is_team_member(user, project)  # True
        >>>
        >>> # Non-team member
        >>> outsider = UserContext(
        ...     id="user999", email="outsider@example.com", role=UserRole.USER
        ... )
        >>> has_access = is_team_member(outsider, project)  # False
    """

    # Basic project information
    name: str
    description: str | None = None

    # Project status
    status: str = "active"  # active, completed, archived

    # Team access control
    team_member_ids: list[str] = []

    # Project timeline
    start_date: datetime | None = None
    end_date: datetime | None = None

    # Financial info (visible to owner/admin only)
    budget: float | None = None

    # Categorization
    tags: list[str] = []

    class Settings:
        """Beanie document settings."""

        name = "projects"
        use_state_management = True
        use_revision = True


# Example API usage
"""
# GET /api/projects
# - Returns list of all projects (user sees only projects they can access)
# - Requires authentication

# GET /api/projects/{id}
# - Returns project details
# - Requires: User must be team member, owner, or admin
# - 403 if not team member

# POST /api/projects
# - Creates new project
# - Requires authentication
# - Creator becomes owner automatically

# PUT /api/projects/{id}
# - Updates project
# - Requires: User must be team member, owner, or admin
# - 403 if not team member

# DELETE /api/projects/{id}
# - Deletes project
# - Requires: User must be owner or admin
# - 403 if not owner
"""
