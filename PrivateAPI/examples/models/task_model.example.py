"""
Example: Task model with manager_or_owner permission.

This example demonstrates hierarchical permission checking where managers
and owners have different levels of access.

Features:
- Managers can view and edit tasks in their scope
- Owners can manage their own tasks
- Team managers can access tasks in their teams
- Admins have full access
"""

from datetime import datetime

# Import to register the permission checker
from examples.permissions.hierarchy import is_manager_or_owner  # noqa: F401

from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument


@crud_model(
    endpoints={
        # List all tasks - authenticated users only
        CRUDOperation.GET_ALL: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            path="/tasks",
            enabled=True,
        ),
        # View task details - requires manager or ownership
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
            path="/tasks/{id}",
            enabled=True,
        ),
        # Create new task - any authenticated user
        CRUDOperation.CREATE: EndpointConfig(
            auth_level=AuthLevel.AUTHENTICATED,
            path="/tasks",
            enabled=True,
        ),
        # Update task - requires manager or ownership
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
            path="/tasks/{id}",
            enabled=True,
        ),
        # Delete task - requires manager or ownership
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
            path="/tasks/{id}",
            enabled=True,
        ),
    }
)
class Task(BaseFastForgeDocument):
    """
    Task model with hierarchical manager-based access control.

    Attributes:
        title: Task title
        description: Detailed task description
        status: Task status (pending, in_progress, completed, cancelled)
        priority: Task priority (low, medium, high, urgent)
        manager_ids: List of user IDs who can manage this task
        team_id: Team this task belongs to (for team manager access)
        assignee_id: User assigned to this task
        due_date: Task deadline
        estimated_hours: Estimated time to complete
        actual_hours: Actual time spent (owner/manager only)

    Permissions:
        - GET_ALL: Any authenticated user can list tasks
        - GET_ONE: Managers or owner (via manager_or_owner permission)
        - CREATE: Any authenticated user can create
        - UPDATE: Managers or owner (via manager_or_owner permission)
        - DELETE: Managers or owner (via manager_or_owner permission)

    Access Hierarchy:
        1. Super Admin - Full access
        2. Admin - Full access
        3. Managers (in manager_ids) - Can manage specific tasks
        4. Team Managers - Can manage tasks in their teams
        5. Owner - Can manage their own tasks

    Examples:
        >>> # Creating a task with managers
        >>> task = Task(
        ...     title="Implement feature X",
        ...     description="Add new feature to the application",
        ...     manager_ids=["manager123", "manager456"],
        ...     team_id="team_backend",
        ...     status="pending",
        ...     priority="high",
        ... )
        >>> await task.insert()
        >>>
        >>> # Manager can access
        >>> from app.core.context.types import UserContext, UserRole
        >>> manager = UserContext(
        ...     id="manager123", email="manager@example.com", role=UserRole.USER
        ... )
        >>> has_access = is_manager_or_owner(manager, task)  # True
        >>>
        >>> # Owner can access
        >>> owner = UserContext(
        ...     id=str(task.owner_id), email="owner@example.com", role=UserRole.USER
        ... )
        >>> has_access = is_manager_or_owner(owner, task)  # True
        >>>
        >>> # Regular user cannot access
        >>> user = UserContext(id="user999", email="user@example.com", role=UserRole.USER)
        >>> has_access = is_manager_or_owner(user, task)  # False
    """

    # Basic task information
    title: str
    description: str | None = None

    # Task status and priority
    status: str = "pending"  # pending, in_progress, completed, cancelled
    priority: str = "medium"  # low, medium, high, urgent

    # Access control
    manager_ids: list[str] = []  # Users who can manage this task
    team_id: str | None = None  # Team this task belongs to

    # Assignment
    assignee_id: str | None = None  # User assigned to this task

    # Timeline
    due_date: datetime | None = None
    estimated_hours: float | None = None
    actual_hours: float | None = None  # Visible to owner/manager only

    # Additional metadata
    tags: list[str] = []
    dependencies: list[str] = []  # Task IDs this task depends on

    class Settings:
        """Beanie document settings."""

        name = "tasks"
        use_state_management = True
        use_revision = True


# Example extended UserContext for team management
"""
# To support team manager access, extend UserContext:

from dataclasses import dataclass, field
from app.core.context.types import UserContext as BaseUserContext

@dataclass
class ExtendedUserContext(BaseUserContext):
    managed_team_ids: list[str] = field(default_factory=list)

# Then in middleware, populate managed_team_ids:
user_context = ExtendedUserContext(
    id=user.id,
    email=user.email,
    role=user.role,
    managed_team_ids=user.managed_teams,  # From user model
)
"""

# Example API usage
"""
# GET /api/tasks
# - Returns list of all tasks (filtered by permissions)
# - Requires authentication

# GET /api/tasks/{id}
# - Returns task details
# - Requires: User must be manager, team manager, owner, or admin
# - 403 if insufficient permissions

# POST /api/tasks
# - Creates new task
# - Requires authentication
# - Creator becomes owner
# - Can specify manager_ids and team_id

# PUT /api/tasks/{id}
# - Updates task
# - Requires: User must be manager, team manager, owner, or admin
# - Can update status, priority, assignment, etc.
# - 403 if insufficient permissions

# DELETE /api/tasks/{id}
# - Deletes task
# - Requires: User must be manager, team manager, owner, or admin
# - 403 if insufficient permissions
"""
