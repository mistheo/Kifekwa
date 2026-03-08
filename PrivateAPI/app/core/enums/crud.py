"""
CRUD operation enumerations for kifekwa framework.

This module contains enums for CRUD operations and related functionality.
"""

from __future__ import annotations

from enum import Enum


class CRUDOperation(Enum):
    """
    CRUD operation types.

    Defines the standard database operations available in kifekwa.
    Each operation corresponds to HTTP methods and database actions.

    Attributes
    ----------
    CREATE : str
        Create/POST operation - adds new resource to database.
        HTTP: POST /api/{model}
    READ : str
        Read/GET operation - retrieves single resource by ID.
        HTTP: GET /api/{model}/{id}
    UPDATE : str
        Update/PUT/PATCH operation - modifies existing resource.
        HTTP: PUT/PATCH /api/{model}/{id}
    DELETE : str
        Delete operation - removes resource from database.
        HTTP: DELETE /api/{model}/{id}
        May perform soft delete if configured.
    LIST : str
        List/GET collection operation - retrieves multiple resources.
        HTTP: GET /api/{model}
        Supports pagination, filtering, and sorting.

    Examples
    --------
    >>> operation = CRUDOperation.CREATE
    >>> operation.value
    'create'
    >>> CRUDOperation.READ == CRUDOperation.READ
    True
    >>> list(CRUDOperation)
    [<CRUDOperation.CREATE: 'create'>, <CRUDOperation.READ: 'read'>, ...]

    Notes
    -----
    - CREATE and LIST are collection-level operations
    - READ, UPDATE, DELETE are item-level operations
    - All operations can be independently enabled/disabled per model
    """

    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LIST = "list"

    def __str__(self) -> str:
        """Return string representation of the operation."""
        return self.value

    def __repr__(self) -> str:
        """Return detailed representation of the operation."""
        return f"<CRUDOperation.{self.name}: '{self.value}'>"

    @property
    def http_method(self) -> str:
        """
        Get the primary HTTP method for this operation.

        Returns
        -------
        str
            The HTTP method name (GET, POST, PUT, PATCH, DELETE).

        Examples
        --------
        >>> CRUDOperation.CREATE.http_method
        'POST'
        >>> CRUDOperation.READ.http_method
        'GET'
        >>> CRUDOperation.UPDATE.http_method
        'PUT'
        """
        method_map = {
            CRUDOperation.CREATE: "POST",
            CRUDOperation.READ: "GET",
            CRUDOperation.UPDATE: "PUT",
            CRUDOperation.DELETE: "DELETE",
            CRUDOperation.LIST: "GET",
        }
        return method_map[self]

    @property
    def is_collection_operation(self) -> bool:
        """
        Check if this is a collection-level operation.

        Collection operations work on multiple resources,
        while item operations work on a single resource.

        Returns
        -------
        bool
            True for CREATE and LIST, False for READ, UPDATE, DELETE.

        Examples
        --------
        >>> CRUDOperation.LIST.is_collection_operation
        True
        >>> CRUDOperation.READ.is_collection_operation
        False
        """
        return self in (CRUDOperation.CREATE, CRUDOperation.LIST)

    @property
    def is_item_operation(self) -> bool:
        """
        Check if this is an item-level operation.

        Item operations require a resource ID and work on
        a single resource instance.

        Returns
        -------
        bool
            True for READ, UPDATE, DELETE, False for CREATE and LIST.

        Examples
        --------
        >>> CRUDOperation.READ.is_item_operation
        True
        >>> CRUDOperation.CREATE.is_item_operation
        False
        """
        return self in (CRUDOperation.READ, CRUDOperation.UPDATE, CRUDOperation.DELETE)

    @classmethod
    def from_http_method(cls, method: str, is_collection: bool = False) -> CRUDOperation | None:
        """
        Get CRUD operation from HTTP method and endpoint type.

        Parameters
        ----------
        method : str
            HTTP method (GET, POST, PUT, PATCH, DELETE).
        is_collection : bool, optional
            Whether this is a collection endpoint (default: False).

        Returns
        -------
        CRUDOperation | None
            The corresponding CRUD operation, or None if invalid.

        Examples
        --------
        >>> CRUDOperation.from_http_method("POST", is_collection=True)
        <CRUDOperation.CREATE: 'create'>
        >>> CRUDOperation.from_http_method("GET", is_collection=False)
        <CRUDOperation.READ: 'read'>
        >>> CRUDOperation.from_http_method("GET", is_collection=True)
        <CRUDOperation.LIST: 'list'>
        """
        method = method.upper()

        if method == "POST" and is_collection:
            return cls.CREATE
        if method == "GET" and is_collection:
            return cls.LIST
        if method == "GET" and not is_collection:
            return cls.READ
        if method in ("PUT", "PATCH") and not is_collection:
            return cls.UPDATE
        if method == "DELETE" and not is_collection:
            return cls.DELETE

        return None
