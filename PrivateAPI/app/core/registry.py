"""
Model Registry for kifekwa framework.

This module provides a centralized registry for storing and retrieving
model configurations. It uses the Singleton pattern to ensure a single
registry instance across the application.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from app.core.enums.auth import AuthLevel
from app.utils.singleton import SingletonMeta

if TYPE_CHECKING:
    from collections.abc import Callable

    from app.core.enums.crud import CRUDOperation


@dataclass(frozen=True)
class EndpointConfig:
    """
    Configuration for a single CRUD endpoint.

    Attributes
    ----------
    enabled : bool
        Whether the endpoint is enabled.
    auth_level : AuthLevel
        Authentication level required for this endpoint.
    custom_permission : Callable | None
        Custom permission checker function (only for AuthLevel.CUSTOM).
    rate_limit : int | None
        Rate limit for this endpoint (requests per minute).
    """

    enabled: bool = True
    auth_level: AuthLevel = AuthLevel.AUTHENTICATED
    custom_permission: Callable | None = None
    rate_limit: int | None = None


@dataclass(frozen=True)
class FieldVisibilityConfig:
    """
    Configuration for field visibility based on access levels and groups.

    This dataclass defines which fields are visible at different access levels
    (public, users, owner, admin) and for specific user groups. It provides
    methods to retrieve visible fields for a given level and list all fields
    that have visibility rules.

    Attributes
    ----------
    public : list[str]
        Fields visible to everyone (unauthenticated users).
    users : list[str]
        Fields visible to authenticated users.
    owner : list[str]
        Fields visible to resource owners.
    admin : list[str]
        Fields visible to administrators.
    groups : dict[str, list[str]]
        Fields visible to specific groups (e.g., {"premium": ["special_field"]}).

    Examples
    --------
    >>> config = FieldVisibilityConfig(
    ...     public=["id", "name"],
    ...     users=["id", "name", "email"],
    ...     owner=["id", "name", "email", "phone"],
    ...     admin=["id", "name", "email", "phone", "created_at"],
    ...     groups={"vip": ["vip_discount"]},
    ... )
    >>> config.get_fields_for_level("public")
    ['id', 'name']
    >>> config.get_all_listed_fields()
    ['id', 'name', 'email', 'phone', 'created_at', 'vip_discount']
    """

    public: list[str] = field(default_factory=list)
    users: list[str] = field(default_factory=list)
    owner: list[str] = field(default_factory=list)
    admin: list[str] = field(default_factory=list)
    groups: dict[str, list[str]] = field(default_factory=dict)

    def get_fields_for_level(self, level: str) -> list[str]:
        """
        Get the list of visible fields for a specific access level.

        Parameters
        ----------
        level : str
            The access level ("public", "users", "owner", "admin").

        Returns
        -------
        list[str]
            List of field names visible at this level.
            Returns empty list if level is unknown.

        Examples
        --------
        >>> config = FieldVisibilityConfig(
        ...     public=["id", "name"], users=["id", "name", "email"]
        ... )
        >>> config.get_fields_for_level("public")
        ['id', 'name']
        >>> config.get_fields_for_level("users")
        ['id', 'name', 'email']
        >>> config.get_fields_for_level("unknown")
        []
        """
        level_map = {
            "public": self.public,
            "users": self.users,
            "owner": self.owner,
            "admin": self.admin,
        }
        return level_map.get(level, [])

    def get_all_listed_fields(self) -> list[str]:
        """
        Get all unique fields mentioned in any visibility configuration.

        This method collects all field names from all access levels (public,
        users, owner, admin) and groups, removes duplicates, and returns them
        as a sorted list.

        Returns
        -------
        list[str]
            Sorted list of all unique field names with visibility rules.

        Examples
        --------
        >>> config = FieldVisibilityConfig(
        ...     public=["id", "name"],
        ...     users=["id", "name", "email"],
        ...     owner=["id", "name", "email", "phone"],
        ...     groups={"vip": ["discount", "id"]},
        ... )
        >>> config.get_all_listed_fields()
        ['discount', 'email', 'id', 'name', 'phone']
        """
        all_fields: set[str] = set()

        # Add fields from all access levels
        all_fields.update(self.public)
        all_fields.update(self.users)
        all_fields.update(self.owner)
        all_fields.update(self.admin)

        # Add fields from all groups
        for group_fields in self.groups.values():
            all_fields.update(group_fields)

        return sorted(all_fields)


@dataclass(frozen=True)
class ModelConfig:
    """
    Complete configuration for a model registered in kifekwa.

    This dataclass stores all configuration options for a model, including
    table name, CRUD endpoints settings, authentication levels, soft delete,
    and other behavior flags.

    Attributes
    ----------
    model_class : type
        The model class being configured.
    table_name : str
        Database table/collection name.
    endpoints : dict[CRUDOperation, EndpointConfig]
        Configuration for each CRUD endpoint.
    soft_delete : bool
        Whether to use soft delete (is_active=False) instead of hard delete.
    admin_ui : bool
        Whether to generate admin UI for this model.
    searchable_fields : list[str]
        List of fields that can be searched.
    filterable_fields : list[str]
        List of fields that can be filtered.
    sortable_fields : list[str]
        List of fields that can be sorted.
    field_visibility : dict[str, Any] | None
        Field visibility configuration (set by @field_visibility decorator).
    validators : dict[str, list[Callable]]
        Custom validators by field name.
    metadata : dict[str, Any]
        Additional custom metadata.

    Examples
    --------
    >>> from app.models.user import User
    >>> config = ModelConfig(
    ...     model_class=User,
    ...     table_name="users",
    ...     endpoints={
    ...         CRUDOperation.CREATE: EndpointConfig(
    ...             enabled=True, auth_level=AuthLevel.PUBLIC
    ...         ),
    ...         CRUDOperation.READ: EndpointConfig(
    ...             enabled=True, auth_level=AuthLevel.AUTHENTICATED
    ...         ),
    ...     },
    ...     soft_delete=True,
    ... )
    """

    model_class: type
    table_name: str
    endpoints: dict[CRUDOperation, EndpointConfig] = field(default_factory=dict)
    soft_delete: bool = True
    admin_ui: bool = False
    searchable_fields: list[str] = field(default_factory=list)
    filterable_fields: list[str] = field(default_factory=list)
    sortable_fields: list[str] = field(default_factory=list)
    field_visibility: dict[str, Any] | None = None
    validators: dict[str, list[Callable]] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def is_endpoint_enabled(self, operation: CRUDOperation) -> bool:
        """
        Check if a specific CRUD operation is enabled.

        Parameters
        ----------
        operation : CRUDOperation
            The operation to check.

        Returns
        -------
        bool
            True if the endpoint is enabled, False otherwise.

        Examples
        --------
        >>> config.is_endpoint_enabled(CRUDOperation.CREATE)
        True
        >>> config.is_endpoint_enabled(CRUDOperation.DELETE)
        False
        """
        return operation in self.endpoints and self.endpoints[operation].enabled

    def get_endpoint_config(self, operation: CRUDOperation) -> EndpointConfig | None:
        """
        Get configuration for a specific CRUD operation.

        Parameters
        ----------
        operation : CRUDOperation
            The operation to get configuration for.

        Returns
        -------
        EndpointConfig | None
            The endpoint configuration, or None if not configured.

        Examples
        --------
        >>> config = config.get_endpoint_config(CRUDOperation.READ)
        >>> config.auth_level
        <AuthLevel.AUTHENTICATED: 'authenticated'>
        """
        return self.endpoints.get(operation)

    def get_auth_level(self, operation: CRUDOperation) -> AuthLevel | None:
        """
        Get authentication level required for a specific operation.

        Parameters
        ----------
        operation : CRUDOperation
            The operation to get auth level for.

        Returns
        -------
        AuthLevel | None
            The authentication level, or None if operation not configured.

        Examples
        --------
        >>> config.get_auth_level(CRUDOperation.CREATE)
        <AuthLevel.PUBLIC: 'public'>
        """
        endpoint_config = self.get_endpoint_config(operation)
        return endpoint_config.auth_level if endpoint_config else None


class ModelRegistry(metaclass=SingletonMeta):
    """
    Singleton registry for storing model configurations.

    This class provides a centralized storage for all model configurations
    in the kifekwa application. It uses the Singleton pattern to ensure
    only one registry exists.

    Attributes
    ----------
    _models : dict[str, ModelConfig]
        Dictionary mapping model names to their configurations.
    _model_classes : dict[type, str]
        Dictionary mapping model classes to their names (for reverse lookup).

    Examples
    --------
    >>> from app.models.user import User
    >>> registry = ModelRegistry()
    >>> config = ModelConfig(model_class=User, table_name="users")
    >>> registry.register_model("User", config)
    >>> retrieved = registry.get_model_config("User")
    >>> retrieved.table_name
    'users'
    """

    def __init__(self) -> None:
        """Initialize the ModelRegistry with empty storage."""
        self._models: dict[str, ModelConfig] = {}
        self._model_classes: dict[type, str] = {}

    def register_model(self, model_name: str, config: ModelConfig) -> None:
        """
        Register a model configuration in the registry.

        Parameters
        ----------
        model_name : str
            Name of the model (typically the class name).
        config : ModelConfig
            Configuration for the model.

        Raises
        ------
        ValueError
            If model_name is empty or if model is already registered.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> config = ModelConfig(model_class=User, table_name="users")
        >>> registry.register_model("User", config)
        >>> registry.has_model("User")
        True
        """
        if not model_name:
            msg = "Model name cannot be empty"
            raise ValueError(msg)

        if model_name in self._models:
            msg = (
                f"Model '{model_name}' is already registered. "
                f"Use update_model() to modify existing configuration."
            )
            raise ValueError(msg)

        self._models[model_name] = config
        self._model_classes[config.model_class] = model_name

    def get_model_config(self, model_name: str) -> ModelConfig | None:
        """
        Retrieve a model configuration from the registry.

        Parameters
        ----------
        model_name : str
            Name of the model to retrieve.

        Returns
        -------
        ModelConfig | None
            The model configuration, or None if not found.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> config = registry.get_model_config("User")
        >>> if config:
        ...     print(config.table_name)
        users
        """
        return self._models.get(model_name)

    def get_model_config_by_class(self, model_class: type) -> ModelConfig | None:
        """
        Retrieve a model configuration by its class.

        Parameters
        ----------
        model_class : type
            The model class to look up.

        Returns
        -------
        ModelConfig | None
            The model configuration, or None if not found.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> config = registry.get_model_config_by_class(User)
        >>> if config:
        ...     print(config.table_name)
        users
        """
        model_name = self._model_classes.get(model_class)
        return self._models.get(model_name) if model_name else None

    def has_model(self, model_name: str) -> bool:
        """
        Check if a model is registered.

        Parameters
        ----------
        model_name : str
            Name of the model to check.

        Returns
        -------
        bool
            True if the model is registered, False otherwise.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.has_model("User")
        False
        >>> registry.register_model("User", config)
        >>> registry.has_model("User")
        True
        """
        return model_name in self._models

    def has_model_class(self, model_class: type) -> bool:
        """
        Check if a model class is registered.

        Parameters
        ----------
        model_class : type
            The model class to check.

        Returns
        -------
        bool
            True if the model class is registered, False otherwise.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.has_model_class(User)
        False
        """
        return model_class in self._model_classes

    def update_model(self, model_name: str, config: ModelConfig) -> None:
        """
        Update an existing model configuration.

        Parameters
        ----------
        model_name : str
            Name of the model to update.
        config : ModelConfig
            New configuration for the model.

        Raises
        ------
        KeyError
            If the model is not registered.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.register_model("User", old_config)
        >>> registry.update_model("User", new_config)
        """
        if model_name not in self._models:
            msg = (
                f"Model '{model_name}' is not registered. "
                f"Use register_model() to add a new model."
            )
            raise KeyError(msg)

        # Update class mapping if model class changed
        old_config = self._models[model_name]
        if old_config.model_class != config.model_class:
            del self._model_classes[old_config.model_class]
            self._model_classes[config.model_class] = model_name

        self._models[model_name] = config

    def unregister_model(self, model_name: str) -> None:
        """
        Remove a model from the registry.

        Parameters
        ----------
        model_name : str
            Name of the model to remove.

        Raises
        ------
        KeyError
            If the model is not registered.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.register_model("User", config)
        >>> registry.unregister_model("User")
        >>> registry.has_model("User")
        False
        """
        if model_name not in self._models:
            msg = f"Model '{model_name}' is not registered"
            raise KeyError(msg)

        config = self._models[model_name]
        del self._model_classes[config.model_class]
        del self._models[model_name]

    def get_all_models(self) -> list[str]:
        """
        Get list of all registered model names.

        Returns
        -------
        list[str]
            List of registered model names.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.get_all_models()
        ['User', 'Article', 'Comment']
        """
        return list(self._models.keys())

    def get_all_configs(self) -> dict[str, ModelConfig]:
        """
        Get all registered model configurations.

        Returns
        -------
        dict[str, ModelConfig]
            Dictionary mapping model names to their configurations.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> configs = registry.get_all_configs()
        >>> for name, config in configs.items():
        ...     print(f"{name}: {config.table_name}")
        User: users
        Article: articles
        """
        return self._models.copy()

    def clear(self) -> None:
        """
        Clear all registered models from the registry.

        Useful for testing or when you need to reset the registry.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> registry.clear()
        >>> registry.get_all_models()
        []
        """
        self._models.clear()
        self._model_classes.clear()

    def __len__(self) -> int:
        """
        Get the number of registered models.

        Returns
        -------
        int
            Number of registered models.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> len(registry)
        3
        """
        return len(self._models)

    def __contains__(self, model_name: str) -> bool:
        """
        Check if a model is registered using 'in' operator.

        Parameters
        ----------
        model_name : str
            Name of the model to check.

        Returns
        -------
        bool
            True if the model is registered, False otherwise.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> "User" in registry
        True
        """
        return model_name in self._models

    def __repr__(self) -> str:
        """
        Get string representation of the registry.

        Returns
        -------
        str
            String representation showing number of registered models.

        Examples
        --------
        >>> registry = ModelRegistry()
        >>> repr(registry)
        'ModelRegistry(models=3)'
        """
        return f"ModelRegistry(models={len(self._models)})"
