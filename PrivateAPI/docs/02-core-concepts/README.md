# Core Concepts

This section covers the fundamental architecture and design patterns that power FastForgeV2. Understanding these concepts is essential for effectively using and extending the framework.

## Contents

### [Architecture Overview](architecture.md)
Comprehensive documentation of FastForgeV2's system architecture.

**What you'll learn:**
- System context and external dependencies
- Container architecture (API, middleware, services, models)
- Component breakdown with C4 diagrams
- Automatic CRUD generation flow (step-by-step)
- Design patterns (Singleton, Factory, Decorator, Middleware, Registry)
- Data flow examples with sequence diagrams

**Key topics:**
- Authentication middleware and user context
- Request processing pipeline
- Database query building
- Rate limiting and caching
- Soft delete and audit trails

**1,639 lines** | **Essential reading for all developers**

---

### [Decorators Guide](decorators.md)
Master the declarative configuration system using Python decorators.

**What you'll learn:**
- Using `@crud_model` for automatic CRUD generation
- Field visibility control with `@field_visibility`
- Custom permission checkers
- Advanced decorator patterns
- Combining multiple decorators
- Best practices and common pitfalls

**Key features:**
- Endpoint configuration (auth levels, rate limits)
- Searchable, filterable, and sortable fields
- Soft delete vs hard delete
- Custom operation permissions

**2,252 lines** | **Core skill for FastForgeV2 development**

---

### [Model Registry](model-registry.md)
Understanding the centralized model configuration system.

**What you'll learn:**
- How the model registry works
- Registration lifecycle
- Accessing model configurations at runtime
- Thread-safe singleton pattern
- Configuration validation
- Introspection capabilities

**Key concepts:**
- `ModelConfig` dataclass structure
- `EndpointConfig` per operation
- Field visibility configuration
- Query configuration (searchable, filterable, sortable)

**627 lines** | **Foundation for understanding CRUD generation**

---

### [Model Configuration](model-config.md)
Detailed guide to configuring models for automatic CRUD generation.

**What you'll learn:**
- Model class structure
- Beanie ODM integration
- Field definitions and validators
- Collection naming
- Index configuration
- Lifecycle hooks
- Custom methods

**Key topics:**
- BaseFastForgeDocument inheritance
- Dual ID system (ObjectId + UUID)
- Timestamps and audit fields
- Owner tracking
- Soft delete fields

**537 lines** | **Practical guide for model development**

---

### [DTO Generator](dto-generator.md)
Dynamic Pydantic schema generation for type-safe APIs.

**What you'll learn:**
- How DTOs are generated dynamically
- Field visibility rules
- Operation-specific DTOs (Create, Read, Update, List)
- Pydantic validation integration
- Custom field validators
- DTO customization

**Key features:**
- Automatic field exclusion (internal, sensitive)
- Access-level based visibility
- Optional fields for updates
- Response schema generation

**516 lines** | **Understanding request/response validation**

---

## Learning Path

We recommend reading these documents in the following order:

1. **[Architecture Overview](architecture.md)** - Get the big picture first
2. **[Decorators Guide](decorators.md)** - Learn the primary interface
3. **[Model Configuration](model-config.md)** - Practical model development
4. **[DTO Generator](dto-generator.md)** - Understand data validation
5. **[Model Registry](model-registry.md)** - Deep dive into internals

---

## Key Concepts Summary

### Automatic CRUD Generation
FastForgeV2 automatically generates CRUD endpoints based on decorator configuration. The process:

1. Developer defines model with `@crud_model` decorator
2. Configuration stored in ModelRegistry at module import
3. RouteGenerator creates endpoints at application startup
4. DTOGenerator creates request/response schemas
5. QueryBuilder handles pagination, filtering, sorting
6. Middleware handles authentication, rate limiting, validation

### Decorator-Based Configuration
Instead of writing repetitive route handlers, you declare what you want:

```python
@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(enabled=True, auth_level=AuthLevel.AUTHENTICATED),
        CRUDOperation.READ: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
        # ... more operations
    },
    searchable_fields=["title", "content"],
    filterable_fields=["category", "published"],
    sortable_fields=["created_at", "title"]
)
@field_visibility({
    "public": ["id", "title", "summary"],
    "users": ["content", "created_at"],
    "owner": ["draft", "analytics"],
    "admin": ["internal_notes", "moderation_status"]
})
class BlogPost(BaseFastForgeDocument):
    title: str
    content: str
    # ... more fields
```

This single declaration generates 5 endpoints with proper authentication, validation, and field visibility.

### Component Architecture

```
┌─────────────────────────────────────────────────┐
│              FastAPI Application                │
├─────────────────────────────────────────────────┤
│  Middleware Stack                               │
│  ├── AuthenticationMiddleware                   │
│  ├── RateLimitMiddleware                        │
│  └── ValidationMiddleware                       │
├─────────────────────────────────────────────────┤
│  Route Layer                                    │
│  ├── RouteGenerator (auto-generated)            │
│  └── Manual Routes                              │
├─────────────────────────────────────────────────┤
│  Schema Layer                                   │
│  ├── DTOGenerator (dynamic Pydantic models)     │
│  └── Request/Response Validation                │
├─────────────────────────────────────────────────┤
│  Business Logic                                 │
│  ├── AuthService                                │
│  ├── FileService                                │
│  └── PermissionService                          │
├─────────────────────────────────────────────────┤
│  Data Layer                                     │
│  ├── BaseFastForgeDocument                      │
│  ├── Domain Models (User, Group, File, etc.)    │
│  └── QueryBuilder                               │
├─────────────────────────────────────────────────┤
│  Core Components                                │
│  ├── ModelRegistry (singleton)                  │
│  ├── UserContext (contextvars)                  │
│  └── Settings (configuration)                   │
└─────────────────────────────────────────────────┘
         │                             │
         ▼                             ▼
   ┌──────────┐                  ┌──────────┐
   │ MongoDB  │                  │  Redis   │
   └──────────┘                  └──────────┘
```

---

## Design Patterns Used

- **Singleton**: ModelRegistry, DatabaseManager, Settings
- **Factory**: Application factory, DTO generation, route generation
- **Decorator**: Configuration decorators (@crud_model, @field_visibility)
- **Middleware**: Request/response processing pipeline
- **Registry**: Centralized model configuration storage
- **Context Manager**: Resource lifecycle management (lifespan)
- **Repository**: Data access abstraction (Beanie ODM)
- **Dependency Injection**: FastAPI Depends for auth/permissions

---

## Next Steps

After mastering the core concepts, explore:

- **[Permissions System](../03-features/permissions.md)** - Implement authorization
- **[Groups & Collaboration](../03-features/groups.md)** - Multi-user resource management
- **[API Reference](../04-api-reference/endpoints.md)** - Complete endpoint documentation

---

[Back to Documentation Index](../README.md)
