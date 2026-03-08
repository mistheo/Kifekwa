# kifekwa Examples

This directory contains complete, working examples demonstrating various features of the kifekwa framework.

## Directory Structure

```
examples/
├── README.md                          # This file
├── config/                            # YAML configuration examples
│   └── permissions.example.yaml      # Custom permissions configuration
├── models/                            # Model implementation examples
│   ├── project_model.example.py      # Team-based project model
│   └── task_model.example.py         # Hierarchical task model
└── permissions/                       # Permission checker examples
    └── (see app/permissions/ for implementations)
```

## Permission Checker Examples

### 1. Team Member Permission (`team_member`)

**Use Case**: Project management with team-based access control

**Files**:
- Configuration: [`examples/config/permissions.example.yaml`](./config/permissions.example.yaml)
- Model: [`examples/models/project_model.example.py`](./models/project_model.example.py)
- Implementation: [`app/permissions/team.py`](../app/permissions/team.py)
- Documentation: [`docs/PERMISSION_EXAMPLES.md`](../docs/PERMISSION_EXAMPLES.md)

**Features**:
- Team members can view and edit projects
- Owner has full control
- Admins have oversight

**Quick Start**:
```python
# 1. Import permission checker (registers it automatically)
from app.permissions.team import is_team_member

# 2. Use in model
from app.core.decorators import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig

@crud_model(
    endpoints={
        CRUDOperation.GET_ONE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="team_member",
        ),
    }
)
class Project(BaseFastForgeDocument):
    name: str
    team_member_ids: list[str] = []
```

**API Testing**:
```bash
# View project (team members only)
curl -X GET http://localhost:8000/api/projects/{id} \
  -H "Authorization: Bearer {token}"

# Expected: 200 OK if team member, 403 Forbidden otherwise
```

---

### 2. Manager or Owner Permission (`manager_or_owner`)

**Use Case**: Task management with hierarchical access control

**Files**:
- Configuration: [`examples/config/permissions.example.yaml`](./config/permissions.example.yaml)
- Model: [`examples/models/task_model.example.py`](./models/task_model.example.py)
- Implementation: [`app/permissions/hierarchy.py`](../app/permissions/hierarchy.py)
- Documentation: [`docs/PERMISSION_EXAMPLES.md`](../docs/PERMISSION_EXAMPLES.md)

**Features**:
- Managers can oversee specific tasks
- Team managers can manage team tasks
- Owner can manage their own tasks
- Admins have full oversight

**Access Hierarchy**:
1. Super Admin - Full access
2. Admin - Full access
3. Manager (in `manager_ids`) - Task-specific access
4. Team Manager - Team task access
5. Owner - Own task access

**Quick Start**:
```python
# 1. Import permission checker
from app.permissions.hierarchy import is_manager_or_owner

# 2. Use in model
@crud_model(
    endpoints={
        CRUDOperation.UPDATE: EndpointConfig(
            auth_level=AuthLevel.CUSTOM,
            custom_permission="manager_or_owner",
        ),
    }
)
class Task(BaseFastForgeDocument):
    title: str
    manager_ids: list[str] = []
    team_id: str | None = None
```

**API Testing**:
```bash
# Update task (managers or owner only)
curl -X PUT http://localhost:8000/api/tasks/{id} \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'

# Expected: 200 OK if authorized, 403 Forbidden otherwise
```

---

## Additional Permission Examples

### 3. Document Editing (`can_edit_document`)

State-based permission for document editing:
- Admins can edit (except archived)
- No one can edit locked documents
- Owner can edit unlocked documents
- Collaborators can edit drafts

**Implementation**: [`app/permissions/document.py`](../app/permissions/document.py)

### 4. Active Member (`active_member`)

Time-based membership validation:
- Checks resource is active
- Validates user is in member list
- Enforces access period constraints

**Implementation**: [`app/permissions/document.py`](../app/permissions/document.py)

### 5. Project Admin (`project_admin`)

Hierarchical project administration:
- Site admins have full access
- Project admins have project access
- Department heads have department access

**Implementation**: [`app/permissions/hierarchy.py`](../app/permissions/hierarchy.py)

### 6. Published or Owner (`published_or_owner`)

Publication-based visibility:
- Published articles are public
- Owners can view unpublished articles
- Editors can view assigned articles

**Implementation**: [`app/permissions/article.py`](../app/permissions/article.py)

---

## How to Use These Examples

### Option 1: Copy and Modify

1. Copy example files to your project:
   ```bash
   cp examples/models/project_model.example.py app/models/project.py
   cp examples/config/permissions.example.yaml config/models.yaml
   ```

2. Modify to fit your needs:
   - Update field names
   - Adjust permission logic
   - Configure rate limits

3. Import permissions in your app:
   ```python
   # app/main.py
   from app.permissions import *  # Register all permissions
   ```

### Option 2: Reference for Custom Implementation

1. Read the example code
2. Understand the pattern
3. Create your own permission checkers:
   ```python
   # app/permissions/custom.py
   from app.core.decorators import permission_checker

   @permission_checker("my_custom_permission")
   def my_check(user, resource):
       # Your logic here
       return True
   ```

4. Use in your models:
   ```python
   @crud_model(
       endpoints={
           CRUDOperation.GET_ONE: EndpointConfig(
               auth_level=AuthLevel.CUSTOM,
               custom_permission="my_custom_permission",
           ),
       }
   )
   class MyModel(BaseFastForgeDocument):
       # Your fields
       pass
   ```

---

## Testing Examples

Run unit tests for permission checkers:
```bash
# All permission tests
pytest tests/unit/permissions/ -v

# Specific permission
pytest tests/unit/permissions/test_team.py -v
```

Run integration tests:
```bash
# With Docker
./scripts/docker-dev.sh shell
pytest tests/integration/test_project_permissions.py -v

# Local
source .venv/bin/activate
pytest tests/integration/ -v
```

---

## Documentation

For complete documentation, see:

- **API Documentation**: [`docs/PERMISSION_EXAMPLES.md`](../docs/PERMISSION_EXAMPLES.md)
- **Permission Checker Guide**: [`docs/PERMISSION_CHECKER_API.md`](../docs/PERMISSION_CHECKER_API.md)
- **Model Configuration**: [`docs/MODEL_CONFIG_USAGE.md`](../docs/MODEL_CONFIG_USAGE.md)
- **CRUD Decorators**: [`docs/DTO_GENERATOR_USAGE.md`](../docs/DTO_GENERATOR_USAGE.md)

---

## Common Patterns

### 1. Simple Ownership

```python
@permission_checker("is_owner")
def is_owner(user, resource):
    return str(resource.owner_id) == user.id
```

### 2. Role-Based

```python
@permission_checker("is_editor")
def is_editor(user, resource):
    from app.core.context.types import UserRole
    return user.role in {UserRole.ADMIN, UserRole.EDITOR}
```

### 3. List-Based

```python
@permission_checker("in_allowed_list")
def in_allowed_list(user, resource):
    return user.id in resource.allowed_user_ids
```

### 4. Hierarchical

```python
@permission_checker("hierarchical")
def hierarchical_check(user, resource):
    # Admin
    if user.role == UserRole.ADMIN:
        return True
    # Manager
    if user.id in resource.manager_ids:
        return True
    # Owner
    if str(resource.owner_id) == user.id:
        return True
    return False
```

### 5. State-Based

```python
@permission_checker("can_edit")
def can_edit(user, resource):
    # Can't edit locked resources
    if resource.is_locked:
        return False
    # Can't edit archived
    if resource.status == "archived":
        return False
    # Owner can edit
    return str(resource.owner_id) == user.id
```

---

## Best Practices

1. **Always check admin first**:
   ```python
   if user.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
       return True
   ```

2. **Use `hasattr()` for safety**:
   ```python
   if not hasattr(resource, "team_ids"):
       return False
   ```

3. **Document your logic**:
   ```python
   @permission_checker("documented")
   def documented(user, resource):
       """
       Check if user can access resource.

       Rules:
       1. Admins always have access
       2. Owners have access to their resources
       3. Team members have access to team resources
       """
       # Implementation
   ```

4. **Test all scenarios**:
   - Admin access ✅
   - Owner access ✅
   - Authorized user ✅
   - Unauthorized denial ✅
   - Edge cases ✅

5. **Keep logic simple**: One checker should do one thing well

---

## Support

For questions or issues:
- GitHub Issues: [FastForgeV2 Issues](https://github.com/yourusername/FastForgeV2/issues)
- Documentation: [`docs/`](../docs/)
- Examples: This directory

---

## License

These examples are part of the kifekwa framework and follow the same license as the main project.
