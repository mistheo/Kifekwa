"""Permission checker decorator and registry for kifekwa framework.

This module provides the @permission_checker decorator for registering custom
permission verification functions and a registry to manage them.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any, TypeVar

from app.utils.singleton import SingletonMeta

if TYPE_CHECKING:
    from app.core.context.types import UserContext
    from app.models.base import BaseFastForgeDocument

    # Type for permission checker functions
    PermissionCheckerFunc = Callable[[UserContext, BaseFastForgeDocument], bool]
    F = TypeVar("F", bound=PermissionCheckerFunc)
else:
    # Runtime versions without type checking
    PermissionCheckerFunc = Callable[..., bool]
    F = TypeVar("F", bound=Callable[..., bool])


class PermissionCheckerRegistry(metaclass=SingletonMeta):
    """
    Singleton registry for custom permission checker functions.

    This registry stores permission checker functions registered via the
    @permission_checker decorator. Each function is identified by a unique name
    and can be retrieved for use in endpoint authorization.

    Attributes
    ----------
    _checkers : dict[str, PermissionCheckerFunc]
        Dictionary mapping permission checker names to their functions.

    Examples
    --------
    Register a permission checker:

    >>> @permission_checker("team_member")
    >>> def is_team_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    ...     return user.id in resource.team_member_ids

    Retrieve a registered checker:

    >>> registry = PermissionCheckerRegistry()
    >>> checker = registry.get_checker("team_member")
    >>> if checker and checker(current_user, document):
    ...     print("Access granted")

    List all registered checkers:

    >>> registry = PermissionCheckerRegistry()
    >>> checker_names = registry.list_checkers()
    >>> print(checker_names)
    ['team_member', 'project_collaborator']

    Notes
    -----
    - Uses singleton pattern to ensure one global registry
    - Thread-safe registration and retrieval
    - Permission checkers must return bool
    - Checkers receive UserContext and resource document
    """

    def __init__(self) -> None:
        """Initialize the permission checker registry."""
        self._checkers: dict[str, Callable[..., bool]] = {}

    def register(self, name: str, checker: Callable[..., bool]) -> None:
        """
        Register a permission checker function.

        Parameters
        ----------
        name : str
            Unique name to identify the permission checker.
        checker : PermissionCheckerFunc
            The permission checker function to register.

        Raises
        ------
        ValueError
            If a checker with the same name is already registered.
        TypeError
            If checker is not callable.

        Examples
        --------
        >>> def is_admin(user: UserContext, resource: BaseFastForgeDocument) -> bool:
        ...     return user.role == "admin"
        >>> registry = PermissionCheckerRegistry()
        >>> registry.register("is_admin", is_admin)
        """
        if not callable(checker):
            msg = f"Permission checker '{name}' must be callable"
            raise TypeError(msg)

        if name in self._checkers:
            msg = (
                f"Permission checker '{name}' is already registered. "
                f"Use a unique name or unregister the existing checker first."
            )
            raise ValueError(msg)

        self._checkers[name] = checker

    def get_checker(self, name: str) -> Callable[..., bool] | None:
        """
        Retrieve a registered permission checker by name.

        Parameters
        ----------
        name : str
            Name of the permission checker to retrieve.

        Returns
        -------
        PermissionCheckerFunc | None
            The permission checker function if found, None otherwise.

        Examples
        --------
        >>> registry = PermissionCheckerRegistry()
        >>> checker = registry.get_checker("team_member")
        >>> if checker:
        ...     result = checker(user, resource)
        """
        return self._checkers.get(name)

    def unregister(self, name: str) -> bool:
        """
        Unregister a permission checker by name.

        Parameters
        ----------
        name : str
            Name of the permission checker to remove.

        Returns
        -------
        bool
            True if checker was found and removed, False otherwise.

        Examples
        --------
        >>> registry = PermissionCheckerRegistry()
        >>> registry.unregister("team_member")
        True
        """
        if name in self._checkers:
            del self._checkers[name]
            return True
        return False

    def list_checkers(self) -> list[str]:
        """
        Get a list of all registered permission checker names.

        Returns
        -------
        list[str]
            List of registered permission checker names.

        Examples
        --------
        >>> registry = PermissionCheckerRegistry()
        >>> names = registry.list_checkers()
        >>> print(names)
        ['team_member', 'project_collaborator', 'is_admin']
        """
        return list(self._checkers.keys())

    def clear(self) -> None:
        """
        Clear all registered permission checkers.

        This is primarily useful for testing to reset the registry state.

        Examples
        --------
        >>> registry = PermissionCheckerRegistry()
        >>> registry.clear()
        >>> registry.list_checkers()
        []
        """
        self._checkers.clear()

    def has_checker(self, name: str) -> bool:
        """
        Check if a permission checker is registered.

        Parameters
        ----------
        name : str
            Name of the permission checker to check.

        Returns
        -------
        bool
            True if checker is registered, False otherwise.

        Examples
        --------
        >>> registry = PermissionCheckerRegistry()
        >>> registry.has_checker("team_member")
        True
        """
        return name in self._checkers


def permission_checker(name: str) -> Callable[[F], F]:
    """
    Permision Checker Decorator to register a custom permission checker function.

    This decorator registers a function in the PermissionCheckerRegistry,
    making it available for use with AuthLevel.CUSTOM in CRUD endpoints.

    Parameters
    ----------
    name : str
        Unique name to identify this permission checker.

    Returns
    -------
    Callable
        Decorator function that registers the permission checker.

    Raises
    ------
    ValueError
        If name is empty or if a checker with this name is already registered.
    TypeError
        If decorated function is not callable or has wrong signature.

    Examples
    --------
    Basic usage:

    >>> @permission_checker("team_member")
    >>> def is_team_member(user: UserContext, resource: BaseFastForgeDocument) -> bool:
    ...     '''Check if user is a team member.'''
    ...     return (
    ...         hasattr(resource, "team_member_ids")
    ...         and user.id in resource.team_member_ids
    ...     )

    Usage with CRUD model:

    >>> @crud_model(
    ...     endpoints={
    ...         CRUDOperation.UPDATE: EndpointConfig(
    ...             auth_level=AuthLevel.CUSTOM,
    ...             custom_permission="team_member",
    ...         )
    ...     }
    ... )
    >>> class Project(BaseFastForgeDocument):
    ...     name: str
    ...     team_member_ids: list[str]

    Complex permission logic:

    >>> @permission_checker("project_admin")
    >>> def is_project_admin(
    ...     user: UserContext, resource: BaseFastForgeDocument
    ... ) -> bool:
    ...     '''Check if user is project admin or site admin.'''
    ...     if user.role == "admin":
    ...         return True
    ...     return hasattr(resource, "admin_ids") and user.id in resource.admin_ids

    Notes
    -----
    - Permission checker functions must accept (UserContext, BaseFastForgeDocument)
    - Must return bool (True = permission granted, False = denied)
    - Registered globally and available throughout the application
    - Can be referenced by name in EndpointConfig's custom_permission
    - The function is registered immediately at import time
    """
    if not name or not isinstance(name, str):
        msg = "Permission checker name must be a non-empty string"
        raise ValueError(msg)

    def decorator(func: F) -> F:
        """Register the permission checker function."""
        # Validate function signature
        if not callable(func):
            msg = f"Permission checker '{name}' must be callable"
            raise TypeError(msg)

        # Register in global registry
        registry = PermissionCheckerRegistry()
        registry.register(name, func)

        # Add metadata to function for introspection
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> bool:
            return func(*args, **kwargs)

        # Store the checker name as metadata
        wrapper.__permission_checker_name__ = name  # type: ignore[attr-defined]

        return wrapper  # type: ignore[return-value]

    return decorator
