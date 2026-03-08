# DTOGenerator Usage Guide

## Overview

The `DTOGenerator` class automatically generates Pydantic DTO (Data Transfer Object) schemas from registered kifekwa models. It integrates with the `ModelRegistry` and respects field visibility configurations.

## Basic Usage

### Initialize the Generator

```python
from app.schemas.generator import DTOGenerator

generator = DTOGenerator()
```

### Scan All Registered Models

```python
# Get metadata for all registered models
metadata_list = generator.scan_models()

for metadata in metadata_list:
    print(f"Model: {metadata.model_name}")
    print(f"  Table: {metadata.table_name}")
    print(f"  Fields: {list(metadata.fields.keys())}")
    print(f"  Searchable: {metadata.searchable_fields}")
```

### Scan Specific Models

```python
# Get metadata for specific models only
user_metadata = generator.scan_models(model_names=["User"])
```

## DTO Generation

### Create DTO (for POST requests)

```python
# Generate a basic create DTO
CreateUserDTO = generator.generate_create_dto("User")

# With custom configuration
from app.schemas.generator import DTOConfig

config = DTOConfig(
    exclude_fields=["hashed_password"],  # Never expose passwords
    optional_fields=["bio", "avatar_url"],  # Make these optional
)
CreateUserDTO = generator.generate_create_dto("User", config=config)

# Use it
user_data = CreateUserDTO(
    email="user@example.com",
    username="johndoe",
    password="secure123",
)
```

### Update DTO (for PUT/PATCH requests)

```python
# Generate update DTO (all fields optional by default for PATCH)
UpdateUserDTO = generator.generate_update_dto("User")

# For PUT (all fields required)
UpdateUserDTOStrict = generator.generate_update_dto(
    "User",
    all_optional=False,
)

# With custom exclusions
config = DTOConfig(
    exclude_fields=["email", "hashed_password"],  # Don't allow email changes
)
UpdateUserDTO = generator.generate_update_dto("User", config=config)

# Use it for partial updates
update_data = UpdateUserDTO(bio="New bio text")
```

### Response DTO (for API responses)

```python
# Basic response DTO
UserResponseDTO = generator.generate_response_dto("User")

# With field visibility for public access
config = DTOConfig(
    access_level="public",
    exclude_fields=["hashed_password", "email_verified"],
)
PublicUserDTO = generator.generate_response_dto("User", config=config)

# For authenticated users
config = DTOConfig(
    access_level="users",
    exclude_fields=["hashed_password"],
)
AuthUserDTO = generator.generate_response_dto("User", config=config)

# For admin access (includes all fields)
config = DTOConfig(
    access_level="admin",
    exclude_fields=["hashed_password"],
)
AdminUserDTO = generator.generate_response_dto("User", config=config)
```

### List DTO (for list/search endpoints)

```python
# Minimal DTO for list views (includes searchable + filterable fields)
UserListDTO = generator.generate_list_dto("User")

# With custom fields
config = DTOConfig(
    include_fields=["public_id", "username", "email"],
    exclude_fields=["hashed_password"],
)
UserListDTO = generator.generate_list_dto("User", config=config)
```

## Field Visibility Levels

The generator respects field visibility configurations set via the `@field_visibility` decorator:

- **public**: Fields visible to everyone (unauthenticated users)
- **users**: Fields visible to authenticated users
- **owner**: Fields visible to resource owners
- **admin**: Fields visible to administrators

### Example with Visibility

```python
# On your model
@field_visibility(
    public=["public_id", "username"],
    users=["public_id", "username", "email", "bio"],
    owner=["public_id", "username", "email", "bio", "phone"],
    admin=["public_id", "username", "email", "bio", "phone", "created_at", "updated_at"],
)
@crud_model(table_name="users")
class User(BaseFastForgeDocument):
    # ...
    pass

# Generate DTOs for different access levels
PublicDTO = generator.generate_response_dto(
    "User",
    config=DTOConfig(access_level="public"),
)
# Only includes: public_id, username

UserDTO = generator.generate_response_dto(
    "User",
    config=DTOConfig(access_level="users"),
)
# Includes: public_id, username, email, bio

AdminDTO = generator.generate_response_dto(
    "User",
    config=DTOConfig(access_level="admin"),
)
# Includes: public_id, username, email, bio, phone, created_at, updated_at
```

## DTOConfig Options

```python
from app.schemas.generator import DTOConfig

config = DTOConfig(
    # Explicitly include only these fields (None = all fields)
    include_fields=["public_id", "username", "email"],

    # Explicitly exclude these fields
    exclude_fields=["hashed_password", "internal_notes"],

    # Make these fields optional (not required)
    optional_fields=["bio", "avatar_url"],

    # Mark these as read-only (excluded from create/update)
    read_only_fields=["created_at", "updated_at"],

    # Field visibility level
    access_level="public",  # or "users", "owner", "admin"
)
```

## Auto-Excluded Fields

The following fields are automatically excluded from DTOs (internal use only):

- `id` - MongoDB ObjectId (use `public_id` instead)
- `revision_id` - Beanie revision tracking
- `created_at` - Auto-managed timestamp
- `updated_at` - Auto-managed timestamp
- `created_by` - Auto-set from context
- `owner_id` - Auto-set from context
- `deleted_at` - Soft delete timestamp
- `deleted_by` - Soft delete user
- `is_active` - Soft delete flag

For **response DTOs**, only `id` and `revision_id` are excluded (timestamps and soft-delete info may be visible to admins).

## Integration with FastAPI

```python
from fastapi import APIRouter, Depends
from app.schemas.generator import DTOGenerator

router = APIRouter()
generator = DTOGenerator()

# Generate DTOs
CreateUserDTO = generator.generate_create_dto(
    "User",
    config=DTOConfig(exclude_fields=["hashed_password"]),
)
UserResponseDTO = generator.generate_response_dto(
    "User",
    config=DTOConfig(
        access_level="users",
        exclude_fields=["hashed_password"],
    ),
)

@router.post("/users", response_model=UserResponseDTO)
async def create_user(data: CreateUserDTO):
    # Create user logic
    pass

@router.get("/users/{user_id}", response_model=UserResponseDTO)
async def get_user(user_id: str):
    # Get user logic
    pass
```

## Permission-Based Filtering

The DTOGenerator provides automatic permission-based filtering through two convenience methods that detect user access levels and generate appropriate DTOs.

### Automatic Access Level Detection

```python
from app.core.context.types import UserContext, UserRole

# Unauthenticated user
access_level = generator.get_access_level_for_user(user=None)
# Returns: "public"

# Authenticated regular user
user = UserContext(
    id="507f1f77bcf86cd799439011",
    email="user@example.com",
    role=UserRole.USER,
    username="john"
)
access_level = generator.get_access_level_for_user(user=user)
# Returns: "users"

# Resource owner
access_level = generator.get_access_level_for_user(
    user=user,
    resource_owner_id="507f1f77bcf86cd799439011"  # Same as user.id
)
# Returns: "owner"

# Admin user
admin = UserContext(
    id="507f1f77bcf86cd799439012",
    email="admin@example.com",
    role=UserRole.ADMIN,
    username="admin"
)
access_level = generator.get_access_level_for_user(user=admin)
# Returns: "admin"
```

### Automatic DTO Generation for Users

```python
# Generate DTO for unauthenticated user (public access)
PublicDTO = generator.generate_response_dto_for_user(
    "User",
    user=None
)

# Generate DTO for authenticated user
from app.core.context.types import UserContext, UserRole

user = UserContext(
    id="507f1f77bcf86cd799439011",
    email="user@example.com",
    role=UserRole.USER
)
UserDTO = generator.generate_response_dto_for_user("User", user=user)

# Generate DTO for resource owner
OwnerDTO = generator.generate_response_dto_for_user(
    "User",
    user=user,
    resource_owner_id="507f1f77bcf86cd799439011"
)

# Generate DTO for admin
admin = UserContext(
    id="507f1f77bcf86cd799439012",
    email="admin@example.com",
    role=UserRole.ADMIN
)
AdminDTO = generator.generate_response_dto_for_user("User", user=admin)

# Auto-detect from context (no user parameter needed)
ResponseDTO = generator.generate_response_dto_for_user("User")
```

### Use in FastAPI Endpoints

```python
from fastapi import APIRouter, Depends
from app.core.context.user_context import get_current_user_from_context
from app.schemas.generator import DTOGenerator

router = APIRouter()
generator = DTOGenerator()

@router.get("/users/{user_id}")
async def get_user(user_id: str):
    # Fetch user from database
    user_doc = await User.find_one(User.public_id == user_id)

    # Generate DTO based on current user's permissions
    # Automatically uses user from context
    ResponseDTO = generator.generate_response_dto_for_user(
        "User",
        resource_owner_id=user_doc.owner_id
    )

    # Serialize and return
    return ResponseDTO(**user_doc.model_dump())

@router.get("/users/{user_id}/profile")
async def get_user_profile(user_id: str):
    user_doc = await User.find_one(User.public_id == user_id)
    current_user = get_current_user_from_context()

    # Explicit user context with additional exclusions
    ResponseDTO = generator.generate_response_dto_for_user(
        "User",
        user=current_user,
        resource_owner_id=user_doc.owner_id,
        additional_excludes=["internal_notes"]
    )

    return ResponseDTO(**user_doc.model_dump())
```

## Advanced: Dynamic DTO Generation

```python
from app.core.context.user_context import get_current_user_from_context

def get_user_dto_for_context():
    """Generate appropriate DTO based on user context."""
    # DEPRECATED: Use generate_response_dto_for_user() instead
    # This method automatically handles access level detection

    return generator.generate_response_dto_for_user("User")
```

## Best Practices

1. **Always exclude sensitive fields** like `hashed_password` from response DTOs
2. **Use field visibility** to control what different user roles can see
3. **Make optional fields explicit** in create/update DTOs
4. **Use list DTOs** for collection endpoints to reduce payload size
5. **Cache generated DTOs** if generating them in request handlers (they're reusable)

## Paginated List Responses

The DTOGenerator provides `PaginationMetadata` and `generate_list_response_schema()` for paginated endpoints:

### PaginationMetadata

```python
from app.schemas.generator import PaginationMetadata

# Create pagination metadata
metadata = PaginationMetadata(
    total=100,  # Total items across all pages
    page=1,     # Current page (1-indexed)
    limit=10,   # Items per page
    pages=10    # Total pages
)
```

### Generate Paginated List Response

```python
# Generate list response schema with pagination
UserListResponse = generator.generate_list_response_schema("User")

# With custom configuration
config = DTOConfig(
    access_level="public",
    exclude_fields=["hashed_password", "email"]
)
PublicUserListResponse = generator.generate_list_response_schema(
    "User",
    config=config
)
```

### Usage in FastAPI

```python
from app.schemas.generator import DTOGenerator, PaginationMetadata

generator = DTOGenerator()
UserListResponse = generator.generate_list_response_schema("User")

@router.get("/users", response_model=UserListResponse)
async def list_users(
    page: int = 1,
    limit: int = 10,
    skip: int = Query(default=0, ge=0)
):
    # Calculate skip
    skip = (page - 1) * limit

    # Get users with pagination
    users = await User.find().skip(skip).limit(limit).to_list()

    # Get total count
    total = await User.find().count()

    # Calculate total pages
    pages = (total + limit - 1) // limit

    # Return paginated response
    return UserListResponse(
        items=users,
        metadata=PaginationMetadata(
            total=total,
            page=page,
            limit=limit,
            pages=pages
        )
    )

# Response format:
# {
#   "items": [
#     {"public_id": "...", "username": "john", "email": "..."},
#     {"public_id": "...", "username": "jane", "email": "..."}
#   ],
#   "metadata": {
#     "total": 100,
#     "page": 1,
#     "limit": 10,
#     "pages": 10
#   }
# }
```

## Example: Complete CRUD DTOs

```python
from app.schemas.generator import DTOGenerator, DTOConfig

generator = DTOGenerator()

# Create DTO - only writable fields, some optional
CreateArticleDTO = generator.generate_create_dto(
    "Article",
    config=DTOConfig(
        optional_fields=["excerpt", "tags"],
    ),
)

# Update DTO - all fields optional for PATCH
UpdateArticleDTO = generator.generate_update_dto(
    "Article",
    all_optional=True,
)

# Response DTO - public view
PublicArticleDTO = generator.generate_response_dto(
    "Article",
    config=DTOConfig(access_level="public"),
)

# List DTO - minimal fields for listings
ArticleListDTO = generator.generate_list_dto("Article")

# Use in FastAPI
@router.post("/articles", response_model=PublicArticleDTO)
async def create_article(data: CreateArticleDTO):
    pass

@router.patch("/articles/{id}", response_model=PublicArticleDTO)
async def update_article(id: str, data: UpdateArticleDTO):
    pass

@router.get("/articles", response_model=list[ArticleListDTO])
async def list_articles():
    pass

@router.get("/articles/{id}", response_model=PublicArticleDTO)
async def get_article(id: str):
    pass
```
