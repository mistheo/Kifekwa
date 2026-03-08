# FastForgeV2 - Architecture Documentation

## Table of Contents

1. [Overview](#overview)
2. [C4 Architecture Diagrams](#c4-architecture-diagrams)
   - [Level 1: System Context](#level-1-system-context)
   - [Level 2: Container Diagram](#level-2-container-diagram)
   - [Level 3: Component Diagram](#level-3-component-diagram)
3. [Component Explanations](#component-explanations)
4. [Automatic CRUD Generation Flow](#automatic-crud-generation-flow)
5. [Design Patterns](#design-patterns)
6. [Data Flow Examples](#data-flow-examples)

## Overview

FastForgeV2 is a modular FastAPI framework designed for automatic CRUD API generation through a decorator-based system. Built with Python 3.13+, it leverages MongoDB for data persistence and Redis for caching and rate limiting.

**Key Features:**
- Automatic CRUD endpoint generation via decorators
- Fine-grained permission system (role-based + resource ownership)
- Group-based collaboration with hierarchical roles
- JWT authentication with token blacklisting
- Comprehensive middleware stack (auth, rate limiting, validation, brute force protection)
- Soft delete support with audit trails
- Dynamic DTO generation with field visibility control

## C4 Architecture Diagrams

### Level 1: System Context

The system context diagram shows FastForgeV2 and its interactions with external actors and systems.

```mermaid
C4Context
    title System Context Diagram - FastForgeV2

    Person(user, "User", "End user interacting with the API")
    Person(admin, "Administrator", "System administrator managing users and resources")

    System(kifekwa, "FastForgeV2", "Automatic CRUD API generation framework with authentication and permissions")

    System_Ext(mongodb, "MongoDB", "NoSQL database for persistent storage")
    System_Ext(redis, "Redis", "In-memory cache for rate limiting and token blacklist")

    Rel(user, kifekwa, "Makes API requests", "HTTPS/JSON")
    Rel(admin, kifekwa, "Manages system via Admin Panel", "HTTPS/HTML")
    Rel(kifekwa, mongodb, "Reads/writes data", "Motor async driver")
    Rel(kifekwa, redis, "Stores cache and blacklist", "Redis protocol")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

**External Actors:**
- **Users**: Authenticated or anonymous users consuming the API
- **Administrators**: Privileged users with access to admin panel and user management

**External Systems:**
- **MongoDB**: Primary data store using Beanie ODM for document modeling
- **Redis**: Optional cache for rate limiting counters and JWT token blacklist

### Level 2: Container Diagram

The container diagram shows the major containers (applications/services) within FastForgeV2.

```mermaid
C4Container
    title Container Diagram - FastForgeV2

    Person(user, "User", "API consumer")
    Person(admin, "Administrator", "System admin")

    Container_Boundary(kifekwa, "FastForgeV2") {
        Container(api, "FastAPI Application", "Python 3.13+, FastAPI 0.124", "HTTP API with automatic CRUD generation")
        Container(middleware, "Middleware Stack", "Starlette middleware", "Authentication, rate limiting, validation")
        Container(services, "Business Logic", "Python services", "Auth, JWT, file handling, permissions")
        Container(models, "Domain Models", "Beanie ODM", "MongoDB document models with lifecycle hooks")
        Container(registry, "Model Registry", "Singleton pattern", "Centralized configuration for CRUD generation")
        Container(admin_panel, "Admin Panel", "Jinja2 templates", "Web UI for system management")
    }

    ContainerDb(mongodb, "MongoDB", "NoSQL database", "Document storage")
    ContainerDb(redis, "Redis", "Key-value store", "Cache and blacklist")

    Rel(user, api, "HTTP requests", "JSON")
    Rel(admin, admin_panel, "Web UI", "HTML")
    Rel(api, middleware, "Request pipeline")
    Rel(middleware, services, "Validated requests")
    Rel(services, models, "Business operations")
    Rel(services, registry, "Reads configurations")
    Rel(models, mongodb, "CRUD operations", "Motor/Beanie")
    Rel(services, redis, "Cache operations", "Redis client")
    Rel(admin_panel, api, "Internal API calls")

    UpdateLayoutConfig($c4ShapeInRow="2", $c4BoundaryInRow="1")
```

**Containers:**

1. **FastAPI Application**: Entry point handling HTTP requests, routing, and response formatting
2. **Middleware Stack**: Request processing layers for cross-cutting concerns
3. **Business Logic Services**: Domain logic, authentication, authorization, file handling
4. **Domain Models**: Beanie ODM documents with built-in lifecycle hooks and queries
5. **Model Registry**: Singleton storing metadata for automatic CRUD generation
6. **Admin Panel**: Server-side rendered web interface for administrators

### Level 3: Component Diagram

The component diagram shows the internal structure of the core automatic CRUD generation system.

```mermaid
C4Component
    title Component Diagram - CRUD Generation System

    Container_Boundary(api_layer, "API Layer") {
        Component(routes, "Route Definitions", "FastAPI routers", "Manual and auto-generated endpoints")
        Component(generator, "Route Generator", "RouteGenerator class", "Creates CRUD routes dynamically")
        Component(query_builder, "Query Builder", "QueryBuilder class", "Builds Beanie queries with pagination/filtering")
    }

    Container_Boundary(schema_layer, "Schema Layer") {
        Component(dto_generator, "DTO Generator", "DTOGenerator class", "Creates Pydantic models dynamically")
        Component(schemas, "Request/Response DTOs", "Pydantic models", "Type-safe data transfer objects")
    }

    Container_Boundary(core_layer, "Core Layer") {
        Component(decorators, "CRUD Decorators", "@crud_model, @field_visibility", "Configuration decorators")
        Component(registry, "Model Registry", "Singleton", "Stores ModelConfig, EndpointConfig")
        Component(auth_deps, "Auth Dependencies", "FastAPI Depends", "get_current_user, permission verifiers")
    }

    Container_Boundary(middleware_layer, "Middleware Layer") {
        Component(auth_mw, "Auth Middleware", "Starlette middleware", "JWT validation and context injection")
        Component(rate_limit_mw, "Rate Limit Middleware", "Redis-backed", "Request throttling")
        Component(validation_mw, "Validation Middleware", "Pydantic", "Request body validation")
    }

    Container_Boundary(data_layer, "Data Layer") {
        Component(models, "Domain Models", "Beanie documents", "User, Group, File, etc.")
        Component(base_model, "BaseFastForgeDocument", "Abstract base", "Shared fields and lifecycle hooks")
    }

    ContainerDb(mongodb, "MongoDB", "Database")
    ContainerDb(redis, "Redis", "Cache")

    Rel(decorators, registry, "Registers configuration")
    Rel(generator, registry, "Reads configuration")
    Rel(generator, dto_generator, "Generates schemas")
    Rel(generator, routes, "Creates endpoints")
    Rel(routes, query_builder, "Builds queries")
    Rel(routes, auth_deps, "Injects user context")
    Rel(routes, schemas, "Validates input/output")
    Rel(query_builder, models, "Executes queries")
    Rel(models, base_model, "Inherits from")
    Rel(base_model, mongodb, "Persists data")
    Rel(auth_mw, redis, "Checks token blacklist")
    Rel(rate_limit_mw, redis, "Increments counters")

    UpdateLayoutConfig($c4ShapeInRow="2", $c4BoundaryInRow="1")
```

**Key Components:**

#### API Layer
- **Route Definitions**: FastAPI routers combining manual and auto-generated endpoints
- **Route Generator**: Dynamically creates CRUD endpoints based on registry configuration
- **Query Builder**: Constructs database queries with pagination, filtering, and sorting

#### Schema Layer
- **DTO Generator**: Creates Pydantic schemas at runtime with field visibility rules
- **Request/Response DTOs**: Type-safe data transfer objects for API contracts

#### Core Layer
- **CRUD Decorators**: `@crud_model`, `@field_visibility` for declarative configuration
- **Model Registry**: Singleton storing `ModelConfig` and `EndpointConfig` for each model
- **Auth Dependencies**: FastAPI dependency injection functions for authentication/authorization

#### Middleware Layer
- **Auth Middleware**: Extracts and validates JWT tokens, injects `UserContext`
- **Rate Limit Middleware**: Redis-backed request throttling per user/IP
- **Validation Middleware**: Request body and query parameter validation

#### Data Layer
- **Domain Models**: Business entities (User, Group, File, GroupMembership)
- **BaseFastForgeDocument**: Abstract base providing dual IDs, timestamps, soft delete, ownership

## Component Explanations

### 1. Model Registry (`app/core/registry.py`)

**Purpose**: Centralized storage for model configurations enabling automatic CRUD generation.

**Structure**:
```python
@dataclass(frozen=True)
class ModelConfig:
    model_class: type                                    # Domain model class
    table_name: str                                      # Collection name in MongoDB
    endpoints: dict[CRUDOperation, EndpointConfig]       # Enabled operations
    soft_delete: bool                                    # Soft vs hard delete
    field_visibility: FieldVisibilityConfig              # Access control per field
    searchable_fields: list[str]                         # Full-text search fields
    filterable_fields: list[str]                         # Fields for filtering
    sortable_fields: list[str]                           # Fields for sorting

@dataclass(frozen=True)
class EndpointConfig:
    enabled: bool                                        # Enable/disable operation
    auth_level: AuthLevel                                # Permission requirement
    custom_permission: Callable[[UserContext, Any], bool] | None
    rate_limit: int | None                               # Requests per hour
```

**Responsibilities**:
- Store immutable configuration created by decorators
- Provide thread-safe access to model metadata
- Enable runtime introspection for route generation
- Validate configuration consistency

**Key Methods**:
- `register(model_config: ModelConfig)`: Store new model configuration
- `get(model_name: str) -> ModelConfig`: Retrieve config by model name
- `get_by_class(model_class: type) -> ModelConfig`: Retrieve config by class
- `all_models() -> dict[str, ModelConfig]`: Get all registered models

### 2. CRUD Decorators (`app/core/decorators/model.py`)

**Purpose**: Declarative API configuration through Python decorators.

**Main Decorators**:

#### `@crud_model`
Registers a model class for automatic CRUD generation.

```python
@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=100
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN
        )
    },
    searchable_fields=["username", "email"],
    filterable_fields=["role", "is_active"],
    sortable_fields=["created_at", "username"]
)
class User(BaseFastForgeDocument):
    ...
```

**Parameters**:
- `operations`: Dict mapping operations to endpoint configs
- `searchable_fields`: Fields for full-text search
- `filterable_fields`: Fields usable in query filters
- `sortable_fields`: Fields usable for sorting results
- `soft_delete`: Enable soft delete (default: True)

#### `@field_visibility`
Controls which fields are visible based on access level.

```python
@field_visibility({
    "public": ["username", "public_id"],
    "users": ["email", "created_at"],
    "owner": ["role", "last_login"],
    "admin": ["hashed_password", "is_active"]
})
class User(BaseFastForgeDocument):
    ...
```

**Access Levels**:
- `public`: Everyone (unauthenticated)
- `users`: Authenticated users
- `owner`: Resource owner
- `admin`: Administrators

### 3. Route Generator (`app/api/generator/route_generator.py`)

**Purpose**: Dynamically creates FastAPI routes from model configurations.

**Process**:
1. Read `ModelConfig` from registry
2. For each enabled `CRUDOperation`:
   - Create route function with proper HTTP method (POST, GET, PUT, DELETE)
   - Generate path with parameters (e.g., `/api/users/{public_id}`)
   - Apply authentication dependencies based on `auth_level`
   - Generate request/response DTOs via `DTOGenerator`
   - Add pagination, filtering, sorting for LIST operation
   - Register route with FastAPI `APIRouter`
3. Return configured router ready for `app.include_router()`

**Generated Routes**:
```
POST   /api/users              → Create user (requires ADMIN)
GET    /api/users/{public_id}  → Read user (requires AUTHENTICATED)
PUT    /api/users/{public_id}  → Update user (requires OWNER)
DELETE /api/users/{public_id}  → Delete user (requires ADMIN)
GET    /api/users              → List users (requires ADMIN, supports pagination/filtering)
```

**Key Methods**:
- `generate_crud_routes(model_name: str) -> APIRouter`: Main entry point
- `_create_route(operation: CRUDOperation, config: EndpointConfig)`: Creates single route
- `_apply_auth_dependency(auth_level: AuthLevel)`: Adds authentication requirement
- `_generate_path(operation: CRUDOperation, table_name: str) -> str`: Constructs URL path

### 4. DTO Generator (`app/schemas/generator/class_generator.py`)

**Purpose**: Creates Pydantic models dynamically based on field visibility and operation type.

**Process**:
1. Introspect model class fields via `model_class.__fields__`
2. Apply field visibility rules based on access level
3. Exclude internal fields (`id`, `created_at`, `updated_at`, `deleted_at`, `deleted_by`)
4. Generate Pydantic model using `create_model()` factory
5. Add validators and field constraints
6. Return type-safe DTO for request/response validation

**Generated DTOs**:
```python
# For CREATE operation
CreateUserDTO = create_model(
    "CreateUserDTO",
    username=(str, ...),
    email=(EmailStr, ...),
    password=(str, Field(min_length=8))
)

# For READ operation (authenticated user viewing)
ReadUserDTO = create_model(
    "ReadUserDTO",
    public_id=(UUID, ...),
    username=(str, ...),
    email=(EmailStr, ...),
    created_at=(datetime, ...)
)

# For LIST operation (admin viewing)
ListUserDTO = create_model(
    "ListUserDTO",
    public_id=(UUID, ...),
    username=(str, ...),
    email=(EmailStr, ...),
    role=(UserRole, ...),
    is_active=(bool, ...),
    created_at=(datetime, ...)
)
```

**Key Methods**:
- `generate_dto(model_config: ModelConfig, operation: CRUDOperation, access_level: str) -> type[BaseModel]`
- `_get_visible_fields(field_visibility: FieldVisibilityConfig, access_level: str) -> list[str]`
- `_exclude_internal_fields(fields: list[str]) -> list[str]`

### 5. Authentication Middleware (`app/core/middleware/auth_middleware.py`)

**Purpose**: Extracts and validates JWT tokens, injects user context into request lifecycle.

**Flow**:
1. Extract `Authorization: Bearer <token>` header
2. Validate token via `JWTService.verify_access_token(token)`
3. Check Redis blacklist for revoked tokens
4. Extract claims (user_id, email, role, username)
5. Create `UserContext` dataclass
6. Call `set_current_user(context)` using `contextvars`
7. Continue request processing (authentication errors don't block here)
8. Route dependencies enforce authentication requirements

**Key Points**:
- Non-blocking: Middleware doesn't reject requests, only injects context
- Thread-safe: Uses `contextvars` for context isolation per request
- Graceful degradation: Invalid tokens result in `None` context
- Performance: Redis blacklist check adds ~2ms latency

**Code Reference**: [auth_middleware.py](app/core/middleware/auth_middleware.py)

### 6. User Context Management (`app/core/context/user_context.py`)

**Purpose**: Thread-safe storage and retrieval of authenticated user information.

**Implementation**:
```python
from contextvars import ContextVar

_current_user: ContextVar[UserContext | None] = ContextVar("current_user", default=None)

def get_current_user() -> UserContext | None:
    """Get current authenticated user from context"""
    return _current_user.get()

def set_current_user(user: UserContext | None) -> None:
    """Set current user in context (called by middleware)"""
    _current_user.set(user)

@dataclass
class UserContext:
    id: PydanticObjectId           # User's MongoDB ObjectId
    email: str                     # User's email
    role: UserRole                 # USER, ADMIN, SUPER_ADMIN
    username: str                  # User's username
```

**Benefits**:
- No request state pollution (no need to pass user through every function)
- Automatic cleanup after request completes
- Type-safe access to user information
- Works with async/await and concurrent requests

**Code Reference**: [user_context.py](app/core/context/user_context.py:1-50)

### 7. Query Builder (`app/api/query/builder.py`)

**Purpose**: Constructs MongoDB queries with pagination, filtering, and sorting.

**Features**:
- **Pagination**: `page` and `limit` parameters with configurable max (default: 100)
- **Filtering**: Dynamic filters validated against model's `filterable_fields`
- **Sorting**: Ascending/descending sort on model's `sortable_fields`
- **Group Filters**: Additional filters for group-owned resources
- **Type Safety**: Validates filter types match model field types

**Example**:
```python
# Request: GET /api/users?page=2&limit=10&role=admin&sort_by=created_at&sort_order=desc

query_builder = QueryBuilder(User)
query = query_builder.build_query(
    pagination=PaginationParams(page=2, limit=10),
    filters=FilterParams(filters={"role": "admin"}),
    sort=SortParams(sort_by="created_at", sort_order=SortOrder.DESC)
)

# Generates: User.find({"role": "admin"}).sort("-created_at").skip(10).limit(10)
results = await query.to_list()
```

**Code Reference**: [builder.py](app/api/query/builder.py)

### 8. BaseFastForgeDocument (`app/models/base.py`)

**Purpose**: Abstract base class providing common functionality for all domain models.

**Provided Fields**:
```python
class BaseFastForgeDocument(Document):
    # Dual ID system
    id: PydanticObjectId                      # MongoDB ObjectId (internal)
    public_id: UUID = Field(default_factory=uuid4)  # UUID (public API)

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Ownership
    created_by: PydanticObjectId | None = None
    owner_id: PydanticObjectId | None = None

    # Soft delete
    is_active: bool = True
    deleted_at: datetime | None = None
    deleted_by: PydanticObjectId | None = None
```

**Lifecycle Hooks**:
```python
@before_event(Insert)
async def set_timestamps(self):
    """Auto-populate created_at and updated_at before insert"""
    self.created_at = datetime.utcnow()
    self.updated_at = datetime.utcnow()

@before_event(Update, Replace)
async def update_timestamp(self):
    """Auto-update updated_at before updates"""
    self.updated_at = datetime.utcnow()

@after_event(Insert)
async def set_owner(self):
    """Set owner_id to current user after creation"""
    user = get_current_user()
    if user:
        self.owner_id = user.id
        await self.save()
```

**Query Helpers**:
- `find_by_public_id(public_id: UUID) -> Document | None`: Find by public UUID
- `find_active() -> FindMany`: Query only active (non-deleted) documents
- `find_by_owner(owner_id: PydanticObjectId) -> FindMany`: Query by owner
- `soft_delete(deleted_by: PydanticObjectId) -> None`: Mark as deleted

**Code Reference**: [base.py](app/models/base.py:1-200)

### 9. Permission System (`app/core/deps.py`)

**Purpose**: Fine-grained authorization for API endpoints.

**Permission Levels**:

#### AuthLevel Enum
```python
class AuthLevel(str, Enum):
    PUBLIC = "public"               # No authentication required
    AUTHENTICATED = "authenticated" # Valid JWT token required
    OWNER = "owner"                # User must own the resource
    ADMIN = "admin"                # Admin role required
    CUSTOM = "custom"              # Custom permission checker function
```

#### GroupAuthLevel Enum
```python
class GroupAuthLevel(str, Enum):
    GROUP_MEMBER = "group_member"  # Must be member of resource's group
    GROUP_ADMIN = "group_admin"    # Must be admin in resource's group
    GROUP_OWNER = "group_owner"    # Must be owner of resource's group
```

**Dependency Functions**:

```python
def get_current_user() -> UserContext | None:
    """Get current user (optional, returns None if unauthenticated)"""
    return _current_user.get()

def get_required_user() -> UserContext:
    """Get current user (required, raises 401 if unauthenticated)"""
    user = get_current_user()
    if not user:
        raise InvalidCredentialsException("Authentication required")
    return user

def get_required_admin() -> UserContext:
    """Get current user (required, raises 403 if not admin)"""
    user = get_required_user()
    if user.role < UserRole.ADMIN:
        raise PermissionDeniedException("Admin access required")
    return user

def create_ownership_verifier(resource_getter: Callable):
    """Factory for ownership verification dependencies"""
    async def verify_ownership(
        public_id: UUID,
        user: UserContext = Depends(get_required_user)
    ):
        resource = await resource_getter(public_id)
        if not resource:
            raise NotFoundException(f"Resource {public_id} not found")

        # Allow admins or owners
        if user.role >= UserRole.ADMIN or resource.owner_id == user.id:
            return resource

        raise PermissionDeniedException("You don't own this resource")

    return verify_ownership

def create_custom_permission_verifier(checker: Callable):
    """Factory for custom permission logic"""
    async def verify_permission(
        resource: Any,
        user: UserContext = Depends(get_required_user)
    ):
        if not await checker(user, resource):
            raise PermissionDeniedException("Permission denied")
        return resource

    return verify_permission
```

**Usage in Routes**:
```python
# Public endpoint
@router.get("/public")
async def public_endpoint():
    return {"message": "No auth required"}

# Authenticated endpoint
@router.get("/profile")
async def get_profile(user: UserContext = Depends(get_required_user)):
    return {"username": user.username}

# Admin-only endpoint
@router.post("/admin/users")
async def create_user(
    data: CreateUserDTO,
    admin: UserContext = Depends(get_required_admin)
):
    # Only admins can create users
    ...

# Owner or admin endpoint
@router.put("/users/{public_id}")
async def update_user(
    public_id: UUID,
    data: UpdateUserDTO,
    user: UserContext = Depends(create_ownership_verifier(User.find_by_public_id))
):
    # User must own the resource or be an admin
    ...
```

**Code Reference**: [deps.py](app/core/deps.py)

### 10. Rate Limiting (`app/core/middleware/rate_limit.py`)

**Purpose**: Throttle requests per user/IP to prevent abuse.

**Implementation**:
- Redis-backed counters with TTL
- Configurable limits per endpoint
- Default: 100 requests/hour for general endpoints, 5/minute for auth
- Returns 429 status when limit exceeded

**Key Features**:
- User-based limiting (authenticated requests)
- IP-based limiting (unauthenticated requests)
- Sliding window algorithm
- `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` headers

**Code Reference**: [rate_limit.py](app/core/middleware/rate_limit.py)

## Automatic CRUD Generation Flow

This section details the complete lifecycle of automatic CRUD generation from decorator to API endpoint.

### Phase 1: Model Definition and Registration

**Step 1: Developer defines model with decorators**

```python
# app/models/user.py

from app.models.base import BaseFastForgeDocument
from app.core.decorators import crud_model, field_visibility
from app.core.enums import CRUDOperation, AuthLevel

@crud_model(
    operations={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,
            rate_limit=50
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN
        )
    },
    searchable_fields=["username", "email"],
    filterable_fields=["role", "is_active", "created_at"],
    sortable_fields=["created_at", "updated_at", "username"],
    soft_delete=True
)
@field_visibility({
    "public": ["username", "public_id"],
    "users": ["email", "created_at", "updated_at"],
    "owner": ["role", "last_login", "is_active"],
    "admin": ["created_by", "owner_id", "deleted_at"]
})
class User(BaseFastForgeDocument):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(unique=True)
    hashed_password: str
    role: UserRole = UserRole.USER
    last_login: datetime | None = None

    class Settings:
        name = "users"  # MongoDB collection name
```

**Step 2: Decorator creates and registers ModelConfig**

```python
# Inside @crud_model decorator

def crud_model(operations, searchable_fields, filterable_fields, sortable_fields, soft_delete=True):
    def decorator(cls):
        # Create immutable configuration
        model_config = ModelConfig(
            model_class=cls,
            table_name=cls.Settings.name,
            endpoints={
                CRUDOperation.CREATE: operations.get(CRUDOperation.CREATE),
                CRUDOperation.READ: operations.get(CRUDOperation.READ),
                CRUDOperation.UPDATE: operations.get(CRUDOperation.UPDATE),
                CRUDOperation.DELETE: operations.get(CRUDOperation.DELETE),
                CRUDOperation.LIST: operations.get(CRUDOperation.LIST),
            },
            soft_delete=soft_delete,
            field_visibility=get_field_visibility(cls),  # From @field_visibility
            searchable_fields=searchable_fields,
            filterable_fields=filterable_fields,
            sortable_fields=sortable_fields
        )

        # Register in singleton registry
        ModelRegistry.get_instance().register(model_config)

        return cls
    return decorator
```

**Step 3: Registry stores configuration**

```python
# app/core/registry.py

class ModelRegistry:
    _instance: ModelRegistry | None = None
    _models: dict[str, ModelConfig] = {}

    @classmethod
    def get_instance(cls) -> ModelRegistry:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, config: ModelConfig) -> None:
        model_name = config.model_class.__name__
        self._models[model_name] = config
        logger.info(f"Registered model: {model_name}")
```

### Phase 2: Application Startup and Route Generation

**Step 4: Application factory generates routes**

```python
# app/main.py

def create_application() -> FastAPI:
    app = FastAPI(title="FastForgeV2")

    # ... middleware setup ...

    # Generate CRUD routes for all registered models
    registry = ModelRegistry.get_instance()
    for model_name in registry.all_models().keys():
        router = RouteGenerator.generate_crud_routes(model_name)
        app.include_router(router, prefix="/api", tags=[model_name])

    # ... manual routes ...

    return app
```

**Step 5: RouteGenerator creates endpoints**

```python
# app/api/generator/route_generator.py

class RouteGenerator:
    @staticmethod
    def generate_crud_routes(model_name: str) -> APIRouter:
        # Get configuration from registry
        registry = ModelRegistry.get_instance()
        config = registry.get(model_name)

        router = APIRouter()
        table_name = config.table_name

        # Generate CREATE endpoint if enabled
        if config.endpoints[CRUDOperation.CREATE].enabled:
            create_endpoint = RouteGenerator._create_create_endpoint(config)
            router.add_api_route(
                path=f"/{table_name}",
                endpoint=create_endpoint,
                methods=["POST"],
                response_model=None,  # Dynamic DTO
                status_code=201
            )

        # Generate READ endpoint if enabled
        if config.endpoints[CRUDOperation.READ].enabled:
            read_endpoint = RouteGenerator._create_read_endpoint(config)
            router.add_api_route(
                path=f"/{table_name}/{{public_id}}",
                endpoint=read_endpoint,
                methods=["GET"],
                response_model=None  # Dynamic DTO
            )

        # Generate UPDATE endpoint if enabled
        if config.endpoints[CRUDOperation.UPDATE].enabled:
            update_endpoint = RouteGenerator._create_update_endpoint(config)
            router.add_api_route(
                path=f"/{table_name}/{{public_id}}",
                endpoint=update_endpoint,
                methods=["PUT"],
                response_model=None
            )

        # Generate DELETE endpoint if enabled
        if config.endpoints[CRUDOperation.DELETE].enabled:
            delete_endpoint = RouteGenerator._create_delete_endpoint(config)
            router.add_api_route(
                path=f"/{table_name}/{{public_id}}",
                endpoint=delete_endpoint,
                methods=["DELETE"],
                status_code=204
            )

        # Generate LIST endpoint if enabled
        if config.endpoints[CRUDOperation.LIST].enabled:
            list_endpoint = RouteGenerator._create_list_endpoint(config)
            router.add_api_route(
                path=f"/{table_name}",
                endpoint=list_endpoint,
                methods=["GET"],
                response_model=None
            )

        return router
```

**Step 6: DTOGenerator creates request/response schemas**

```python
# app/schemas/generator/class_generator.py

class DTOGenerator:
    @staticmethod
    def generate_create_dto(config: ModelConfig) -> type[BaseModel]:
        """Generate DTO for CREATE operation (exclude auto-generated fields)"""
        model_class = config.model_class

        # Get fields from model
        fields = {}
        for field_name, field_info in model_class.__fields__.items():
            # Exclude auto-generated fields
            if field_name in ["id", "public_id", "created_at", "updated_at",
                              "created_by", "owner_id", "is_active", "deleted_at", "deleted_by"]:
                continue

            # Exclude password hash (use 'password' input instead)
            if field_name == "hashed_password":
                fields["password"] = (str, Field(min_length=8))
                continue

            fields[field_name] = (field_info.annotation, field_info)

        # Create dynamic Pydantic model
        return create_model(f"Create{model_class.__name__}DTO", **fields)

    @staticmethod
    def generate_read_dto(config: ModelConfig, access_level: str) -> type[BaseModel]:
        """Generate DTO for READ operation with field visibility"""
        model_class = config.model_class
        visible_fields = config.field_visibility.get_visible_fields(access_level)

        # Always include public_id
        fields = {"public_id": (UUID, ...)}

        for field_name in visible_fields:
            if field_name in model_class.__fields__:
                field_info = model_class.__fields__[field_name]
                fields[field_name] = (field_info.annotation, field_info)

        return create_model(f"Read{model_class.__name__}DTO", **fields)

    @staticmethod
    def generate_update_dto(config: ModelConfig) -> type[BaseModel]:
        """Generate DTO for UPDATE operation (all fields optional)"""
        model_class = config.model_class

        fields = {}
        for field_name, field_info in model_class.__fields__.items():
            # Exclude immutable fields
            if field_name in ["id", "public_id", "created_at", "created_by",
                              "owner_id", "deleted_at", "deleted_by"]:
                continue

            # Make all fields optional for partial updates
            optional_annotation = field_info.annotation | None
            fields[field_name] = (optional_annotation, None)

        return create_model(f"Update{model_class.__name__}DTO", **fields)

    @staticmethod
    def generate_list_dto(config: ModelConfig, access_level: str) -> type[BaseModel]:
        """Generate DTO for LIST operation (similar to READ but may exclude sensitive fields)"""
        # Same as read_dto but potentially with fewer fields for performance
        return DTOGenerator.generate_read_dto(config, access_level)
```

### Phase 3: Request Processing

**Step 7: Client makes API request**

```http
POST /api/users HTTP/1.1
Host: localhost:8000
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "SecurePass123!"
}
```

**Step 8: Middleware stack processes request**

```python
# 1. AuthenticationMiddleware
#    - Extracts Bearer token
#    - Validates JWT signature and expiration
#    - Checks Redis blacklist
#    - Creates UserContext(id=..., email="admin@example.com", role=ADMIN, username="admin")
#    - Calls set_current_user(context)

# 2. RateLimitMiddleware
#    - Checks Redis counter for user:admin@example.com:create_user
#    - Current count: 23/50 (within limit)
#    - Increments counter with 1-hour TTL
#    - Adds headers: X-RateLimit-Limit: 50, X-RateLimit-Remaining: 27

# 3. ValidationMiddleware
#    - Parses JSON body
#    - Validates against CreateUserDTO schema
#    - Checks username length (3-50 chars): ✓
#    - Validates email format: ✓
#    - Checks password min length (8 chars): ✓
```

**Step 9: Route handler executes**

```python
# Generated CREATE endpoint

async def create_user(
    data: CreateUserDTO = Body(...),
    admin: UserContext = Depends(get_required_admin)  # AuthLevel.ADMIN requirement
):
    # 1. Check admin authorization (already done by dependency)

    # 2. Hash password
    from app.services.auth import AuthService
    hashed_password = AuthService.hash_password(data.password)

    # 3. Create user document
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hashed_password,
        role=data.role if hasattr(data, 'role') else UserRole.USER
        # Auto-populated by lifecycle hooks:
        # - public_id = uuid4()
        # - created_at = utcnow()
        # - updated_at = utcnow()
        # - created_by = admin.id
    )

    # 4. Insert into database
    await user.insert()  # Triggers @after_event(Insert) → sets owner_id = user.id

    # 5. Generate response DTO with field visibility
    response_dto = DTOGenerator.generate_read_dto(config, access_level="admin")
    return response_dto.from_orm(user)
```

**Step 10: Response returned**

```http
HTTP/1.1 201 Created
Content-Type: application/json
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 27
X-RateLimit-Reset: 1704067200

{
  "public_id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "johndoe",
  "email": "john@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2025-12-30T10:30:00Z",
  "updated_at": "2025-12-30T10:30:00Z",
  "created_by": "507f1f77bcf86cd799439011",
  "owner_id": "507f1f77bcf86cd799439012"
}
```

### Phase 4: Advanced Query Operations (LIST)

**Step 11: Client requests paginated list with filters**

```http
GET /api/users?page=2&limit=10&role=admin&is_active=true&sort_by=created_at&sort_order=desc HTTP/1.1
Host: localhost:8000
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Step 12: QueryBuilder constructs database query**

```python
# Generated LIST endpoint

async def list_users(
    pagination: PaginationParams = Depends(),  # page=2, limit=10
    filters: FilterParams = Depends(),         # role=admin, is_active=true
    sort: SortParams = Depends(),              # sort_by=created_at, sort_order=desc
    admin: UserContext = Depends(get_required_admin)
):
    # 1. Validate filters against filterable_fields
    config = ModelRegistry.get_instance().get("User")
    for filter_key in filters.filters.keys():
        if filter_key not in config.filterable_fields:
            raise ValidationException(f"Cannot filter by {filter_key}")

    # 2. Validate sort field
    if sort.sort_by not in config.sortable_fields:
        raise ValidationException(f"Cannot sort by {sort.sort_by}")

    # 3. Build query
    query_builder = QueryBuilder(User)
    query = query_builder.build_query(
        pagination=pagination,
        filters=filters,
        sort=sort
    )

    # Translates to MongoDB:
    # User.find({"role": "admin", "is_active": true})
    #     .sort("-created_at")  # Descending
    #     .skip(10)             # (page-1) * limit
    #     .limit(10)

    # 4. Execute query
    users = await query.to_list()
    total_count = await User.find(filters.filters).count()

    # 5. Generate response DTOs
    response_dto = DTOGenerator.generate_list_dto(config, access_level="admin")
    items = [response_dto.from_orm(user) for user in users]

    # 6. Create pagination metadata
    return {
        "items": items,
        "pagination": {
            "page": pagination.page,
            "limit": pagination.limit,
            "total": total_count,
            "pages": math.ceil(total_count / pagination.limit),
            "has_next": pagination.page < math.ceil(total_count / pagination.limit),
            "has_prev": pagination.page > 1
        }
    }
```

**Step 13: Paginated response**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "items": [
    {
      "public_id": "550e8400-e29b-41d4-a716-446655440000",
      "username": "admin2",
      "email": "admin2@example.com",
      "role": "admin",
      "is_active": true,
      "created_at": "2025-12-29T15:20:00Z",
      "created_by": "507f1f77bcf86cd799439011",
      "owner_id": "507f1f77bcf86cd799439013"
    },
    {
      "public_id": "650e8400-e29b-41d4-a716-446655440001",
      "username": "admin1",
      "email": "admin1@example.com",
      "role": "admin",
      "is_active": true,
      "created_at": "2025-12-28T10:15:00Z",
      "created_by": "507f1f77bcf86cd799439011",
      "owner_id": "507f1f77bcf86cd799439014"
    }
  ],
  "pagination": {
    "page": 2,
    "limit": 10,
    "total": 25,
    "pages": 3,
    "has_next": true,
    "has_prev": true
  }
}
```

### Complete Flow Diagram

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant Decorator as @crud_model
    participant Registry as ModelRegistry
    participant App as FastAPI App
    participant Generator as RouteGenerator
    participant Client as API Client
    participant MW as Middleware Stack
    participant Route as Generated Route
    participant DB as MongoDB

    Dev->>Decorator: Define model with @crud_model
    Decorator->>Registry: Register ModelConfig
    Registry-->>Decorator: Configuration stored

    App->>Registry: Get all registered models
    Registry-->>App: List of model configs
    App->>Generator: generate_crud_routes(model_name)
    Generator->>Registry: Get ModelConfig
    Registry-->>Generator: ModelConfig
    Generator->>Generator: Create route functions
    Generator->>Generator: Generate DTOs
    Generator-->>App: APIRouter with endpoints
    App->>App: include_router(router)

    Client->>MW: POST /api/users + JWT token
    MW->>MW: AuthenticationMiddleware validates JWT
    MW->>MW: set_current_user(UserContext)
    MW->>MW: RateLimitMiddleware checks limit
    MW->>MW: ValidationMiddleware validates body
    MW->>Route: Forward to route handler
    Route->>Route: get_required_admin dependency
    Route->>DB: await user.insert()
    DB-->>Route: User created
    Route->>Route: Generate response DTO
    Route-->>Client: 201 Created + JSON response
```

## Design Patterns

FastForgeV2 employs several well-established design patterns:

### 1. Singleton Pattern

**Components**: `ModelRegistry`, `DatabaseManager`, `RedisManager`, `Settings`

**Purpose**: Ensure single instance of configuration and connection managers across the application.

**Implementation**:
```python
class ModelRegistry:
    _instance: ModelRegistry | None = None

    @classmethod
    def get_instance(cls) -> ModelRegistry:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
```

**Benefits**:
- Thread-safe access to shared configuration
- Consistent state across application lifecycle
- Lazy initialization for performance

### 2. Factory Pattern

**Components**: `create_application()`, `DTOGenerator`, `RouteGenerator`

**Purpose**: Encapsulate object creation logic and enable dynamic generation.

**Implementation**:
```python
def create_application() -> FastAPI:
    """Factory function creating configured FastAPI instance"""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION
    )

    # Configure middleware, routes, error handlers
    setup_middleware(app)
    setup_routes(app)
    setup_exception_handlers(app)

    return app

class DTOGenerator:
    @staticmethod
    def generate_create_dto(config: ModelConfig) -> type[BaseModel]:
        """Factory method creating Pydantic models dynamically"""
        return create_model(f"Create{config.model_class.__name__}DTO", **fields)
```

**Benefits**:
- Separation of construction from usage
- Flexibility to change creation logic without affecting clients
- Support for dynamic schema generation

### 3. Decorator Pattern

**Components**: `@crud_model`, `@field_visibility`, `@permission_checker`

**Purpose**: Add metadata and behavior to classes declaratively.

**Implementation**:
```python
def crud_model(operations, searchable_fields, filterable_fields, sortable_fields):
    def decorator(cls):
        # Create configuration
        config = ModelConfig(...)

        # Register configuration
        ModelRegistry.get_instance().register(config)

        # Return unmodified class
        return cls
    return decorator
```

**Benefits**:
- Clean, readable configuration
- Separation of concerns (business logic vs. API configuration)
- Composable decorators

### 4. Middleware Pattern

**Components**: `AuthenticationMiddleware`, `RateLimitMiddleware`, `ValidationMiddleware`

**Purpose**: Process requests/responses through layered pipeline.

**Implementation**:
```python
class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Pre-processing: Extract and validate JWT
        token = extract_token(request)
        user_context = await validate_token(token)
        set_current_user(user_context)

        # Call next middleware/route
        response = await call_next(request)

        # Post-processing: Clear context
        set_current_user(None)

        return response
```

**Benefits**:
- Cross-cutting concerns separated from business logic
- Reusable request processing layers
- Clear order of execution

### 5. Registry Pattern

**Components**: `ModelRegistry`, `PermissionCheckerRegistry`

**Purpose**: Centralized storage for runtime lookups.

**Implementation**:
```python
class ModelRegistry:
    _models: dict[str, ModelConfig] = {}

    def register(self, config: ModelConfig) -> None:
        self._models[config.model_class.__name__] = config

    def get(self, model_name: str) -> ModelConfig:
        return self._models[model_name]
```

**Benefits**:
- Decouples registration from usage
- Runtime introspection capabilities
- Type-safe lookups

### 6. Context Manager Pattern

**Components**: `lifespan()` context manager for FastAPI

**Purpose**: Manage resource lifecycle (startup/shutdown).

**Implementation**:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize resources
    await DatabaseManager.get_instance().connect_to_database(document_models)
    await RedisManager.get_instance().connect()
    logger.info("Application started")

    yield  # Application running

    # Shutdown: Cleanup resources
    await DatabaseManager.get_instance().disconnect_from_database()
    await RedisManager.get_instance().disconnect()
    logger.info("Application shutdown")
```

**Benefits**:
- Guaranteed cleanup even on errors
- Clear resource ownership
- Exception-safe resource management

### 7. Repository Pattern

**Components**: Beanie ODM models with query methods

**Purpose**: Abstract data access logic from business logic.

**Implementation**:
```python
class User(BaseFastForgeDocument):
    @classmethod
    async def find_by_email(cls, email: str) -> User | None:
        return await cls.find_one({"email": email})

    @classmethod
    async def find_active_users(cls) -> list[User]:
        return await cls.find({"is_active": True}).to_list()

    async def soft_delete(self, deleted_by: PydanticObjectId) -> None:
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        self.deleted_by = deleted_by
        await self.save()
```

**Benefits**:
- Database operations encapsulated in models
- Consistent query interface
- Easy to test with mock repositories

### 8. Dependency Injection

**Components**: FastAPI `Depends()` for authentication and authorization

**Purpose**: Inject dependencies into route handlers without tight coupling.

**Implementation**:
```python
# Dependency functions
def get_required_user() -> UserContext:
    user = get_current_user()
    if not user:
        raise InvalidCredentialsException()
    return user

def get_required_admin() -> UserContext:
    user = get_required_user()
    if user.role < UserRole.ADMIN:
        raise PermissionDeniedException()
    return user

# Route using dependencies
@router.get("/profile")
async def get_profile(user: UserContext = Depends(get_required_user)):
    return {"username": user.username}

@router.post("/users")
async def create_user(
    data: CreateUserDTO,
    admin: UserContext = Depends(get_required_admin)
):
    # Only admins reach here
    ...
```

**Benefits**:
- Testable (easily mock dependencies)
- Reusable authorization logic
- Clear declaration of route requirements

## Data Flow Examples

### Example 1: User Registration

```mermaid
sequenceDiagram
    participant Client
    participant AuthMW as Auth Middleware
    participant RateLimitMW as Rate Limit MW
    participant ValidationMW as Validation MW
    participant Route as /auth/register
    participant AuthService
    participant User as User Model
    participant DB as MongoDB
    participant JWT as JWT Service
    participant Redis

    Client->>AuthMW: POST /auth/register
    Note over AuthMW: No token (public endpoint)
    AuthMW->>RateLimitMW: Continue
    RateLimitMW->>Redis: Check IP rate limit
    Redis-->>RateLimitMW: 3/5 requests (within limit)
    RateLimitMW->>ValidationMW: Continue
    ValidationMW->>ValidationMW: Validate RegisterDTO
    ValidationMW->>Route: Valid request
    Route->>AuthService: register_user(data)
    AuthService->>User: Check email uniqueness
    User->>DB: find_one({email: ...})
    DB-->>User: Not found (unique)
    AuthService->>AuthService: hash_password(password)
    AuthService->>User: Create user instance
    User->>User: @before_event(Insert) lifecycle hooks
    User->>DB: insert()
    DB-->>User: User created
    User->>User: @after_event(Insert) set owner_id
    User->>DB: update({owner_id: self.id})
    DB-->>User: Updated
    AuthService->>JWT: create_access_token(user_id, email, role)
    JWT->>JWT: Generate JWT with 30min expiry
    JWT-->>AuthService: access_token
    AuthService->>JWT: create_refresh_token(user_id)
    JWT->>JWT: Generate JWT with 7d expiry
    JWT-->>AuthService: refresh_token
    AuthService-->>Route: tokens + user_data
    Route-->>Client: 201 Created + {access_token, refresh_token, user}
```

**Key Steps**:
1. Public endpoint requires no authentication
2. IP-based rate limiting (5/minute for auth endpoints)
3. Validation of email format, password strength, username constraints
4. Uniqueness check for email
5. Password hashing with bcrypt
6. User creation with auto-populated fields
7. Self-ownership assignment via lifecycle hook
8. JWT token pair generation
9. Response with tokens and sanitized user data (no password)

### Example 2: Updating User Profile (Owner)

```mermaid
sequenceDiagram
    participant Client
    participant AuthMW as Auth Middleware
    participant RateLimitMW as Rate Limit MW
    participant Route as PUT /users/{id}
    participant OwnershipVerifier
    participant User as User Model
    participant DB as MongoDB
    participant Redis

    Client->>AuthMW: PUT /users/550e...440000<br/>Authorization: Bearer token
    AuthMW->>Redis: Check token blacklist
    Redis-->>AuthMW: Token valid (not blacklisted)
    AuthMW->>AuthMW: Validate JWT signature & expiry
    AuthMW->>AuthMW: Extract claims (user_id, role, email)
    AuthMW->>AuthMW: set_current_user(UserContext)
    AuthMW->>RateLimitMW: Continue with user context
    RateLimitMW->>Redis: Check user rate limit
    Redis-->>RateLimitMW: 45/100 requests (within limit)
    RateLimitMW->>Route: Continue
    Route->>OwnershipVerifier: Depends(create_ownership_verifier)
    OwnershipVerifier->>User: find_by_public_id(550e...440000)
    User->>DB: find_one({public_id: ...})
    DB-->>User: User document
    User-->>OwnershipVerifier: User instance
    OwnershipVerifier->>OwnershipVerifier: Check: user.id == resource.owner_id<br/>OR user.role >= ADMIN
    Note over OwnershipVerifier: User owns this resource ✓
    OwnershipVerifier-->>Route: Authorized
    Route->>User: Update fields from UpdateUserDTO
    User->>User: @before_event(Update) update updated_at
    User->>DB: save()
    DB-->>User: Updated
    User-->>Route: Updated user
    Route-->>Client: 200 OK + updated user data
```

**Key Steps**:
1. JWT token validated and checked against Redis blacklist
2. User context injected via `set_current_user()`
3. User-based rate limiting (100/hour)
4. Ownership verification: user owns resource OR is admin
5. Partial update with nullable fields (only provided fields updated)
6. `updated_at` auto-updated via lifecycle hook
7. Response with updated user data (field visibility applied)

### Example 3: Listing Users with Filters (Admin)

```mermaid
sequenceDiagram
    participant Client
    participant AuthMW as Auth Middleware
    participant Route as GET /users
    participant AdminDep as get_required_admin
    participant QueryBuilder
    participant User as User Model
    participant DB as MongoDB

    Client->>AuthMW: GET /users?page=2&limit=10<br/>&role=admin&sort_by=created_at<br/>Authorization: Bearer admin_token
    AuthMW->>AuthMW: Validate JWT
    AuthMW->>AuthMW: set_current_user(UserContext(role=ADMIN))
    AuthMW->>Route: Continue
    Route->>AdminDep: Depends(get_required_admin)
    AdminDep->>AdminDep: Check user.role >= ADMIN
    Note over AdminDep: User is ADMIN ✓
    AdminDep-->>Route: Authorized
    Route->>QueryBuilder: build_query(pagination, filters, sort)
    QueryBuilder->>QueryBuilder: Validate filters against filterable_fields
    QueryBuilder->>QueryBuilder: Validate sort field against sortable_fields
    QueryBuilder->>QueryBuilder: Build MongoDB query:<br/>{role: "admin"}
    QueryBuilder->>User: find({role: "admin"})<br/>.sort("-created_at")<br/>.skip(10).limit(10)
    User->>DB: Execute query
    DB-->>User: 10 user documents
    User-->>Route: Users list
    Route->>User: count({role: "admin"})
    User->>DB: Count query
    DB-->>User: Total: 25
    User-->>Route: Total count
    Route->>Route: Generate DTOs with admin field visibility
    Route->>Route: Calculate pagination metadata:<br/>pages=3, has_next=true, has_prev=true
    Route-->>Client: 200 OK + {items: [...], pagination: {...}}
```

**Key Steps**:
1. Admin authentication required (role check)
2. Query parameter parsing (pagination, filters, sort)
3. Validation of filter fields against model's `filterable_fields`
4. Validation of sort field against model's `sortable_fields`
5. MongoDB query construction with skip/limit
6. Total count query for pagination metadata
7. DTO generation with admin-level field visibility
8. Pagination metadata calculation

### Example 4: Soft Delete with Audit Trail

```mermaid
sequenceDiagram
    participant Client
    participant AuthMW as Auth Middleware
    participant Route as DELETE /users/{id}
    participant AdminDep as get_required_admin
    participant User as User Model
    participant DB as MongoDB

    Client->>AuthMW: DELETE /users/550e...440000<br/>Authorization: Bearer admin_token
    AuthMW->>AuthMW: Validate JWT
    AuthMW->>AuthMW: set_current_user(UserContext(id=admin_id, role=ADMIN))
    AuthMW->>Route: Continue
    Route->>AdminDep: Depends(get_required_admin)
    AdminDep-->>Route: Admin authorized
    Route->>User: find_by_public_id(550e...440000)
    User->>DB: find_one({public_id: ...})
    DB-->>User: User document
    User-->>Route: User instance
    Route->>User: soft_delete(deleted_by=admin_id)
    Note over User: Soft delete (not hard delete)
    User->>User: Set is_active = False
    User->>User: Set deleted_at = utcnow()
    User->>User: Set deleted_by = admin_id
    User->>User: @before_event(Update) update updated_at
    User->>DB: save()
    DB-->>User: Updated (soft deleted)
    User-->>Route: Deletion complete
    Route-->>Client: 204 No Content

    Note over DB: User still in database<br/>Audit trail preserved:<br/>- deleted_at timestamp<br/>- deleted_by (admin ID)<br/>- is_active = false
```

**Key Steps**:
1. Admin authorization required for delete
2. User found by `public_id` (UUID, not internal ObjectId)
3. Soft delete: mark `is_active=False` instead of removing document
4. Audit trail: `deleted_at` timestamp and `deleted_by` admin ID recorded
5. `updated_at` auto-updated
6. Document persists in database for audit/recovery purposes
7. Future queries use `find_active()` to exclude deleted documents

### Example 5: Group-Based Authorization

```mermaid
sequenceDiagram
    participant Client
    participant AuthMW as Auth Middleware
    participant Route as POST /groups/{id}/files
    participant GroupAuthVerifier
    participant GroupMembership
    participant File as File Model
    participant DB as MongoDB

    Client->>AuthMW: POST /groups/750a.../files<br/>Authorization: Bearer token
    AuthMW->>AuthMW: set_current_user(UserContext)
    AuthMW->>Route: Continue
    Route->>GroupAuthVerifier: Depends(verify_group_member)
    GroupAuthVerifier->>GroupMembership: find_one({group_id: ..., user_id: ...})
    GroupMembership->>DB: Query membership
    DB-->>GroupMembership: Membership found (role=MEMBER)
    GroupMembership-->>GroupAuthVerifier: User is GROUP_MEMBER
    Note over GroupAuthVerifier: Auth level: GROUP_MEMBER<br/>User role: MEMBER ✓
    GroupAuthVerifier-->>Route: Authorized
    Route->>File: Create file instance
    File->>File: Set group_id = 750a...
    File->>File: Set owner_id = current_user.id
    File->>File: Set created_by = current_user.id
    File->>DB: insert()
    DB-->>File: File created
    File-->>Route: File instance
    Route-->>Client: 201 Created + file data
```

**Key Steps**:
1. User authenticated via JWT
2. Group membership verification via `GroupMembership` model
3. Check user's role in group (MEMBER, ADMIN, OWNER)
4. Authorization based on `GroupAuthLevel` requirement
5. File created with group association
6. Ownership and creator recorded for audit trail

---

This documentation provides a comprehensive overview of FastForgeV2's architecture, component responsibilities, and the automatic CRUD generation system. For implementation details, refer to the source code in the respective files.
