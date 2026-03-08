"""
Group authentication level enumerations for kifekwa framework.

This module contains enums for group-based authentication and authorization levels.
"""

from __future__ import annotations

from enum import Enum


class GroupAuthLevel(Enum):
    """
    Authentication levels for group-based access control.

    Defines the security levels required to access group resources
    and perform operations within a group context.

    Attributes
    ----------
    GROUP_MEMBER : str
        User must be a member of the group (any role: GUEST, MEMBER, ADMIN, OWNER).
        Use for resources accessible to all group members.
    GROUP_ADMIN : str
        User must have admin privileges in the group (ADMIN or OWNER role).
        Use for group administrative operations like managing members.
    GROUP_OWNER : str
        User must be the owner of the group (OWNER role only).
        Use for critical operations like group deletion or ownership transfer.

    Examples
    --------
    >>> auth_level = GroupAuthLevel.GROUP_MEMBER
    >>> auth_level.value
    'group_member'
    >>> GroupAuthLevel.GROUP_ADMIN == GroupAuthLevel.GROUP_ADMIN
    True
    >>> GroupAuthLevel.GROUP_OWNER.name
    'GROUP_OWNER'

    Notes
    -----
    - These levels work in conjunction with GroupRole hierarchy
    - GroupRole hierarchy: GUEST < MEMBER < ADMIN < OWNER
    - GROUP_MEMBER accepts any active membership status
    - GROUP_ADMIN accepts ADMIN or OWNER roles
    - GROUP_OWNER accepts only OWNER role
    """

    GROUP_MEMBER = "group_member"
    GROUP_ADMIN = "group_admin"
    GROUP_OWNER = "group_owner"

    def __str__(self) -> str:
        """Return string representation of the group auth level."""
        return self.value

    def __repr__(self) -> str:
        """Return detailed representation of the group auth level."""
        return f"<GroupAuthLevel.{self.name}: '{self.value}'>"
