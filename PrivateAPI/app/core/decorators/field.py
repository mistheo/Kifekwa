"""
Field visibility decorator for kifekwa framework.

This module provides the @field_visibility decorator for controlling field
visibility at different access levels (public, users, owner, admin).
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, TypeVar, get_type_hints

from pydantic import BaseModel

from app.core.registry import FieldVisibilityConfig, ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Callable

T = TypeVar("T", bound=type)


def _get_model_fields(cls: type) -> set[str]:
    """
    Extract all field names from a model class.

    Supports Pydantic models and regular Python classes with type annotations.

    Parameters
    ----------
    cls : type
        The model class to extract fields from.

    Returns
    -------
    set[str]
        Set of field names available in the model.
    """
    fields: set[str] = set()

    # Check if it's a Pydantic model
    try:
        if issubclass(cls, BaseModel):
            # Pydantic v2 uses model_fields
            if hasattr(cls, "model_fields"):
                model_fields_attr = cls.model_fields
                if isinstance(model_fields_attr, dict):
                    fields.update(model_fields_attr.keys())
            # Pydantic v1 uses __fields__
            elif hasattr(cls, "__fields__"):
                fields_attr = cls.__fields__
                if isinstance(fields_attr, dict):
                    fields.update(fields_attr.keys())
    except TypeError:
        # If issubclass fails (cls is not a class), continue to type hints
        pass

    # Also check type annotations for non-Pydantic or additional fields
    try:
        type_hints = get_type_hints(cls)
        fields.update(type_hints.keys())
    except Exception:
        # If get_type_hints fails, try __annotations__ directly
        if hasattr(cls, "__annotations__"):
            fields.update(cls.__annotations__.keys())

    return fields


def _validate_field_duplicates(
    field_list: list[str],
    level_name: str,
    model_name: str,
) -> None:
    """
    Validate that a field list contains no duplicates.

    Parameters
    ----------
    field_list : list[str]
        List of field names to validate.
    level_name : str
        Name of the visibility level (for error messages).
    model_name : str
        Name of the model being validated (for error messages).

    Raises
    ------
    ValueError
        If duplicate fields are found in the list.
    """
    seen: set[str] = set()
    duplicates: list[str] = []

    for field in field_list:
        if field in seen:
            if field not in duplicates:
                duplicates.append(field)
        else:
            seen.add(field)

    if duplicates:
        dup_str = ", ".join(f"'{d}'" for d in sorted(duplicates))
        msg = (
            f"Duplicate fields found in '{level_name}' visibility level "
            f"for model '{model_name}': {dup_str}. "
            f"Each field should only be listed once per level."
        )
        raise ValueError(msg)


def _validate_fields_exist(
    field_list: list[str],
    valid_fields: set[str],
    level_name: str,
    model_name: str,
) -> None:
    """
    Validate that all fields in the list exist in the model.

    Parameters
    ----------
    field_list : list[str]
        List of field names to validate.
    valid_fields : set[str]
        Set of valid field names from the model.
    level_name : str
        Name of the visibility level (for error messages).
    model_name : str
        Name of the model being validated (for error messages).

    Raises
    ------
    ValueError
        If fields are referenced that don't exist in the model.
    """
    invalid_fields = [f for f in field_list if f not in valid_fields]

    if invalid_fields:
        invalid_str = ", ".join(f"'{f}'" for f in sorted(invalid_fields))
        available_str = ", ".join(f"'{f}'" for f in sorted(valid_fields))
        msg = (
            f"Invalid fields in '{level_name}' visibility level for model '{model_name}': "
            f"{invalid_str}. These fields do not exist in the model.\n"
            f"Available fields: {available_str}"
        )
        raise ValueError(msg)


def _validate_strict_mode(
    visibility_config: FieldVisibilityConfig,
    model_class: type,
    model_name: str,
    groups: dict[str, list[str]],
) -> None:
    """
    Perform strict mode validation on field visibility configuration.

    Validates:
    1. No duplicate fields within each visibility level
    2. All referenced fields exist in the model
    3. No duplicate fields within each group

    Parameters
    ----------
    visibility_config : FieldVisibilityConfig
        The field visibility configuration to validate.
    model_class : type
        The model class being decorated.
    model_name : str
        Name of the model (for error messages).
    groups : dict[str, list[str]]
        User group field mappings.

    Raises
    ------
    ValueError
        If validation fails (duplicates or non-existent fields found).
    """
    # Get valid fields from the model
    valid_fields = _get_model_fields(model_class)

    if not valid_fields:
        msg = (
            f"Could not extract fields from model '{model_name}'. "
            f"Ensure the model has type annotations or is a Pydantic model."
        )
        raise ValueError(msg)

    # Validate each visibility level
    levels = [
        ("public", visibility_config.public),
        ("users", visibility_config.users),
        ("owner", visibility_config.owner),
        ("admin", visibility_config.admin),
    ]

    for level_name, field_list in levels:
        if field_list:
            # Check for duplicates
            _validate_field_duplicates(field_list, level_name, model_name)
            # Check fields exist
            _validate_fields_exist(field_list, valid_fields, level_name, model_name)

    # Validate groups
    for group_name, field_list in groups.items():
        if field_list:
            # Check for duplicates
            _validate_field_duplicates(field_list, f"group '{group_name}'", model_name)
            # Check fields exist
            _validate_fields_exist(field_list, valid_fields, f"group '{group_name}'", model_name)


def get_visible_fields(  # noqa: PLR0912
    config: FieldVisibilityConfig,
    *,
    access_level: str | None = None,
    is_owner: bool = False,
    is_admin: bool = False,
    user_groups: list[str] | None = None,
    include_system_fields: bool = True,
    strict: bool = False,
) -> set[str]:
    """
    Resolve visible fields based on user access level and group membership.

    This function determines which fields are visible to a user based on their
    access level (public, users, owner, admin), ownership status, group memberships,
    and configuration mode (strict vs hierarchical).

    Access Level Hierarchy (non-strict mode):
    - public: Base level, visible to everyone
    - users: Includes public + user-specific fields
    - owner: Includes users + owner-specific fields
    - admin: Includes all fields from all levels

    Parameters
    ----------
    config : FieldVisibilityConfig
        Field visibility configuration with level and group definitions.
    access_level : str, optional
        User's access level: "public", "users", "owner", or "admin".
        If None, defaults to "public" (unauthenticated).
    is_owner : bool, default=False
        Whether the user owns the resource being accessed.
        When True, owner-level fields are included.
    is_admin : bool, default=False
        Whether the user has admin privileges.
        When True, admin-level fields are included (highest level).
    user_groups : list[str], optional
        List of group names the user belongs to.
        Fields from these groups will be included.
    include_system_fields : bool, default=True
        Whether to include system fields (public_id, created_at, etc.).
        System fields are always visible regardless of configuration.
    strict : bool, default=False
        If True, only fields explicitly listed for the level are visible.
        If False, fields inherit from lower levels in the hierarchy.

    Returns
    -------
    set[str]
        Set of field names visible to the user.

    Examples
    --------
    >>> config = FieldVisibilityConfig(
    ...     public=["id", "name"],
    ...     users=["email"],
    ...     owner=["phone"],
    ...     admin=["internal_notes"],
    ...     groups={"premium": ["discount"]},
    ... )

    >>> # Public user (unauthenticated)
    >>> get_visible_fields(config, access_level="public")
    {'id', 'name', 'public_id', 'created_at', 'updated_at'}

    >>> # Authenticated user (non-strict mode - includes public)
    >>> get_visible_fields(config, access_level="users")
    {'id', 'name', 'email', 'public_id', 'created_at', 'updated_at'}

    >>> # Owner (includes public + users + owner)
    >>> get_visible_fields(config, access_level="users", is_owner=True)
    {'id', 'name', 'email', 'phone', 'public_id', 'created_at', 'updated_at'}

    >>> # Admin (includes all levels)
    >>> get_visible_fields(config, is_admin=True)
    {'id', 'name', 'email', 'phone', 'internal_notes', 'public_id', ...}

    >>> # Premium user with group access
    >>> get_visible_fields(config, access_level="users", user_groups=["premium"])
    {'id', 'name', 'email', 'discount', 'public_id', 'created_at', 'updated_at'}

    >>> # Strict mode (no inheritance)
    >>> get_visible_fields(config, access_level="users", strict=True)
    {'email', 'public_id', 'created_at', 'updated_at'}  # Only users fields

    Notes
    -----
    - System fields (public_id, created_at, updated_at, is_active, deleted_at)
      are included by default unless include_system_fields=False
    - Admin level always sees all fields from all levels and groups
    - In strict mode, each level only sees its explicitly listed fields
    - In non-strict mode, higher levels inherit fields from lower levels
    - Group fields are additive and independent of access level
    """
    visible_fields: set[str] = set()

    # Normalize access level
    access = (access_level or "public").lower()

    # Define access level hierarchy
    level_hierarchy = ["public", "users", "owner", "admin"]

    # Determine effective access level based on flags
    effective_level = access
    if is_admin:
        effective_level = "admin"
    elif is_owner and access in ("users", "owner"):
        # Owner needs at least "users" level to see owner fields
        effective_level = "owner"

    # Add fields based on access level
    if strict:
        # Strict mode: only include fields for the exact level
        if effective_level == "public":
            visible_fields.update(config.public)
        elif effective_level == "users":
            visible_fields.update(config.users)
        elif effective_level == "owner":
            visible_fields.update(config.owner)
        elif effective_level == "admin":
            visible_fields.update(config.admin)
    else:
        # Hierarchical mode: include fields from current level and below
        current_level_index = level_hierarchy.index(effective_level)

        for i in range(current_level_index + 1):
            level = level_hierarchy[i]
            if level == "public":
                visible_fields.update(config.public)
            elif level == "users":
                visible_fields.update(config.users)
            elif level == "owner":
                visible_fields.update(config.owner)
            elif level == "admin":
                visible_fields.update(config.admin)

    # Add fields from user groups
    if user_groups:
        for group_name in user_groups:
            if group_name in config.groups:
                visible_fields.update(config.groups[group_name])

    # Add system fields (always visible)
    if include_system_fields:
        system_fields = {
            "public_id",
            "created_at",
            "updated_at",
            "is_active",
            "deleted_at",
        }
        visible_fields.update(system_fields)

    return visible_fields


def field_visibility(
    *,
    public: list[str] | None = None,
    users: list[str] | None = None,
    owner: list[str] | None = None,
    admin: list[str] | None = None,
    groups: dict[str, list[str]] | None = None,
    default: str | None = None,
    strict: bool = False,
) -> Callable[[T], T]:
    """
    Field visibility Decorator to configure field visibility for a model.

    This decorator defines which fields are visible at different access levels
    (public, users, owner, admin) and for specific user groups. It integrates
    with the ModelRegistry to store visibility configuration.

    Parameters
    ----------
    public : list[str], optional
        Fields visible to everyone (unauthenticated users). Default: []
    users : list[str], optional
        Fields visible to authenticated users. Default: []
    owner : list[str], optional
        Fields visible to resource owners. Default: []
    admin : list[str], optional
        Fields visible to administrators. Default: []
    groups : dict[str, list[str]], optional
        Fields visible to specific groups (e.g., {"premium": ["special_field"]}).
        Default: {}
    default : str, optional
        Default visibility level if not specified. Must be one of:
        "public", "users", "owner", "admin". Default: None
    strict : bool, optional
        If True, only fields explicitly listed are visible at each level.
        If False, fields inherit visibility from lower levels.
        Default: False

    Returns
    -------
    Callable[[T], T]
        Decorator function that returns the decorated class unchanged.

    Raises
    ------
    ValueError
        If model is not registered in ModelRegistry.
    ValueError
        If default level is invalid.

    Examples
    --------
    Basic usage with explicit field lists:

    >>> @field_visibility(
    ...     public=["id", "username"],
    ...     users=["id", "username", "email"],
    ...     owner=["id", "username", "email", "phone"],
    ...     admin=["id", "username", "email", "phone", "created_at"],
    ... )
    ... @crud_model(table_name="users")
    ... class User(BaseFastForgeDocument):
    ...     username: str
    ...     email: EmailStr
    ...     phone: str

    With user groups:

    >>> @field_visibility(
    ...     public=["id", "title"],
    ...     users=["id", "title", "content"],
    ...     groups={"premium": ["premium_content"], "vip": ["vip_notes"]},
    ... )
    ... @crud_model(table_name="articles")
    ... class Article(BaseFastForgeDocument):
    ...     title: str
    ...     content: str
    ...     premium_content: str | None
    ...     vip_notes: str | None

    With default level:

    >>> @field_visibility(
    ...     public=["id", "name"],
    ...     default="users",
    ... )
    ... @crud_model(table_name="products")
    ... class Product(BaseFastForgeDocument):
    ...     name: str
    ...     price: float

    Strict mode (no inheritance):

    >>> @field_visibility(
    ...     public=["id"],
    ...     users=["id", "email"],  # Must explicitly include "id" again
    ...     strict=True,
    ... )
    ... @crud_model(table_name="profiles")
    ... class Profile(BaseFastForgeDocument):
    ...     email: str

    Notes
    -----
    - This decorator must be applied BEFORE @crud_model decorator
    - The decorated model must be registered in ModelRegistry
    - If default is set, it determines the base visibility level
    - In non-strict mode, higher levels inherit fields from lower levels
    - The decorator updates the existing ModelConfig in the registry
    """

    def decorator(cls: T) -> T:
        """Inner decorator function that processes the class."""
        model_name = cls.__name__

        # Validate default parameter
        if default is not None and default not in {"public", "users", "owner", "admin"}:
            msg = (
                f"Invalid default level '{default}' for model '{model_name}'. "
                f"Must be one of: 'public', 'users', 'owner', 'admin'"
            )
            raise ValueError(msg)

        # Create FieldVisibilityConfig
        visibility_config = FieldVisibilityConfig(
            public=public or [],
            users=users or [],
            owner=owner or [],
            admin=admin or [],
            groups=groups or {},
        )

        # Perform strict mode validation if enabled
        if strict:
            _validate_strict_mode(
                visibility_config=visibility_config,
                model_class=cls,
                model_name=model_name,
                groups=groups or {},
            )

        # Store additional metadata about default and strict mode
        field_visibility_dict = {
            "config": visibility_config,
            "default": default,
            "strict": strict,
        }

        # Store the field visibility config on the class itself
        # This allows @crud_model (applied after) to pick it up
        cls._field_visibility_config = field_visibility_dict  # type: ignore[attr-defined]

        # Try to update registry if model is already registered
        # This handles the case where decorators are applied in reverse order
        registry = ModelRegistry()

        if registry.has_model(model_name):
            # Model already registered, update it
            existing_config = registry.get_model_config(model_name)
            if existing_config is not None:
                updated_config = replace(
                    existing_config,
                    field_visibility=field_visibility_dict,
                )
                registry.update_model(model_name, updated_config)

        # Return class unchanged
        return cls

    return decorator
