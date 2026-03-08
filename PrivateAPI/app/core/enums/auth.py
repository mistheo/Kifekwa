"""
Authentication-related enumerations for kifekwa framework.

This module contains enums for authentication levels and user roles.
"""

from __future__ import annotations

from enum import Enum


class AuthLevel(Enum):
    """
    Authentication levels for CRUD operations.

    Defines the security levels required to access different endpoints
    and operations in the kifekwa framework.

    Attributes
    ----------
    PUBLIC : str
        No authentication required - anyone can access.
        Use for publicly accessible data like blog posts, product listings.
    AUTHENTICATED : str
        User must be authenticated (logged in).
        Use for user-specific data or restricted content.
    OWNER : str
        User must be the owner of the resource.
        Use for personal data that only the owner should modify.
    ADMIN : str
        User must have admin role.
        Use for administrative operations and sensitive actions.
    CUSTOM : str
        Custom permission checker function.
        Use for complex permission logic (team members, group roles, etc.).

    Examples
    --------
    >>> auth_level = AuthLevel.AUTHENTICATED
    >>> auth_level.value
    'authenticated'
    >>> AuthLevel.PUBLIC == AuthLevel.PUBLIC
    True
    >>> AuthLevel.OWNER.name
    'OWNER'
    """

    PUBLIC = "public"
    AUTHENTICATED = "authenticated"
    OWNER = "owner"
    ADMIN = "admin"
    CUSTOM = "custom"

    def __str__(self) -> str:
        """Return string representation of the auth level."""
        return self.value

    def __repr__(self) -> str:
        """Return detailed representation of the auth level."""
        return f"<AuthLevel.{self.name}: '{self.value}'>"


class UserRole(Enum):
    """
    User role hierarchy for role-based access control.

    Defines the standard user roles with hierarchical permissions.
    Higher roles inherit all permissions from lower roles.

    Attributes
    ----------
    USER : str
        Standard user role with basic permissions.
        Can access public and authenticated endpoints.
    ADMIN : str
        Administrator role with elevated permissions.
        Can access admin-level endpoints and manage users.
    SUPER_ADMIN : str
        Super administrator with full system access.
        Can access all endpoints and perform any operation.

    Examples
    --------
    >>> role = UserRole.ADMIN
    >>> role.value
    'admin'
    >>> UserRole.USER < UserRole.ADMIN
    True
    >>> UserRole.SUPER_ADMIN.level
    100

    Notes
    -----
    - Roles are hierarchical: SUPER_ADMIN > ADMIN > USER
    - Higher roles inherit permissions from lower roles
    - Custom roles can be added by extending this enum
    """

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"

    def __str__(self) -> str:
        """Return string representation of the role."""
        return self.value

    def __repr__(self) -> str:
        """Return detailed representation of the role."""
        return f"<UserRole.{self.name}: '{self.value}'>"

    @property
    def level(self) -> int:
        """
        Get the numeric level of this role for hierarchy comparison.

        Returns
        -------
        int
            Numeric level (0=USER, 50=ADMIN, 100=SUPER_ADMIN).

        Examples
        --------
        >>> UserRole.USER.level
        0
        >>> UserRole.ADMIN.level
        50
        >>> UserRole.SUPER_ADMIN.level
        100
        """
        levels = {
            UserRole.USER: 0,
            UserRole.ADMIN: 50,
            UserRole.SUPER_ADMIN: 100,
        }
        return levels[self]

    def __lt__(self, other: object) -> bool:
        """Check if this role is lower than another."""
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level < other.level

    def __le__(self, other: object) -> bool:
        """Check if this role is lower than or equal to another."""
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level <= other.level

    def __gt__(self, other: object) -> bool:
        """Check if this role is higher than another."""
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level > other.level

    def __ge__(self, other: object) -> bool:
        """Check if this role is higher than or equal to another."""
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level >= other.level

    def has_permission_for(self, required_role: UserRole) -> bool:
        """
        Check if this role has permission for a required role level.

        Parameters
        ----------
        required_role : UserRole
            The minimum role required.

        Returns
        -------
        bool
            True if this role is equal to or higher than required role.

        Examples
        --------
        >>> UserRole.ADMIN.has_permission_for(UserRole.USER)
        True
        >>> UserRole.USER.has_permission_for(UserRole.ADMIN)
        False
        >>> UserRole.SUPER_ADMIN.has_permission_for(UserRole.ADMIN)
        True
        """
        return self.level >= required_role.level
