"""
GroupMembership model for kifekwa framework.

This module contains the GroupMembership model for managing many-to-many
relationships between Users and Groups with role-based permissions.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003
from enum import Enum
from typing import Annotated, ClassVar

from beanie import PydanticObjectId  # noqa: TC002
from pydantic import Field
from pymongo import ASCENDING, IndexModel

from app.models.base import BaseFastForgeDocument as BFFDocument


class GroupRole(str, Enum):
    """
    Roles for group members with hierarchical permissions.

    Roles are organized hierarchically from highest to lowest privilege:
    OWNER > ADMIN > MEMBER > GUEST

    Attributes
    ----------
    OWNER : str
        Group owner with full control including deletion and ownership transfer
    ADMIN : str
        Administrator with management rights over members and resources
    MEMBER : str
        Standard member with access to group resources
    GUEST : str
        Guest with read-only access to public group content

    Examples
    --------
    >>> membership = GroupMembership(role=GroupRole.ADMIN)
    >>> if membership.role == GroupRole.OWNER:
    ...     print("Full control")
    """

    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    GUEST = "guest"


class MembershipStatus(str, Enum):
    """
    Status of group membership.

    Attributes
    ----------
    ACTIVE : str
        Active member with full access according to role
    PENDING : str
        Pending approval (join request or invitation not yet accepted)
    SUSPENDED : str
        Temporarily suspended member with restricted access

    Examples
    --------
    >>> membership = GroupMembership(status=MembershipStatus.PENDING)
    >>> if membership.status == MembershipStatus.ACTIVE:
    ...     print("Member is active")
    """

    ACTIVE = "active"
    PENDING = "pending"
    SUSPENDED = "suspended"


class GroupMembership(BFFDocument):
    """
    Group membership model managing User-Group relationships.

    This model handles the many-to-many relationship between Users and Groups,
    including role-based permissions, membership status, and custom permissions.

    Parameters
    ----------
    user_id : PydanticObjectId
        ID of the user member
    group_id : PydanticObjectId
        ID of the group
    role : GroupRole, optional
        Member's role in the group. Default is MEMBER.
    status : MembershipStatus, optional
        Membership status. Default is ACTIVE.
    joined_at : datetime, optional
        Timestamp when member joined. Auto-set on creation.
    invited_by : PydanticObjectId, optional
        ID of user who invited this member
    can_invite : bool, optional
        Custom permission to invite others (overrides role default)
    can_edit_resources : bool, optional
        Custom permission to edit group resources (overrides role default)
    can_delete_resources : bool, optional
        Custom permission to delete group resources (overrides role default)
    custom_title : str, optional
        Custom title/position within the group
    notes : str, optional
        Internal notes about this membership

    Examples
    --------
    Create a new group membership:

    >>> membership = GroupMembership(
    ...     user_id=user.id,
    ...     group_id=group.id,
    ...     role=GroupRole.MEMBER,
    ...     status=MembershipStatus.ACTIVE,
    ...     created_by=admin.id,
    ...     owner_id=admin.id,
    ... )
    >>> await membership.insert()

    Create membership with custom permissions:

    >>> membership = GroupMembership(
    ...     user_id=user.id,
    ...     group_id=group.id,
    ...     role=GroupRole.MEMBER,
    ...     can_invite=True,  # Custom override
    ...     custom_title="Senior Developer",
    ...     created_by=owner.id,
    ...     owner_id=owner.id,
    ... )
    >>> await membership.insert()

    Notes
    -----
    - Unique constraint on (user_id, group_id) prevents duplicate memberships
    - Custom permissions override role-based defaults
    - Soft delete enabled (is_active flag from BaseFastForgeDocument)
    """

    # ==========================================================================
    # CLASS CONFIGURATION
    # ==========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - memberships are deactivated, not permanently removed."""

    # ==========================================================================
    # RELATION FIELDS
    # ==========================================================================

    user_id: Annotated[
        PydanticObjectId,
        Field(
            description="ID of the user member",
        ),
    ]
    """
    User member ID.

    References the User document. Required for membership.
    """

    group_id: Annotated[
        PydanticObjectId,
        Field(
            description="ID of the group",
        ),
    ]
    """
    Group ID.

    References the Group document. Required for membership.
    """

    # ==========================================================================
    # ROLE AND STATUS
    # ==========================================================================

    role: Annotated[
        GroupRole,
        Field(
            default=GroupRole.MEMBER,
            description="Member's role in the group",
        ),
    ] = GroupRole.MEMBER
    """
    Member's role in the group.

    Determines base permissions according to role hierarchy.
    Default is MEMBER.
    """

    status: Annotated[
        MembershipStatus,
        Field(
            default=MembershipStatus.ACTIVE,
            description="Membership status",
        ),
    ] = MembershipStatus.ACTIVE
    """
    Membership status.

    ACTIVE = full access, PENDING = awaiting approval, SUSPENDED = restricted.
    Default is ACTIVE.
    """

    # ==========================================================================
    # TIMESTAMPS
    # ==========================================================================

    joined_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Timestamp when member joined (auto-set on creation)",
        ),
    ] = None
    """
    Join timestamp.

    Automatically set when membership becomes ACTIVE.
    None for PENDING memberships.
    """

    invited_by: Annotated[
        PydanticObjectId | None,
        Field(
            default=None,
            description="ID of user who invited this member",
        ),
    ] = None
    """
    Inviter user ID.

    Optional. Tracks who invited this member to the group.
    """

    # ==========================================================================
    # CUSTOM PERMISSIONS (Override role defaults)
    # ==========================================================================

    can_invite: Annotated[
        bool | None,
        Field(
            default=None,
            description="Custom permission to invite others (overrides role default)",
        ),
    ] = None
    """
    Custom invite permission.

    If set, overrides the role-based default for inviting members.
    None means use role default.
    """

    can_edit_resources: Annotated[
        bool | None,
        Field(
            default=None,
            description="Custom permission to edit resources (overrides role default)",
        ),
    ] = None
    """
    Custom edit permission.

    If set, overrides the role-based default for editing group resources.
    None means use role default.
    """

    can_delete_resources: Annotated[
        bool | None,
        Field(
            default=None,
            description="Custom permission to delete resources (overrides role default)",
        ),
    ] = None
    """
    Custom delete permission.

    If set, overrides the role-based default for deleting group resources.
    None means use role default.
    """

    # ==========================================================================
    # METADATA
    # ==========================================================================

    custom_title: Annotated[
        str | None,
        Field(
            default=None,
            max_length=100,
            description="Custom title/position within the group",
            examples=["Senior Developer", "Team Lead", "Moderator"],
        ),
    ] = None
    """
    Custom member title.

    Optional custom title or position within the group.
    Maximum 100 characters.
    """

    notes: Annotated[
        str | None,
        Field(
            default=None,
            max_length=500,
            description="Internal notes about this membership",
        ),
    ] = None
    """
    Internal membership notes.

    Optional notes for internal use. Maximum 500 characters.
    """

    # ==========================================================================
    # INVITATION SECURITY
    # ==========================================================================

    invitation_token: Annotated[
        str | None,
        Field(
            default=None,
            max_length=2048,
            description="JWT token for secure invitation acceptance",
        ),
    ] = None
    """
    Invitation security token.

    JWT token generated when invitation is created. Required to accept
    the invitation for additional security. Token is validated to ensure:
    - Signature is valid (not forged)
    - Token has not expired
    - Token claims match the invitation (membership_id, group_id, user_id)

    Maximum 2048 characters to accommodate JWT tokens (RS256 tokens are typically 700-1000 chars).
    None for memberships that don't require token validation (direct adds).
    """

    # ==========================================================================
    # MONGODB SETTINGS
    # ==========================================================================

    class Settings:
        """MongoDB collection settings and indexes."""

        name = "group_memberships"
        """Collection name in MongoDB."""

        indexes: ClassVar[list[IndexModel]] = [
            # Unique composite index on user_id and group_id (no duplicate memberships)
            IndexModel(
                [("user_id", ASCENDING), ("group_id", ASCENDING)],
                unique=True,
                name="unique_user_group",
            ),
            # Index on group_id for finding all members of a group
            IndexModel(
                [("group_id", ASCENDING)],
                name="idx_group_id",
            ),
            # Index on user_id for finding all groups of a user
            IndexModel(
                [("user_id", ASCENDING)],
                name="idx_user_id",
            ),
            # Index on role for filtering by role
            IndexModel(
                [("role", ASCENDING)],
                name="idx_role",
            ),
            # Index on status for filtering by status
            IndexModel(
                [("status", ASCENDING)],
                name="idx_status",
            ),
            # Composite index for common queries (group members by status and role)
            IndexModel(
                [("group_id", ASCENDING), ("status", ASCENDING), ("role", ASCENDING)],
                name="idx_group_status_role",
            ),
        ]
