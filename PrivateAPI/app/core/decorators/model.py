"""
Model decorator for kifekwa framework.

This module provides the @crud_model decorator for automatic CRUD endpoint
generation and model registration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeVar

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Callable

T = TypeVar("T", bound=type)


def crud_model(  # noqa: PLR0913
    *,
    table_name: str | None = None,
    auth: AuthLevel | dict[CRUDOperation, AuthLevel] = AuthLevel.AUTHENTICATED,
    endpoints: dict[CRUDOperation, bool | EndpointConfig] | None = None,
    soft_delete: bool = True,
    admin_ui: bool = False,
    searchable_fields: list[str] | None = None,
    filterable_fields: list[str] | None = None,
    sortable_fields: list[str] | None = None,
    field_visibility: dict[str, Any] | None = None,
    validators: dict[str, list[Callable]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> Callable[[T], T]:
    """
    CRUD Decorator for automatic CRUD endpoint generation and model registration.

    This decorator configures a model class for automatic CRUD operations,
    registers it in the ModelRegistry, and applies all specified settings.

    Parameters
    ----------
    table_name : str, optional
        Database table/collection name. Defaults to lowercase class name + 's'.
    auth : AuthLevel | dict[CRUDOperation, AuthLevel], optional
        Authentication level(s). Can be a single level for all operations
        or a dict mapping operations to specific levels.
        Default: AuthLevel.AUTHENTICATED
    endpoints : dict[CRUDOperation, bool | EndpointConfig], optional
        Endpoint configuration. Can map operations to bool (enabled/disabled)
        or full EndpointConfig objects. If None, all endpoints are enabled.
    soft_delete : bool, optional
        Enable soft delete (is_active=False) instead of hard delete.
        Default: True
    admin_ui : bool, optional
        Generate admin UI for this model. Default: False
    searchable_fields : list[str], optional
        Fields that can be searched. Default: []
    filterable_fields : list[str], optional
        Fields that can be filtered. Default: []
    sortable_fields : list[str], optional
        Fields that can be sorted. Default: []
    field_visibility : dict[str, Any], optional
        Field visibility configuration. Default: None
    validators : dict[str, list[Callable]], optional
        Custom validators by field name. Default: {}
    metadata : dict[str, Any], optional
        Additional custom metadata. Default: {}

    Returns
    -------
    Callable[[T], T]
        Decorator function that returns the decorated class unchanged.

    Raises
    ------
    ValueError
        If model is already registered or configuration is invalid.

    Examples
    --------
    Simple usage with default authenticated endpoints:

    >>> @crud_model(table_name="articles")
    ... class Article(BaseFastForgeDocument):
    ...     title: str
    ...     content: str

    Custom auth levels per operation:

    >>> @crud_model(
    ...     table_name="users",
    ...     auth={
    ...         CRUDOperation.CREATE: AuthLevel.PUBLIC,
    ...         CRUDOperation.READ: AuthLevel.AUTHENTICATED,
    ...         CRUDOperation.UPDATE: AuthLevel.OWNER,
    ...         CRUDOperation.DELETE: AuthLevel.ADMIN,
    ...         CRUDOperation.LIST: AuthLevel.AUTHENTICATED,
    ...     },
    ...     soft_delete=True,
    ...     searchable_fields=["username", "email"],
    ... )
    ... class User(BaseFastForgeDocument):
    ...     username: str
    ...     email: EmailStr

    Selective endpoint enablement:

    >>> @crud_model(
    ...     table_name="logs",
    ...     endpoints={
    ...         CRUDOperation.CREATE: True,
    ...         CRUDOperation.READ: True,
    ...         CRUDOperation.LIST: True,
    ...         CRUDOperation.UPDATE: False,
    ...         CRUDOperation.DELETE: False,
    ...     },
    ... )
    ... class AuditLog(BaseFastForgeDocument):
    ...     message: str

    Advanced configuration with rate limiting:

    >>> @crud_model(
    ...     table_name="api_keys",
    ...     endpoints={
    ...         CRUDOperation.CREATE: EndpointConfig(
    ...             enabled=True,
    ...             auth_level=AuthLevel.ADMIN,
    ...             rate_limit=10,
    ...         ),
    ...         CRUDOperation.DELETE: EndpointConfig(
    ...             enabled=True,
    ...             auth_level=AuthLevel.ADMIN,
    ...             rate_limit=5,
    ...         ),
    ...     },
    ... )
    ... class ApiKey(BaseFastForgeDocument):
    ...     key: str

    Notes
    -----
    - The decorator registers the model in ModelRegistry automatically
    - If table_name is not provided, it defaults to lowercase(class_name) + 's'
    - The decorated class is returned unchanged, allowing normal inheritance
    - All configuration is stored in ModelRegistry for later endpoint generation
    """

    def decorator(cls: T) -> T:
        """Inner decorator function that processes the class."""
        # Determine table name
        final_table_name = table_name if table_name else f"{cls.__name__.lower()}s"

        # Build endpoint configurations
        endpoint_configs: dict[CRUDOperation, EndpointConfig] = {}

        # Determine which operations to configure
        operations_to_configure = (
            list(endpoints.keys())
            if endpoints
            else list(CRUDOperation)  # All operations by default
        )

        for operation in operations_to_configure:
            # Check if endpoint is explicitly disabled
            if endpoints and operation in endpoints:
                endpoint_value = endpoints[operation]
                if endpoint_value is False:
                    continue  # Skip disabled endpoints

                if isinstance(endpoint_value, EndpointConfig):
                    endpoint_configs[operation] = endpoint_value
                    continue

            # Determine auth level for this operation
            if isinstance(auth, dict):
                operation_auth = auth.get(operation, AuthLevel.AUTHENTICATED)
            else:
                operation_auth = auth

            # Create endpoint config
            endpoint_configs[operation] = EndpointConfig(
                enabled=True,
                auth_level=operation_auth,
            )

        # Check if field_visibility was set by @field_visibility decorator
        # The decorator stores it as a class attribute before @crud_model runs
        final_field_visibility = field_visibility
        if hasattr(cls, "_field_visibility_config"):
            final_field_visibility = cls._field_visibility_config

        # Check if validators were set by @validate_with_pydantic or @custom_validator
        # The decorators store them as a class attribute before @crud_model runs
        final_validators = validators or {}
        if hasattr(cls, "_validators"):
            # Merge class validators with parameter validators
            class_validators = cls._validators
            for field_name, validator_list in class_validators.items():
                if field_name in final_validators:
                    # Append to existing validators
                    final_validators[field_name].extend(validator_list)
                else:
                    # Add new validator list
                    final_validators[field_name] = list(validator_list)

        # Create model configuration
        config = ModelConfig(
            model_class=cls,
            table_name=final_table_name,
            endpoints=endpoint_configs,
            soft_delete=soft_delete,
            admin_ui=admin_ui,
            searchable_fields=searchable_fields or [],
            filterable_fields=filterable_fields or [],
            sortable_fields=sortable_fields or [],
            field_visibility=final_field_visibility,
            validators=final_validators,
            metadata=metadata or {},
        )

        # Register in ModelRegistry
        registry = ModelRegistry()
        registry.register_model(cls.__name__, config)

        # Return class unchanged
        return cls

    return decorator
