# Features

This section covers the powerful features that make FastForgeV2 a comprehensive framework for building modern APIs.

## Contents

### [Permissions System](permissions.md)
Complete guide to role-based and resource-based authorization.

**What you'll learn:**
- Authentication vs Authorization concepts
- Role hierarchy (USER, ADMIN, SUPER_ADMIN)
- AuthLevel enum (PUBLIC, AUTHENTICATED, OWNER, ADMIN, CUSTOM)
- Resource ownership verification
- Custom permission checkers
- Permission dependencies in routes
- JWT token validation flow

**Key features:**
- Declarative permission configuration
- Fine-grained access control per endpoint
- Context-aware permissions
- Integration with middleware stack
- Permission composition

**1,673 lines** | **Essential for secure API development**

---

### [Permission Examples](permission-examples.md)
Real-world permission patterns and use cases.

**What you'll learn:**
- Common permission scenarios
- Multi-level access control patterns
- Resource-specific permissions
- Dynamic permission evaluation
- Permission testing strategies

**Examples included:**
- Public read, authenticated write
- Owner-only updates
- Admin-only deletes
- Group-based permissions
- Custom business logic permissions
- Conditional access based on resource state

**641 lines** | **Practical permission implementation guide**

---

### [Groups & Collaboration](groups.md)
Group-based resource management with hierarchical roles.

**What you'll learn:**
- Group model structure
- Membership management
- Hierarchical roles (MEMBER, ADMIN, OWNER)
- GroupAuthLevel enum
- Group-scoped resources
- Invitation system
- Permission inheritance

**Key concepts:**
- Group ownership and administration
- Member role management
- Resource sharing within groups
- Group-level permissions
- Invitation lifecycle
- Collaborative workflows

**1,444 lines** | **Building collaborative applications**

---

### [Image Management](image-management.md)
Complete file upload, storage, and optimization system.

**What you'll learn:**
- File upload handling
- Image validation and security
- Storage strategies (local, S3, etc.)
- Image optimization and resizing
- Thumbnail generation
- MIME type validation
- File size limits
- Metadata extraction

**Key features:**
- Multiple storage backends
- Automatic thumbnail generation
- Format conversion
- Secure file handling
- Access control for files
- CDN integration

**774 lines** | **Handling user uploads securely**

---

### [External Configuration](external-config.md)
YAML-based configuration with priority resolution.

**What you'll learn:**
- Configuration file format
- Priority resolution system
- Environment-specific configs
- Configuration validation
- Hot reloading configuration
- Secrets management
- Configuration profiles

**Configuration sources (priority order):**
1. Environment variables
2. Command-line arguments
3. YAML configuration files
4. Default values

**Key topics:**
- Database configuration
- JWT settings
- Rate limiting configuration
- CORS configuration
- File storage settings
- Admin panel configuration

**1,620 lines** | **Production-ready configuration management**

---

## Feature Highlights

### Permission System Architecture

```
┌─────────────────────────────────────────────────┐
│              Request with JWT Token             │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│      AuthenticationMiddleware                   │
│  • Extract Bearer token                         │
│  • Validate JWT signature                       │
│  • Check Redis blacklist                        │
│  • Create UserContext                           │
│  • set_current_user(context)                    │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│      Route Handler with Dependencies            │
│                                                  │
│  @router.put("/users/{id}")                     │
│  async def update(                              │
│      id: UUID,                                  │
│      user: UserContext = Depends(               │
│          verify_ownership                       │
│      )                                          │
│  ):                                             │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│      Permission Check                           │
│  • Get current user from context                │
│  • Load resource by ID                          │
│  • Check: user.role >= ADMIN OR                 │
│           resource.owner_id == user.id          │
│  • Return resource or raise 403                 │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│      Business Logic Execution                   │
└─────────────────────────────────────────────────┘
```

### Group Collaboration Flow

```
User A (Owner)
    │
    ├─> Creates Group "Engineering Team"
    │       │
    │       ├─> Invites User B (role: ADMIN)
    │       └─> Invites User C (role: MEMBER)
    │
    ├─> Creates Project (group_id: Engineering Team)
    │
    └─> Uploads File (group_id: Engineering Team)

User B (Admin)
    │
    ├─> Can view/edit Project
    ├─> Can view/edit File
    ├─> Can invite new members
    └─> Can change member roles (except Owner)

User C (Member)
    │
    ├─> Can view Project
    ├─> Can view File
    └─> Cannot manage group settings
```

### Configuration Priority

```
Highest Priority
    ↓
┌────────────────────────┐
│ Environment Variables  │  export DB_HOST=prod.example.com
├────────────────────────┤
│ CLI Arguments          │  --db-host=prod.example.com
├────────────────────────┤
│ YAML Config Files      │  config.prod.yaml
├────────────────────────┤
│ Default Values         │  settings.py defaults
└────────────────────────┘
    ↓
Lowest Priority
```

---

## Common Use Cases

### Use Case 1: Blog with Multiple Authors
- **Groups**: Create one group per blog
- **Permissions**:
  - Group owner can manage all posts
  - Group admins can moderate posts
  - Group members can create posts
- **Resources**: Posts belong to group, visible to members

### Use Case 2: Project Management Tool
- **Groups**: One group per project team
- **Permissions**:
  - Team owner manages project settings
  - Team admins assign tasks
  - Team members update task status
- **Resources**: Tasks, files, comments scoped to project

### Use Case 3: File Sharing Platform
- **Groups**: Departments or teams
- **Permissions**:
  - Public: View public files
  - Members: Upload and view team files
  - Admins: Delete files, manage storage
- **Image Management**: Automatic thumbnails, CDN delivery

### Use Case 4: Multi-Tenant SaaS
- **Groups**: One group per tenant/organization
- **Permissions**:
  - Tenant isolation enforced at group level
  - Admin manages tenant settings
  - Users access only their tenant's data
- **Configuration**: Per-tenant feature flags

---

## Security Best Practices

### Authentication
- Use strong JWT secrets (32+ characters)
- Set appropriate token expiration (30min access, 7d refresh)
- Implement token blacklist for logout
- Validate tokens on every request

### Authorization
- Always validate ownership before updates/deletes
- Use AuthLevel.OWNER for user-specific resources
- Implement custom permission checkers for complex logic
- Test permission boundaries thoroughly

### File Uploads
- Validate file types and sizes
- Scan for malware if handling untrusted uploads
- Store files outside web root
- Use UUIDs for filenames (prevent path traversal)
- Implement rate limiting for uploads

### Configuration
- Never commit secrets to version control
- Use environment variables for sensitive data
- Rotate JWT secrets regularly
- Use different secrets for dev/staging/prod

---

## Integration Examples

### Combining Groups + Permissions

```python
@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
            group_auth_level=GroupAuthLevel.GROUP_MEMBER
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
            group_auth_level=GroupAuthLevel.GROUP_MEMBER
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,
            group_auth_level=GroupAuthLevel.GROUP_ADMIN
        ),
    }
)
class Document(BaseFastForgeDocument):
    title: str
    content: str
    group_id: PydanticObjectId
```

### Image Management + Groups

```python
@router.post("/groups/{group_id}/avatar")
async def upload_group_avatar(
    group_id: UUID,
    file: UploadFile,
    membership: GroupMembership = Depends(verify_group_admin)
):
    # Only group admins can update avatar
    optimized_image = await image_service.optimize(file)
    thumbnail = await image_service.create_thumbnail(optimized_image)

    # Save with group association
    saved_file = await file_service.save(
        optimized_image,
        owner_id=membership.user_id,
        group_id=membership.group_id
    )

    return {"avatar_url": saved_file.url}
```

---

## Next Steps

After exploring the features, dive into:

- **[API Reference](../04-api-reference/endpoints.md)** - Complete endpoint documentation
- **[Blog Example Tutorial](../05-tutorials/blog-example.md)** - See features in action
- **[Admin UI](../06-advanced/admin-ui.md)** - Manage features through web interface

---

[Back to Documentation Index](../README.md)
