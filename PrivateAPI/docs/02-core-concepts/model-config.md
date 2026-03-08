# Model Configuration Usage Guide

This guide explains how to use the YAML configuration system to override `@crud_model` decorator settings according to the kifekwa CDC specifications.

## Table of Contents

1. [Overview](#overview)
2. [Priority Hierarchy](#priority-hierarchy)
3. [File Organization](#file-organization)
4. [Configuration Structure](#configuration-structure)
5. [Usage Examples](#usage-examples)
6. [API Reference](#api-reference)

---

## Overview

kifekwa supports a **hybrid configuration system** combining:
- **Decorators** (in code): Default values, fast iteration in development
- **YAML files** (external): Production overrides, environment-specific configs
- **Environment variables** (runtime): Deployment-specific settings

This allows you to:
- ✅ Define sensible defaults in code
- ✅ Override settings per environment without code changes
- ✅ Lock critical models against external changes

---

## Priority Hierarchy

Configuration sources are resolved with the following priority (lowest to highest):

```
1. DECORATOR (lowest)  →  2. YAML  →  3. ENVIRONMENT VARIABLES (highest)
```

### Example

```python
# Decorator config (Priority 1 - lowest)
@crud_model(soft_delete=False, admin_ui=False)
class Article(BaseFastForgeDocument):
    pass
```

```yaml
# YAML config (Priority 2 - medium)
models:
  Article:
    soft_delete: true      # Overrides decorator
    admin_ui: true         # Overrides decorator
```

```bash
# Environment variable (Priority 3 - highest)
export ARTICLE_ADMIN_UI=false  # Overrides YAML
```

**Result:**
- `soft_delete: true` (from YAML, overrides decorator)
- `admin_ui: false` (from ENV, overrides YAML)

---

## File Organization

You can organize YAML configuration files in three ways:

### 1. Single Global File (Recommended for small projects)

```
config/
  └── models.yaml         # All models in one file
```

```yaml
models:
  Article:
    soft_delete: true
  User:
    soft_delete: false
  Book:
    soft_delete: true
```

### 2. One File Per Model (Recommended for large projects)

```
config/
  └── models/
      ├── article.yaml
      ├── user.yaml
      └── book.yaml
```

**article.yaml:**
```yaml
models:
  Article:
    soft_delete: true
    admin_ui: true
```

### 3. Per Environment (Recommended for multi-environment deployments)

```
config/
  ├── models.base.yaml       # Base configuration
  ├── models.dev.yaml        # Development overrides
  ├── models.staging.yaml    # Staging overrides
  └── models.production.yaml # Production overrides
```

Load and merge in priority order:
```python
loader = YAMLConfigLoader()
config = loader.load_multiple([
    "config/models.base.yaml",
    f"config/models.{environment}.yaml"
])
```

---

## Configuration Structure

### Complete Model Configuration Schema

```yaml
models:
  ModelName:
    # Basic settings
    table_name: "collection_name"
    description: "Model description for documentation"

    # Authentication per operation
    auth:
      get_all: "public"    # public, users, owner, admin, custom
      get_one: "public"
      create: "users"
      update: "owner"
      delete: "admin"

    # Field visibility per access level
    field_visibility:
      public:              # Visible to everyone
        - field1
        - field2
      users:               # Authenticated users
        - field3
      owner:               # Resource owner
        - field4
      admin:               # Administrators
        - field5
      groups:              # User groups
        premium:
          - premium_field

    # Rate limiting
    rate_limit:
      get_all: "100/hour"
      create: "10/minute"
      update: "20/minute"
      delete: "5/minute"

    # Feature flags
    soft_delete: true
    admin_ui: true
    searchable: true
    enable_external_config: true

    # Custom endpoints (optional)
    endpoints:
      get_all:
        enabled: true
        path: "/custom-path"
```

### Validation Schemas

The system automatically validates YAML against these Pydantic schemas:

- **`ModelAuthConfig`**: Authentication configuration
- **`ModelFieldVisibilityConfig`**: Field visibility rules
- **`ModelRateLimitConfig`**: Rate limiting settings
- **`ModelConfig`**: Complete model configuration
- **`YAMLConfigSchema`**: Root YAML structure

---

## Usage Examples

### Example 1: Basic YAML Loading

```python
from app.config.yaml_loader import YAMLConfigLoader

# Load configuration
loader = YAMLConfigLoader()
config = loader.load_config("config/models.yaml")

# Access models section
print(config["models"]["Article"]["soft_delete"])
# Output: True
```

### Example 2: Using ConfigResolver

```python
from app.config.resolver import ConfigResolver

# Initialize resolver with YAML file
resolver = ConfigResolver(yaml_path="config/models.yaml")

# Get configuration for specific model
article_config = resolver.get_model_config(
    model_name="Article",
    decorator_config={
        "soft_delete": False,  # Decorator default
        "admin_ui": False
    }
)

print(article_config["soft_delete"])  # True (overridden by YAML)
print(article_config["admin_ui"])     # True (overridden by YAML)
```

### Example 3: Priority Resolution with Environment Variables

```python
import os
from app.config.resolver import ConfigResolver

# Set environment variable
os.environ["ARTICLE_ADMIN_UI"] = "false"

resolver = ConfigResolver(yaml_path="config/models.yaml")

article_config = resolver.get_model_config(
    model_name="Article",
    decorator_config={"admin_ui": True},  # Decorator
    env_prefix="ARTICLE_"                 # ENV prefix
)

# ENV has highest priority
print(article_config["admin_ui"])  # "false" (from environment)
```

### Example 4: Merging Multiple YAML Files

```python
from app.config.yaml_loader import YAMLConfigLoader

loader = YAMLConfigLoader()

# Load base config + environment-specific overrides
merged = loader.load_multiple([
    "config/models.base.yaml",
    "config/models.production.yaml"
])

# Later files override earlier files
print(merged["models"]["Article"])
```

### Example 5: Checking Model Configuration Availability

```python
from app.config.resolver import ConfigResolver

resolver = ConfigResolver(yaml_path="config/models.yaml")

# Check if model has YAML configuration
if resolver.has_model_config("Article"):
    print("Article has YAML config")
else:
    print("Article uses decorator config only")

# Get all model configurations
all_configs = resolver.get_all_model_configs()
for model_name, config in all_configs.items():
    print(f"{model_name}: {config.get('table_name')}")
```

### Example 6: Debugging Configuration Priority

```python
from app.config.resolver import ConfigResolver

resolver = ConfigResolver(yaml_path="config/models.yaml")

# Get priority information for a field
info = resolver.get_priority_info(
    field_name="soft_delete",
    decorator_value=False,
    yaml_section="models.Article"
)

print(info)
# Output:
# {
#     'field': 'soft_delete',
#     'source': 'yaml',
#     'final_value': True,
#     'values': {
#         'decorator': False,
#         'yaml': True,
#         'env': None
#     }
# }
```

---

## API Reference

### YAMLConfigLoader

```python
class YAMLConfigLoader:
    def __init__(self, schema: type[BaseModel] | None = None, strict: bool = False)
    def load_config(self, file_path: str | Path, validate: bool = True) -> dict[str, Any]
    def load_multiple(self, file_paths: list[str | Path], validate: bool = True) -> dict[str, Any]
    def dump_config(self, config_data: dict[str, Any], file_path: str | Path, validate: bool = True) -> None
```

### ConfigResolver

```python
class ConfigResolver:
    def __init__(
        self,
        yaml_path: str | Path | None = None,
        settings: Settings | None = None,
        yaml_loader: YAMLConfigLoader | None = None
    )

    def load_yaml(self, yaml_path: str | Path, validate: bool = True) -> None

    def resolve(
        self,
        decorator_config: dict[str, Any] | None = None,
        yaml_section: str | None = None,
        env_overrides: dict[str, Any] | None = None,
        env_prefix: str = "",
        auto_env: bool = False,
        env_keys: list[str] | None = None
    ) -> dict[str, Any]

    def resolve_field(
        self,
        field_name: str,
        decorator_value: Any = None,
        yaml_section: str | None = None,
        env_var_name: str | None = None,
        default: Any = None
    ) -> Any

    def get_model_config(
        self,
        model_name: str,
        decorator_config: dict[str, Any] | None = None,
        env_prefix: str = ""
    ) -> dict[str, Any]

    def get_all_model_configs(self) -> dict[str, dict[str, Any]]

    def has_model_config(self, model_name: str) -> bool

    def get_priority_info(
        self,
        field_name: str,
        decorator_value: Any = None,
        yaml_section: str | None = None,
        env_var_name: str | None = None
    ) -> dict[str, Any]
```

---

## Environment Variable Naming Conventions

Environment variables follow these patterns:

### Standard Pattern
```bash
{PREFIX}{FIELD_NAME}
```

Example:
```bash
ARTICLE_SOFT_DELETE=true
ARTICLE_ADMIN_UI=false
```

### Nested Configuration (Double Underscore)
```bash
{PREFIX}{SECTION}__{FIELD}
```

Example:
```bash
ARTICLE_AUTH__CREATE=admin
ARTICLE_RATE_LIMIT__CREATE=5/minute
```

### Loading from Environment

```python
resolver = ConfigResolver(yaml_path="config/models.yaml")

# Auto-load all environment variables with prefix
article_config = resolver.get_model_config(
    "Article",
    decorator_config={},
    env_prefix="ARTICLE_"  # Loads all ARTICLE_* variables
)
```

---

## Best Practices

### 1. Lock Critical Models

For models like `User` that should not be modified in production:

```python
@crud_model(enable_external_config=False)
class User(BaseFastForgeDocument):
    pass
```

Or in YAML:
```yaml
models:
  User:
    enable_external_config: false
```

### 2. Use Environment Variables for Secrets

Never put secrets in YAML files (which may be committed to version control):

```yaml
# ❌ BAD - Don't put secrets in YAML
security:
  jwt_secret_key: "my-secret-key"
```

```bash
# ✅ GOOD - Use environment variables
export JWT_SECRET_KEY="my-secret-key"
```

### 3. Document Your Overrides

Add comments in YAML files explaining why you override:

```yaml
models:
  Article:
    # Override: Production needs stricter rate limiting
    rate_limit:
      create: "5/minute"  # Was 10/minute in decorator
```

### 4. Validate Before Deployment

Use the `strict` mode to catch configuration errors:

```python
loader = YAMLConfigLoader(strict=True)  # Raises on validation errors
config = loader.load_config("config/models.yaml")
```

### 5. Version Control

- ✅ Commit: `config/examples/*.yaml` (examples)
- ✅ Commit: `config/models.base.yaml` (base config)
- ❌ Don't commit: `config/models.production.yaml` (environment-specific)
- ❌ Don't commit: Files with secrets

---

## Troubleshooting

### Configuration Not Applied

**Problem:** YAML configuration is ignored.

**Solution:** Check priority hierarchy. Environment variables override YAML.

```python
# Check what source is being used
info = resolver.get_priority_info("soft_delete", decorator_value=False)
print(info["source"])  # Shows: 'decorator', 'yaml', or 'env'
```

### Validation Errors

**Problem:** YAML fails to load with validation errors.

**Solution:** Use strict mode during development to catch errors early:

```python
loader = YAMLConfigLoader(strict=True)
try:
    config = loader.load_config("config/models.yaml")
except ValidationError as e:
    print(e)  # Shows detailed validation errors
```

### Model Not Found

**Problem:** `get_model_config` returns empty configuration.

**Solution:** Check model name (case-sensitive) and YAML structure:

```python
# Check if model exists
if not resolver.has_model_config("Article"):
    print("Article not found in YAML")

# List all available models
all_models = resolver.get_all_model_configs()
print(list(all_models.keys()))
```

---

## See Also

- [CDC.md](CDC.md) - Complete specifications
- [config/examples/models.example.yaml](../config/examples/models.example.yaml) - Full example
- [DTO_GENERATOR_USAGE.md](DTO_GENERATOR_USAGE.md) - Schema generation guide
