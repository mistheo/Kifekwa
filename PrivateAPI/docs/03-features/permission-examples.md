# Permission Checker Examples

Complete guide with real examples for implementing complex permission logic in kifekwa.

## Table of Contents

1. [Overview](#overview)
2. [Team Member Permission](#team-member-permission)
3. [Manager or Owner Permission](#manager-or-owner-permission)
4. [Complete Implementation Guide](#complete-implementation-guide)
5. [Testing Permissions](#testing-permissions)
6. [Best Practices](#best-practices)

## Overview

The `@permission_checker` decorator allows you to implement custom authorization logic beyond the standard auth levels (PUBLIC, AUTHENTICATED, OWNER, ADMIN). This is useful for complex business rules involving teams, hierarchies, and resource states.

### Basic Pattern

```python
from app.core.decorators import permission_checker
from app.core.context.types import UserContext
from typing import Any

@permission_checker("my_permission")
def my_custom_permission(user: UserContext, resource: Any) -> bool:
    """
    Check if user has permission to access resource.

    Args:
        user: Authenticated user context
        resource: The resource being accessed

    Returns:
        True if access granted, False otherwise
    """
    # Your permission logic here
    return True
```

## Team Member Permission

### Use Case

Projects or resources that require team-based access control where:
- Team members can view and edit
- Owner has full control
- Admins have oversight

### Implementation

**File: `app/permissions/team.py`**

```python
from __future__ import annotations
from typing import TYPE_CHECKING, Any
from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("team_member")
def is_team_member(user: UserContext, resource: Any) -> bool:
    """
    Check if user is a team member.

    Access granted if:
    - User is admin or super admin
    - User is the resource owner
    - User is in team_member_ids list
    """
    from app.core.context.types import UserRole

    # Admins always have access
    if user.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
        return True

    # Owner has access
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Team members have access
    if hasattr(resource, "team_member_ids") and user.id in resource.team_member_ids:
        return True

    return False
```

### Model Integration

**File: `app/models/project.py`**

```python
from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument
from app.permissions.team import is_team_member  # Register permission


@crud_model(
    endpoints={
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member",
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member",
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.OWNER,
        ),
    }
)
class Project(BaseFastForgeDocument):
    """Project with team-based access."""

    name: str
    description: str | None = None
    team_member_ids: list[str] = []  # User IDs
    status: str = "active"

    class Settings:
        name = "projects"
```

### YAML Configuration

**File: `config/models.yaml`**

```yaml
models:
  Project:
    table_name: "projects"
    auth:
      get_all: "users"
      get_one: "custom"
      create: "users"
      update: "custom"
      delete: "owner"

    custom_permissions:
      get_one: "team_member"
      update: "team_member"

    field_visibility:
      public:
        - name
        - status
      users:
        - description
        - team_member_ids
      owner:
        - budget
        - internal_notes
```

### API Usage Examples

```bash
# List projects (authenticated users)
GET /api/projects
Authorization: Bearer <token>

# View project details (team members only)
GET /api/projects/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
# Response: 200 if team member, 403 otherwise

# Create project
POST /api/projects
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Website Redesign",
  "description": "Redesign company website",
  "team_member_ids": ["user123", "user456"]
}

# Update project (team members only)
PUT /api/projects/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Website Redesign - Phase 2",
  "status": "in_progress"
}

# Delete project (owner only)
DELETE /api/projects/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
# Response: 200 if owner/admin, 403 otherwise
```

## Manager or Owner Permission

### Use Case

Tasks or resources with hierarchical management where:
- Managers can oversee specific resources
- Team managers can manage team resources
- Owner can manage their own resources
- Admins have full oversight

### Implementation

**File: `app/permissions/hierarchy.py`**

```python
from __future__ import annotations
from typing import TYPE_CHECKING, Any
from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("manager_or_owner")
def is_manager_or_owner(user: UserContext, resource: Any) -> bool:
    """
    Check if user is manager or owner.

    Access hierarchy:
    1. Super Admin / Admin - Full access
    2. Manager (in manager_ids) - Resource access
    3. Team Manager - Team resource access
    4. Owner - Own resource access
    """
    from app.core.context.types import UserRole

    # Admins have unrestricted access
    if user.role in {UserRole.SUPER_ADMIN, UserRole.ADMIN}:
        return True

    # Owner has access
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Managers have access
    if hasattr(resource, "manager_ids") and user.id in resource.manager_ids:
        return True

    # Team managers have access
    if hasattr(resource, "team_id") and hasattr(user, "managed_team_ids"):
        if resource.team_id in user.managed_team_ids:
            return True

    return False
```

### Model Integration

**File: `app/models/task.py`**

```python
from datetime import datetime
from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument
from app.permissions.hierarchy import is_manager_or_owner  # Register


@crud_model(
    endpoints={
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
        ),
        CRUDOperation.DELETE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
        ),
    }
)
class Task(BaseFastForgeDocument):
    """Task with manager hierarchy."""

    title: str
    description: str | None = None
    status: str = "pending"
    priority: str = "medium"
    manager_ids: list[str] = []
    team_id: str | None = None
    due_date: datetime | None = None

    class Settings:
        name = "tasks"
```

### YAML Configuration

**File: `config/models.yaml`**

```yaml
models:
  Task:
    table_name: "tasks"
    auth:
      get_all: "users"
      get_one: "custom"
      create: "users"
      update: "custom"
      delete: "custom"

    custom_permissions:
      get_one: "manager_or_owner"
      update: "manager_or_owner"
      delete: "manager_or_owner"

    field_visibility:
      users:
        - title
        - status
        - due_date
      owner:
        - description
        - priority
      admin:
        - manager_ids
        - actual_hours
```

### API Usage Examples

```bash
# View task (manager, team manager, or owner)
GET /api/tasks/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
# Response: 200 if authorized, 403 otherwise

# Update task (manager, team manager, or owner)
PUT /api/tasks/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
Content-Type: application/json

{
  "status": "in_progress",
  "priority": "high"
}

# Delete task (manager, team manager, or owner)
DELETE /api/tasks/123e4567-e89b-12d3-a456-426614174000
Authorization: Bearer <token>
```

## Complete Implementation Guide

### Step 1: Create Permission Checker

```python
# app/permissions/my_module.py
from app.core.decorators import permission_checker
from app.core.context.types import UserContext
from typing import Any

@permission_checker("my_permission")
def my_permission_check(user: UserContext, resource: Any) -> bool:
    """Your permission logic."""
    return True  # Your conditions
```

### Step 2: Import in __init__.py

```python
# app/permissions/__init__.py
from app.permissions.my_module import my_permission_check

__all__ = ["my_permission_check"]
```

### Step 3: Use in Model

```python
# app/models/my_model.py
from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig
from app.models.base import BaseFastForgeDocument

# Import to register
from app.permissions.my_module import my_permission_check

@crud_model(
    endpoints={
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="my_permission",
        ),
    }
)
class MyModel(BaseFastForgeDocument):
    # Your fields
    pass
```

### Step 4: Configure in YAML (Optional)

```yaml
# config/models.yaml
models:
  MyModel:
    auth:
      get_one: "custom"
    custom_permissions:
      get_one: "my_permission"
```

## Testing Permissions

### Unit Tests

```python
# tests/unit/permissions/test_team.py
import pytest
from unittest.mock import MagicMock
from app.core.context.types import UserContext, UserRole
from app.permissions.team import is_team_member


def test_admin_has_access():
    """Admins always have access."""
    admin = UserContext(
        id="admin1",
        email="admin@example.com",
        role=UserRole.ADMIN,
    )
    resource = MagicMock()
    resource.team_member_ids = ["user1"]

    assert is_team_member(admin, resource) is True


def test_owner_has_access():
    """Owner has access."""
    owner = UserContext(
        id="owner1",
        email="owner@example.com",
        role=UserRole.USER,
    )
    resource = MagicMock()
    resource.owner_id = "owner1"
    resource.team_member_ids = ["user1"]

    assert is_team_member(owner, resource) is True


def test_team_member_has_access():
    """Team members have access."""
    member = UserContext(
        id="user1",
        email="user1@example.com",
        role=UserRole.USER,
    )
    resource = MagicMock()
    resource.owner_id = "owner1"
    resource.team_member_ids = ["user1", "user2"]

    assert is_team_member(member, resource) is True


def test_non_member_denied():
    """Non-members are denied."""
    outsider = UserContext(
        id="user999",
        email="outsider@example.com",
        role=UserRole.USER,
    )
    resource = MagicMock()
    resource.owner_id = "owner1"
    resource.team_member_ids = ["user1", "user2"]

    assert is_team_member(outsider, resource) is False
```

### Integration Tests

```python
# tests/integration/test_project_permissions.py
import pytest
from httpx import AsyncClient
from app.models.project import Project


@pytest.mark.asyncio
async def test_team_member_can_view_project(client: AsyncClient, auth_headers):
    """Team members can view projects."""
    # Create project
    response = await client.post(
        "/api/projects",
        json={"name": "Test Project", "team_member_ids": ["user123"]},
        headers=auth_headers
    )
    project_id = response.json()["id"]

    # Team member can view
    response = await client.get(
        f"/api/projects/{project_id}",
        headers=auth_headers  # User user123
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_non_member_cannot_view_project(client: AsyncClient, other_auth_headers):
    """Non-members cannot view projects."""
    # Create project (as user123)
    response = await client.post(
        "/api/projects",
        json={"name": "Test Project", "team_member_ids": ["user123"]},
        headers=auth_headers
    )
    project_id = response.json()["id"]

    # Different user cannot view
    response = await client.get(
        f"/api/projects/{project_id}",
        headers=other_auth_headers  # User user999
    )
    assert response.status_code == 403
```

## Best Practices

### 1. Always Check Admin First

```python
@permission_checker("my_check")
def my_check(user: UserContext, resource: Any) -> bool:
    # Admin check should be first
    if user.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
        return True

    # Then other checks
    # ...
```

### 2. Use hasattr for Safety

```python
@permission_checker("safe_check")
def safe_check(user: UserContext, resource: Any) -> bool:
    # Always check attribute exists
    if not hasattr(resource, "team_ids"):
        return False

    return user.id in resource.team_ids
```

### 3. Document Permission Logic

```python
@permission_checker("documented")
def documented_check(user: UserContext, resource: Any) -> bool:
    """
    Check permission with clear rules.

    Rules:
    1. Admins have full access
    2. Owners can access their resources
    3. Team members can access team resources

    Args:
        user: The authenticated user
        resource: The resource (must have team_ids)

    Returns:
        True if access granted
    """
    # Implementation
    pass
```

### 4. Keep Logic Simple

```python
# Good: Clear and simple
@permission_checker("simple")
def simple_check(user: UserContext, resource: Any) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    if str(resource.owner_id) == user.id:
        return True
    return user.id in resource.member_ids


# Bad: Complex nested logic
@permission_checker("complex")
def complex_check(user: UserContext, resource: Any) -> bool:
    return (
        user.role == UserRole.ADMIN
        or (
            str(resource.owner_id) == user.id
            if hasattr(resource, "owner_id")
            else False
        )
        or (
            user.id in resource.member_ids
            if hasattr(resource, "member_ids")
            else False
        )
    )
```

### 5. Test All Scenarios

Test matrix for each permission:
- ✅ Admin access
- ✅ Owner access
- ✅ Authorized user access
- ✅ Unauthorized user denial
- ✅ Missing attribute handling
- ✅ Edge cases

## Summary

The permission checker system provides flexible, reusable authorization logic for complex business rules. By following these examples and best practices, you can implement secure and maintainable permission systems in your kifekwa applications.

### Key Files

- **Permission Checkers**: `app/permissions/*.py`
- **Models**: `app/models/*.py`
- **Configuration**: `config/models.yaml`
- **Tests**: `tests/unit/permissions/test_*.py`

### Related Documentation

- [Permission Checker API](./PERMISSION_CHECKER_API.md)
- [Auth Levels](./AUTH_LEVELS.md)
- [Model Configuration](./MODEL_CONFIG_USAGE.md)
