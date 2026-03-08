# ModelRegistry Documentation

## Overview

The `ModelRegistry` is a centralized singleton for storing and retrieving model configurations in the kifekwa framework. It acts as a central repository for all model metadata, including CRUD endpoint configurations, authentication levels, and other behavioral settings.

## Architecture

### Core Components

1. **ModelRegistry (Singleton)**: Central storage for all model configurations
2. **ModelConfig (Dataclass)**: Immutable configuration for a single model
3. **EndpointConfig (Dataclass)**: Configuration for individual CRUD endpoints
4. **AuthLevel (Enum)**: Authentication levels for operations
5. **CRUDOperation (Enum)**: CRUD operation types

## Usage

### Basic Registration

```python
from app.core import ModelRegistry, ModelConfig, AuthLevel, CRUDOperation, EndpointConfig
from app.models.user import User

# Get registry instance (singleton)
registry = ModelRegistry()

# Create model configuration
config = ModelConfig(
    model_class=User,
    table_name="users",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC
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
            auth_level=AuthLevel.AUTHENTICATED
        ),
    },
    soft_delete=True,
    admin_ui=True,
)

# Register the model
registry.register_model("User", config)
```

### Retrieving Configurations

```python
# By model name
config = registry.get_model_config("User")
if config:
    print(f"Table: {config.table_name}")
    print(f"Soft delete: {config.soft_delete}")

# By model class
config = registry.get_model_config_by_class(User)
if config:
    print(f"Admin UI: {config.admin_ui}")

# Check if model exists
if registry.has_model("User"):
    print("User model is registered")

# Check by class
if registry.has_model_class(User):
    print("User class is registered")
```

### Working with Endpoints

```python
config = registry.get_model_config("User")

# Check if endpoint is enabled
if config.is_endpoint_enabled(CRUDOperation.CREATE):
    print("CREATE endpoint is enabled")

# Get endpoint configuration
endpoint_config = config.get_endpoint_config(CRUDOperation.UPDATE)
if endpoint_config:
    print(f"Auth level: {endpoint_config.auth_level}")
    print(f"Rate limit: {endpoint_config.rate_limit}")

# Get auth level for operation
auth_level = config.get_auth_level(CRUDOperation.DELETE)
if auth_level == AuthLevel.ADMIN:
    print("Only admins can delete")
```

### Managing Registry

```python
# Get all registered models
models = registry.get_all_models()
print(f"Registered models: {models}")

# Get all configurations
configs = registry.get_all_configs()
for name, config in configs.items():
    print(f"{name}: {config.table_name}")

# Update existing model
updated_config = ModelConfig(
    model_class=User,
    table_name="updated_users",
    soft_delete=False
)
registry.update_model("User", updated_config)

# Unregister a model
registry.unregister_model("User")

# Clear entire registry (useful for testing)
registry.clear()

# Get registry size
print(f"Number of models: {len(registry)}")

# Check membership with 'in' operator
if "User" in registry:
    print("User is registered")
```

## ModelConfig Options

### Required Fields

- **model_class**: The model class being configured
- **table_name**: Database table/collection name

### Optional Fields

#### CRUD Endpoints
```python
endpoints={
    CRUDOperation.CREATE: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
    CRUDOperation.READ: EndpointConfig(enabled=True, auth_level=AuthLevel.AUTHENTICATED),
    CRUDOperation.UPDATE: EndpointConfig(enabled=True, auth_level=AuthLevel.OWNER),
    CRUDOperation.DELETE: EndpointConfig(enabled=False),  # Disabled
    CRUDOperation.LIST: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
}
```

#### Soft Delete
```python
soft_delete=True  # Use is_active=False instead of hard delete
```

#### Admin UI
```python
admin_ui=True  # Generate admin UI for this model
```

#### Searchable Fields
```python
searchable_fields=["username", "email", "first_name"]
```

#### Filterable Fields
```python
filterable_fields=["role", "is_active", "created_at"]
```

#### Sortable Fields
```python
sortable_fields=["created_at", "updated_at", "username"]
```

#### Field Visibility
```python
field_visibility={
    "public": ["id", "username"],
    "authenticated": ["id", "username", "email"],
    "owner": ["id", "username", "email", "password_hash"],
    "admin": ["*"],  # All fields
}
```

#### Custom Validators
```python
validators={
    "email": [validate_email_format, check_email_domain],
    "username": [validate_username_length, check_profanity],
}
```

#### Metadata
```python
metadata={
    "description": "User accounts for the application",
    "version": "1.0",
    "created_by": "admin",
}
```

## EndpointConfig Options

### Basic Configuration
```python
EndpointConfig(
    enabled=True,
    auth_level=AuthLevel.AUTHENTICATED,
)
```

### With Rate Limiting
```python
EndpointConfig(
    enabled=True,
    auth_level=AuthLevel.PUBLIC,
    rate_limit=100,  # 100 requests per minute
)
```

### With Custom Permission
```python
def custom_permission(user, resource):
    return user.is_team_member(resource.team_id)

EndpointConfig(
    enabled=True,
    auth_level=AuthLevel.CUSTOM,
    custom_permission=custom_permission,
)
```

## Authentication Levels

### PUBLIC
No authentication required - anyone can access.

```python
auth_level=AuthLevel.PUBLIC
```

### AUTHENTICATED
User must be authenticated (logged in).

```python
auth_level=AuthLevel.AUTHENTICATED
```

### OWNER
User must be the owner of the resource.

```python
auth_level=AuthLevel.OWNER
```

### ADMIN
User must have admin role.

```python
auth_level=AuthLevel.ADMIN
```

### CUSTOM
Use a custom permission checker function.

```python
auth_level=AuthLevel.CUSTOM
custom_permission=my_permission_function
```

## Complete Example

### Blog Application

```python
from app.core import (
    ModelRegistry,
    ModelConfig,
    EndpointConfig,
    AuthLevel,
    CRUDOperation,
)
from app.models import User, Article, Comment

# Initialize registry
registry = ModelRegistry()

# Configure User model
user_config = ModelConfig(
    model_class=User,
    table_name="users",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
            rate_limit=5,  # Prevent spam registration
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.ADMIN,  # Only admins can delete users
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
        ),
    },
    soft_delete=True,
    admin_ui=True,
    searchable_fields=["username", "email", "bio"],
    filterable_fields=["role", "is_active", "created_at"],
    sortable_fields=["username", "created_at"],
    metadata={
        "description": "User accounts",
        "version": "1.0",
    },
)

# Configure Article model
article_config = ModelConfig(
    model_class=Article,
    table_name="articles",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,  # Must be logged in to post
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,  # Anyone can read
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,  # Only author can edit
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,  # Only author can delete
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
        ),
    },
    soft_delete=True,
    admin_ui=True,
    searchable_fields=["title", "content", "tags"],
    filterable_fields=["author_id", "status", "created_at"],
    sortable_fields=["created_at", "title", "views"],
    metadata={
        "description": "Blog articles",
        "max_content_length": 50000,
    },
)

# Configure Comment model
comment_config = ModelConfig(
    model_class=Comment,
    table_name="comments",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.AUTHENTICATED,
            rate_limit=10,  # Prevent comment spam
        ),
        CRUDOperation.READ: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
        ),
        CRUDOperation.UPDATE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,
        ),
        CRUDOperation.DELETE: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.OWNER,
        ),
        CRUDOperation.LIST: EndpointConfig(
            enabled=True,
            auth_level=AuthLevel.PUBLIC,
        ),
    },
    soft_delete=True,
    admin_ui=False,  # No admin UI for comments
    searchable_fields=["content"],
    filterable_fields=["article_id", "author_id", "created_at"],
    sortable_fields=["created_at"],
)

# Register all models
registry.register_model("User", user_config)
registry.register_model("Article", article_config)
registry.register_model("Comment", comment_config)

# Query the registry
print(f"Registered models: {registry.get_all_models()}")
print(f"Total models: {len(registry)}")

# Check specific configuration
user_config = registry.get_model_config("User")
if user_config and user_config.is_endpoint_enabled(CRUDOperation.CREATE):
    create_endpoint = user_config.get_endpoint_config(CRUDOperation.CREATE)
    print(f"User registration auth: {create_endpoint.auth_level}")
    print(f"Rate limit: {create_endpoint.rate_limit} requests/min")
```

## Best Practices

### 1. Register Models at Startup

Register all models during application startup to ensure configurations are available when routes are generated.

```python
# app/main.py
from app.core import ModelRegistry
from app.config.model_configs import register_all_models

@app.on_event("startup")
async def register_models():
    register_all_models()
```

### 2. Use Descriptive Model Names

Use clear, consistent model names that match your class names.

```python
registry.register_model("User", user_config)  # Good
registry.register_model("user_model", user_config)  # Bad
```

### 3. Enable Only Needed Endpoints

Don't enable all CRUD operations by default. Only enable what you need.

```python
# Good - explicit about what's enabled
endpoints={
    CRUDOperation.READ: EndpointConfig(enabled=True),
    CRUDOperation.LIST: EndpointConfig(enabled=True),
}

# Bad - enabling everything
endpoints={
    CRUDOperation.CREATE: EndpointConfig(enabled=True),
    CRUDOperation.READ: EndpointConfig(enabled=True),
    CRUDOperation.UPDATE: EndpointConfig(enabled=True),
    CRUDOperation.DELETE: EndpointConfig(enabled=True),
    CRUDOperation.LIST: EndpointConfig(enabled=True),
}
```

### 4. Use Appropriate Auth Levels

Choose auth levels that match your security requirements.

```python
# Public data - no auth needed
CRUDOperation.READ: EndpointConfig(auth_level=AuthLevel.PUBLIC)

# User data - owner only
CRUDOperation.UPDATE: EndpointConfig(auth_level=AuthLevel.OWNER)

# Dangerous operations - admin only
CRUDOperation.DELETE: EndpointConfig(auth_level=AuthLevel.ADMIN)
```

### 5. Leverage Soft Delete

Use soft delete for data that might need recovery.

```python
soft_delete=True  # Recommended for most models
```

### 6. Add Metadata for Documentation

Use metadata to document your models.

```python
metadata={
    "description": "User accounts for the application",
    "version": "1.0",
    "owner_team": "backend",
    "last_updated": "2025-01-01",
}
```

## Testing

### Clear Registry Between Tests

Always clear the registry between tests to ensure isolation.

```python
import pytest
from app.core import ModelRegistry
from app.utils.singleton import SingletonMeta

@pytest.fixture
def registry():
    # Clear singleton instance before each test
    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()

def test_register_model(registry):
    config = ModelConfig(model_class=User, table_name="users")
    registry.register_model("User", config)
    assert registry.has_model("User")
```

### Test Registry Operations

```python
def test_full_lifecycle(registry):
    # Register
    config = ModelConfig(model_class=User, table_name="users")
    registry.register_model("User", config)

    # Retrieve
    retrieved = registry.get_model_config("User")
    assert retrieved is not None
    assert retrieved.table_name == "users"

    # Update
    updated = ModelConfig(model_class=User, table_name="updated_users")
    registry.update_model("User", updated)

    # Verify update
    retrieved = registry.get_model_config("User")
    assert retrieved.table_name == "updated_users"

    # Unregister
    registry.unregister_model("User")
    assert not registry.has_model("User")
```

## Error Handling

### Empty Model Name
```python
with pytest.raises(ValueError, match="Model name cannot be empty"):
    registry.register_model("", config)
```

### Duplicate Registration
```python
registry.register_model("User", config)
with pytest.raises(ValueError, match="already registered"):
    registry.register_model("User", config)
```

### Update Non-Existent Model
```python
with pytest.raises(KeyError, match="not registered"):
    registry.update_model("NonExistent", config)
```

### Unregister Non-Existent Model
```python
with pytest.raises(KeyError, match="not registered"):
    registry.unregister_model("NonExistent")
```

## Integration with Decorators

The ModelRegistry is designed to work seamlessly with kifekwa decorators:

```python
from app.core import ModelRegistry
from app.core.decorators import crud_model

@crud_model(
    table_name="users",
    endpoints={
        CRUDOperation.CREATE: EndpointConfig(auth_level=AuthLevel.PUBLIC),
    },
    soft_delete=True,
)
class User(BaseFastForgeDocument):
    username: str
    email: str

# The @crud_model decorator automatically registers the model
registry = ModelRegistry()
assert registry.has_model("User")
```

## Performance Considerations

- **Singleton Pattern**: Registry uses singleton pattern, so there's only one instance across the application
- **Immutable Configs**: ModelConfig and EndpointConfig are frozen dataclasses, ensuring thread safety
- **Dictionary Lookup**: All operations use dictionary lookups (O(1) complexity)
- **Memory Efficient**: Stores references to model classes, not instances

## Thread Safety

The ModelRegistry is thread-safe due to:
- Singleton metaclass with lock protection
- Immutable configuration objects (frozen dataclasses)
- No mutable shared state after initialization

## Future Enhancements

Planned features for future versions:
- Configuration validation on registration
- Support for model inheritance hierarchies
- Dynamic configuration reloading (hot reload)
- Configuration export/import (JSON/YAML)
- Registry event hooks (on_register, on_update, etc.)
