# Tutorials

Step-by-step guides and complete real-world examples to learn FastForgeV2 through practical implementation.

## Contents

### [Blog Platform Example](blog-example.md)
Build a complete, production-ready blog platform with FastForgeV2.

**What you'll build:**
- Multi-user blog system
- Post creation and management
- Comment system with threading
- Category and tag organization
- User authentication and profiles
- Image uploads for posts
- Draft and publish workflow
- Search functionality

**What you'll learn:**
- Setting up models with relationships
- Implementing CRUD operations
- Fine-grained permissions (public read, owner write)
- Field visibility for different user types
- File uploads and image handling
- Complex queries and filtering
- Pagination for lists
- Testing API endpoints

**Technologies:**
- FastForgeV2 core framework
- MongoDB for data storage
- JWT authentication
- Image optimization
- Full-text search

**Time estimate:** 2-3 hours for complete implementation

**Prerequisites:**
- Basic Python knowledge
- Understanding of REST APIs
- Familiarity with FastAPI basics
- Completed [Quickstart Guide](../01-getting-started/quickstart.md)

---

## Tutorial Structure

Each tutorial follows this structure:

### 1. Introduction
- Overview of what you'll build
- Key features and functionality
- Learning objectives
- Prerequisites

### 2. Project Setup
- Directory structure
- Dependencies and installation
- Configuration
- Database initialization

### 3. Model Definition
- Designing the data models
- Relationships between models
- Field definitions and validation
- Decorator configuration

### 4. CRUD Implementation
- Automatic endpoint generation
- Custom endpoints for special cases
- Request/response schemas
- Validation rules

### 5. Authentication & Permissions
- User registration and login
- JWT token management
- Permission configuration
- Access control testing

### 6. Advanced Features
- File uploads
- Search functionality
- Complex queries
- Pagination and filtering

### 7. Testing
- Unit tests for models
- Integration tests for endpoints
- Permission boundary testing
- Error handling verification

### 8. Deployment
- Production configuration
- Docker setup
- Environment variables
- Monitoring and logging

---

## Blog Platform Tutorial Outline

### Part 1: Foundation (30 minutes)
- Project setup and dependencies
- User model with authentication
- Registration and login endpoints
- JWT token handling

### Part 2: Core Features (45 minutes)
- Post model with CRUD operations
- Category and Tag models
- Post-Category-Tag relationships
- Draft and publish workflow
- Field visibility for drafts

### Part 3: Engagement (30 minutes)
- Comment model with threading
- Comment approval workflow
- User profiles
- Post statistics (views, likes)

### Part 4: Advanced (45 minutes)
- Image upload for post covers
- Full-text search across posts
- Advanced filtering (by category, tag, author)
- Pagination with cursor-based navigation
- Rate limiting for posting

### Part 5: Polish (30 minutes)
- Error handling
- Validation refinement
- Testing suite
- Admin panel integration
- Performance optimization

---

## Code Snippets Preview

### User Model
```python
@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
    },
    searchable_fields=["username", "bio"],
    filterable_fields=["is_active"],
    sortable_fields=["created_at", "username"]
)
@field_visibility({
    "public": ["username", "bio", "avatar_url"],
    "users": ["email", "post_count"],
    "owner": ["draft_count", "last_login"],
    "admin": ["is_active", "created_at", "ip_address"]
})
class User(BaseFastForgeDocument):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(unique=True)
    hashed_password: str
    bio: str | None = None
    avatar_url: str | None = None
    post_count: int = 0
    draft_count: int = 0
```

### Post Model
```python
@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
            custom_permission=can_view_post  # Hide drafts from non-owners
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
        )
    },
    searchable_fields=["title", "content", "summary"],
    filterable_fields=["status", "category_id", "tags", "author_id"],
    sortable_fields=["created_at", "updated_at", "view_count", "title"]
)
@field_visibility({
    "public": ["title", "summary", "cover_image", "author_id", "created_at", "view_count"],
    "users": ["content", "tags", "category_id"],
    "owner": ["status", "draft_version", "analytics"],
    "admin": ["internal_notes", "moderation_status"]
})
class Post(BaseFastForgeDocument):
    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(max_length=500)
    content: str = Field(min_length=50)
    status: PostStatus = PostStatus.DRAFT
    cover_image: str | None = None
    author_id: PydanticObjectId
    category_id: PydanticObjectId | None = None
    tags: list[str] = []
    view_count: int = 0
```

---

## Additional Tutorial Ideas

We're planning to add more tutorials covering:

### E-Commerce Platform
- Product catalog with variants
- Shopping cart and checkout
- Order management
- Inventory tracking
- Payment integration
- Shipping calculation

### Project Management Tool
- Projects and tasks
- Team collaboration with groups
- Time tracking
- File attachments
- Activity timeline
- Notifications

### Social Network
- User profiles and connections
- Posts with media
- Comments and reactions
- Direct messaging
- Feed algorithm
- Notifications

### SaaS Application
- Multi-tenant architecture
- Subscription management
- Feature flags
- Usage analytics
- Billing integration
- Team management

---

## Learning Resources

### Before Starting Tutorials
- [Quickstart Guide](../01-getting-started/quickstart.md)
- [Architecture Overview](../02-core-concepts/architecture.md)
- [Decorators Guide](../02-core-concepts/decorators.md)

### During Tutorials
- [Permissions System](../03-features/permissions.md)
- [Model Configuration](../02-core-concepts/model-config.md)
- [API Reference](../04-api-reference/endpoints.md)

### After Completing Tutorials
- [Groups & Collaboration](../03-features/groups.md)
- [Admin UI](../06-advanced/admin-ui.md)
- [Testing Guide](../07-development/testing.md)

---

## Getting Help

If you encounter issues during the tutorials:

1. Check the [API Reference](../04-api-reference/endpoints.md) for endpoint details
2. Review the [Architecture docs](../02-core-concepts/architecture.md) for system understanding
3. Look at [Permission Examples](../03-features/permission-examples.md) for access control patterns
4. Search GitHub Issues for similar problems
5. Ask in Discussions with code snippets and error messages

---

## Contributing Tutorials

Want to contribute a tutorial? We'd love your help!

**Tutorial Guidelines:**
- Focus on a complete, real-world application
- Include all code with explanations
- Provide step-by-step instructions
- Add testing examples
- Include deployment notes
- Keep it beginner-friendly
- Estimate completion time
- List prerequisites clearly

**Submission Process:**
1. Fork the repository
2. Create tutorial in `docs/05-tutorials/`
3. Follow the structure outlined above
4. Include code samples in `examples/`
5. Test the tutorial from scratch
6. Submit pull request

---

[Back to Documentation Index](../README.md)
