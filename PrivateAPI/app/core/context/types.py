"""User context types for request-scoped user information.

This module defines the minimal user context structure used throughout
the kifekwa framework for authentication and authorization.
"""

from dataclasses import dataclass
from enum import Enum


class UserRole(str, Enum):
    """User roles for authorization with hierarchical comparison support.

    Roles are organized hierarchically from lowest to highest privilege:
    GUEST < USER < ADMIN < SUPER_ADMIN

    Attributes
    ----------
    SUPER_ADMIN : str
        Super administrator with unrestricted system access
    ADMIN : str
        Administrator with full system access
    USER : str
        Regular authenticated user
    GUEST : str
        Guest user with limited access

    Examples
    --------
    >>> UserRole.ADMIN >= UserRole.USER
    True
    >>> UserRole.USER > UserRole.GUEST
    True
    >>> UserRole.SUPER_ADMIN.has_permission(UserRole.ADMIN)
    True
    """

    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"

    @property
    def level(self) -> int:
        """Get the privilege level of this role.

        Returns
        -------
        int
            Numeric privilege level (higher = more privileges)

        Examples
        --------
        >>> UserRole.SUPER_ADMIN.level
        4
        >>> UserRole.GUEST.level
        1
        """
        levels = {
            UserRole.GUEST: 1,
            UserRole.USER: 2,
            UserRole.ADMIN: 3,
            UserRole.SUPER_ADMIN: 4,
        }
        return levels[self]

    def __ge__(self, other: "UserRole") -> bool:  # type: ignore[override]
        """Check if this role has greater than or equal privilege.

        Parameters
        ----------
        other : UserRole
            Role to compare against

        Returns
        -------
        bool
            True if this role has >= privilege level

        Examples
        --------
        >>> UserRole.ADMIN >= UserRole.USER
        True
        >>> UserRole.USER >= UserRole.ADMIN
        False
        """
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level >= other.level

    def __gt__(self, other: "UserRole") -> bool:  # type: ignore[override]
        """Check if this role has greater privilege.

        Parameters
        ----------
        other : UserRole
            Role to compare against

        Returns
        -------
        bool
            True if this role has > privilege level

        Examples
        --------
        >>> UserRole.ADMIN > UserRole.USER
        True
        >>> UserRole.USER > UserRole.USER
        False
        """
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level > other.level

    def __le__(self, other: "UserRole") -> bool:  # type: ignore[override]
        """Check if this role has less than or equal privilege.

        Parameters
        ----------
        other : UserRole
            Role to compare against

        Returns
        -------
        bool
            True if this role has <= privilege level

        Examples
        --------
        >>> UserRole.USER <= UserRole.ADMIN
        True
        >>> UserRole.ADMIN <= UserRole.USER
        False
        """
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level <= other.level

    def __lt__(self, other: "UserRole") -> bool:  # type: ignore[override]
        """Check if this role has less privilege.

        Parameters
        ----------
        other : UserRole
            Role to compare against

        Returns
        -------
        bool
            True if this role has < privilege level

        Examples
        --------
        >>> UserRole.USER < UserRole.ADMIN
        True
        >>> UserRole.ADMIN < UserRole.USER
        False
        """
        if not isinstance(other, UserRole):
            return NotImplemented
        return self.level < other.level

    def has_permission(self, required_role: "UserRole") -> bool:
        """Check if this role has permission for operations requiring another role.

        This is equivalent to checking if this role >= required_role.

        Parameters
        ----------
        required_role : UserRole
            Minimum role required for the operation

        Returns
        -------
        bool
            True if this role has sufficient privileges

        Examples
        --------
        >>> UserRole.ADMIN.has_permission(UserRole.USER)
        True
        >>> UserRole.USER.has_permission(UserRole.ADMIN)
        False
        >>> UserRole.SUPER_ADMIN.has_permission(UserRole.ADMIN)
        True
        """
        return self >= required_role


@dataclass(frozen=True)
class UserContext:
    """Semi-minimal user context for request scope.

    This dataclass contains essential user information needed for
    authentication, authorization, and ownership tracking throughout
    a request lifecycle.

    Parameters
    ----------
    id : str
        Unique identifier for the user (MongoDB ObjectId as string)
    email : str
        User's email address
    role : UserRole
        User's role for authorization checks
    username : Optional[str], default=None
        User's username/display name

    Examples
    --------
    >>> from kifekwa.core.context.types import UserContext, UserRole
    >>> user_ctx = UserContext(
    ...     id="507f1f77bcf86cd799439011",
    ...     email="user@example.com",
    ...     role=UserRole.USER,
    ...     username="john_doe",
    ... )
    >>> user_ctx.id
    '507f1f77bcf86cd799439011'
    >>> user_ctx.is_admin()
    False

    Notes
    -----
    This class is immutable (frozen=True) to prevent accidental modifications
    during request processing. All fields except username are required.
    """

    id: str
    email: str
    role: UserRole
    username: str | None = None

    def is_admin(self) -> bool:
        """Check if user has admin or super admin role.

        Returns
        -------
        bool
            True if user role is ADMIN or SUPER_ADMIN, False otherwise

        Examples
        --------
        >>> admin_user = UserContext(
        ...     id="123", email="admin@example.com", role=UserRole.ADMIN
        ... )
        >>> admin_user.is_admin()
        True
        >>> super_admin_user = UserContext(
        ...     id="456", email="superadmin@example.com", role=UserRole.SUPER_ADMIN
        ... )
        >>> super_admin_user.is_admin()
        True
        """
        return self.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}

    def is_guest(self) -> bool:
        """Check if user has guest role.

        Returns
        -------
        bool
            True if user role is GUEST, False otherwise

        Examples
        --------
        >>> guest_user = UserContext(
        ...     id="456", email="guest@example.com", role=UserRole.GUEST
        ... )
        >>> guest_user.is_guest()
        True
        """
        return self.role == UserRole.GUEST
