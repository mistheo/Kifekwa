"""
User model for kifekwa framework.

This module contains the User model for authentication and profile management.
Users are created by super admins and become their own owners after creation.
"""

from datetime import UTC, datetime
from enum import Enum
from re import match
from typing import Annotated, Any, ClassVar, Self

from beanie import Insert, PydanticObjectId, after_event, before_event
from pydantic import EmailStr, Field, field_validator
from pymongo import ASCENDING, IndexModel

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.models.base import BaseFastForgeDocument as BFFDocument
from app.models.group_membership import GroupRole


class UserRole(str, Enum):
    """
    Enumeration of user roles in the system.

    Roles are hierarchical with increasing privileges:
    USER < ADMIN < SUPER_ADMIN

    Attributes
    ----------
    USER : str
        Standard user with basic permissions.
    ADMIN : str
        Administrator with elevated permissions.
    SUPER_ADMIN : str
        Super administrator with full system access.

    Examples
    --------
    >>> user.role = UserRole.ADMIN
    >>> if user.role == UserRole.SUPER_ADMIN:
    ...     print("Full access granted")
    """

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


@crud_model(
    table_name="users",
    admin_ui=True,
    soft_delete=True,
    auth={
        CRUDOperation.CREATE: AuthLevel.ADMIN,
        CRUDOperation.READ: AuthLevel.AUTHENTICATED,
        CRUDOperation.UPDATE: AuthLevel.OWNER,
        CRUDOperation.DELETE: AuthLevel.ADMIN,
        CRUDOperation.LIST: AuthLevel.ADMIN,
    },
    searchable_fields=["username", "email", "first_name", "last_name"],
    filterable_fields=["role", "email_verified", "is_active"],
    sortable_fields=["created_at", "username", "email"],
)
class User(BFFDocument):
    """
    User model for authentication and profile management.

    Users are created by super administrators and become their own owners
    after creation (self-ownership pattern). This allows users to manage
    their own profiles while tracking who originally created the account.

    The ownership flow:
    1. Super admin creates user with `created_by=super_admin.id`
    2. Base hook sets `owner_id=created_by` (temporarily super_admin.id)
    3. After insert hook updates `owner_id=self.id` (user becomes self-owner)

    Parameters
    ----------
    email : EmailStr
        User's email address. Must be unique across all users.
    username : str
        User's username. Must be unique, 3-50 characters,
        alphanumeric and underscores only.
    hashed_password : str
        Bcrypt hashed password. Never exposed in API responses.
    role : UserRole, optional
        User's role in the system. Default is USER.
    email_verified : bool, optional
        Whether email has been verified. Default is False.
    email_verified_at : datetime, optional
        Timestamp when email was verified. None if not verified.
    first_name : str, optional
        User's first name. Maximum 20 characters.
    last_name : str, optional
        User's last name. Maximum 20 characters.
    bio : str, optional
        User's biography/description. Maximum 250 characters.
    avatar_url : str, optional
        URL to user's avatar image.
    preferred_color : str, optional
        Preferred color for fallback avatar. Hex format #RRGGBB.
    last_login_at : datetime, optional
        Timestamp of user's last login.
    settings : dict, optional
        User preferences and settings as JSON.
    group_id : PydanticObjectId, optional
        Optional default group ID for this user. Default is None.
    group_role_required : GroupRole, optional
        Minimum group role required for certain operations. Default is None.

    Attributes
    ----------
    _soft_delete_enabled : ClassVar[bool]
        Soft delete is enabled for users. Deleted users are deactivated,
        not permanently removed.

    Examples
    --------
    Create a new user:

    >>> user = User(
    ...     email="john@example.com",
    ...     username="john_doe",
    ...     hashed_password=hash_password("secret123"),
    ...     created_by=super_admin.id,
    ...     owner_id=super_admin.id,  # Temporarily, updated after insert
    ... )
    >>> await user.insert()
    >>> assert user.owner_id == user.id  # Now self-owned

    Check user role:

    >>> if user.role == UserRole.ADMIN:
    ...     print("User has admin privileges")

    Update last login:

    >>> await user.update_last_login()

    Notes
    -----
    - Password is stored as bcrypt hash, never in plain text
    - Email and username have unique indexes
    - Users are soft-deleted by default (is_active=False)
    """

    # ==========================================================================
    # CLASS CONFIGURATION
    # ==========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - users are deactivated, not permanently removed."""

    # ==========================================================================
    # AUTHENTICATION FIELDS
    # ==========================================================================

    email: Annotated[
        EmailStr,
        Field(
            description="User's email address (unique)",
            examples=["john.doe@example.com"],
        ),
    ]
    """
    User's email address.

    Must be a valid email format and unique across all users.
    Used for authentication and communication.
    """

    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=50,
            pattern=r"^[a-zA-Z0-9_]+$",
            description="Username (unique, alphanumeric and underscores only)",
            examples=["john_doe", "alice123"],
        ),
    ]
    """
    User's username.

    Must be unique, 3-50 characters long.
    Only alphanumeric characters and underscores allowed.
    Used for display and mention purposes.
    """

    hashed_password: Annotated[
        str,
        Field(
            min_length=1,
            description="Bcrypt hashed password (never exposed in API)",
        ),
    ]
    """
    Bcrypt hashed password.

    Never stored in plain text, never exposed in API responses.
    Excluded from serialization via the to_public_dict method.
    """

    # ==========================================================================
    # ROLE & VERIFICATION FIELDS
    # ==========================================================================

    role: Annotated[
        UserRole,
        Field(
            default=UserRole.USER,
            description="User's role in the system",
            examples=[UserRole.USER, UserRole.ADMIN],
        ),
    ]
    """
    User's role determining their permissions.

    Default is USER. Can be elevated to ADMIN or SUPER_ADMIN
    by administrators with appropriate permissions.
    """

    email_verified: Annotated[
        bool,
        Field(
            default=False,
            description="Whether user's email has been verified",
        ),
    ]
    """
    Email verification status.

    False until user confirms their email address.
    Some features may be restricted for unverified users.
    """

    email_verified_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Timestamp when email was verified",
        ),
    ]
    """
    Timestamp of email verification.

    None if email is not verified yet.
    Set automatically when user verifies their email.
    """

    # ==========================================================================
    # PROFILE FIELDS
    # ==========================================================================

    first_name: Annotated[
        str | None,
        Field(
            default=None,
            max_length=20,
            description="User's first name",
            examples=["John"],
        ),
    ]
    """User's first name. Maximum 20 characters."""

    last_name: Annotated[
        str | None,
        Field(
            default=None,
            max_length=20,
            description="User's last name",
            examples=["Doe"],
        ),
    ]
    """User's last name. Maximum 20 characters."""

    bio: Annotated[
        str | None,
        Field(
            default=None,
            max_length=250,
            description="User's biography or description",
            examples=["Software developer passionate about open source."],
        ),
    ]
    """
    User's biography or description.

    Maximum 250 characters. Used for profile display.
    """

    avatar_url: Annotated[
        str | None,
        Field(
            default=None,
            description="URL to user's avatar image",
            examples=["https://example.com/avatars/john.jpg"],
        ),
    ]
    """
    URL to user's avatar image.

    If None, a fallback avatar is generated using initials
    and preferred_color.
    """

    preferred_color: Annotated[
        str | None,
        Field(
            default=None,
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Preferred color for fallback avatar (hex format)",
            examples=["#4F46E5", "#10B981"],
        ),
    ]
    """
    Preferred color for fallback avatar generation.

    Must be in hex format #RRGGBB (e.g., #4F46E5).
    Used when avatar_url is not set.
    """

    # ==========================================================================
    # ACTIVITY FIELDS
    # ==========================================================================

    last_login_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Timestamp of user's last login",
        ),
    ]
    """
    Timestamp of user's last successful login.

    Updated each time user authenticates successfully.
    None if user has never logged in.
    """

    # ==========================================================================
    # SETTINGS FIELDS
    # ==========================================================================

    settings: Annotated[
        dict[str, Any] | None,
        Field(
            default=None,
            description="User preferences and settings",
            examples=[{"theme": "dark", "notifications": True}],
        ),
    ]
    """
    User preferences and settings as JSON.

    Flexible dictionary for storing user-specific configurations
    such as theme, notification preferences, language, etc.
    """

    # ==========================================================================
    # GROUP EXTENSION FIELDS
    # ==========================================================================

    group_id: Annotated[
        PydanticObjectId | None,
        Field(
            default=None,
            description="Optional default group ID for this user",
        ),
    ] = None
    """
    Default group association.

    Optional link to a primary group for the user. This is different from
    group memberships (GroupMembership model) which handle full many-to-many
    relationships. This field is for quick reference to a user's default/primary group.

    Use GroupMembership model for complete group membership management.
    None if user has no default group assigned.
    """

    group_role_required: Annotated[
        GroupRole | None,
        Field(
            default=None,
            description="Minimum group role required for certain operations",
        ),
    ] = None
    """
    Minimum group role requirement.

    Optional minimum role level required in the default group (group_id)
    for performing certain privileged operations. This can be used for
    additional authorization checks beyond system-level roles.

    Example usage:
    - Restrict resource creation to users with MEMBER role or higher in their group
    - Require ADMIN group role for managing group resources

    Hierarchy: GUEST < MEMBER < ADMIN < OWNER
    None means no specific group role requirement.
    """

    # ==========================================================================
    # VALIDATORS
    # ==========================================================================

    @field_validator("preferred_color", mode="before")
    @classmethod
    def validate_hex_color(cls, value: str | None) -> str | None:
        """
        Validate that preferred_color is in hex format.

        Parameters
        ----------
        value : str | None
            The color value to validate.

        Returns
        -------
        str | None
            The validated and uppercased color value.

        Raises
        ------
        ValueError
            If the color is not in valid hex format #RRGGBB.

        Examples
        --------
        >>> User.validate_hex_color("#4f46e5")
        '#4F46E5'
        >>> User.validate_hex_color("invalid")
        ValueError: preferred_color must be in hex format #RRGGBB
        """
        if value is None:
            return None

        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            raise ValueError(value, "preferred_color must be in hex format #RRGGBB.")

        return value.upper()

    @field_validator("email_verified_at", "last_login_at", mode="before")
    @classmethod
    def ensure_timezone_aware(cls, value: datetime | str | None) -> datetime | None:
        """
        Ensure datetime fields are timezone-aware (UTC).

        When datetimes are retrieved from MongoDB via mongomock or Beanie,
        they may lose timezone information and become naive datetimes.
        This validator ensures they are always timezone-aware in UTC.

        Parameters
        ----------
        value : datetime | str | None
            The datetime value to validate (can be datetime object or ISO string).

        Returns
        -------
        datetime | None
            The datetime with UTC timezone, or None if input is None.

        Examples
        --------
        >>> from datetime import datetime
        >>> naive_dt = datetime(2025, 1, 1, 12, 0, 0)
        >>> aware_dt = User.ensure_timezone_aware(naive_dt)
        >>> assert aware_dt.tzinfo is not None
        """
        if value is None:
            return None

        # If value is a string, parse it first
        if isinstance(value, str):
            value = datetime.fromisoformat(value)

        # If datetime is naive (no timezone), assume it's UTC and make it aware
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value

    # ==========================================================================
    # BEANIE SETTINGS
    # ==========================================================================

    class Settings:
        """Beanie document settings for User collection."""

        name = "users"
        """MongoDB collection name."""

        indexes: ClassVar[list[IndexModel]] = [
            # Unique indexes for authentication
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("username", ASCENDING)], unique=True),
            # Index for role-based queries
            IndexModel([("role", ASCENDING)]),
            # Compound index for active users by role
            IndexModel([("role", ASCENDING), ("is_active", ASCENDING)]),
            # Index for group-based queries
            IndexModel([("group_id", ASCENDING)]),
        ]

    # ==========================================================================
    # LIFECYCLE HOOKS
    # ==========================================================================

    @before_event(Insert)
    async def _set_default_preferred_color(self) -> None:
        """
        Set default preferred color if not provided.

        Uses the default avatar color from environment settings.
        This hook runs before insert to ensure a color is always set.
        """
        if self.preferred_color is None:
            self.preferred_color = "#E54646"

    @after_event(Insert)
    async def _set_self_ownership(self) -> None:
        """
        Set user as their own owner after insert.

        This implements the self-ownership pattern:
        1. User is created with created_by=super_admin.id
        2. Base hook sets owner_id=created_by (temporarily)
        3. This hook updates owner_id=self.id (user becomes self-owner)

        This allows users to manage their own profiles while tracking
        who originally created the account.

        Notes
        -----
        Uses save() to persist the ownership change.
        """
        if self.id is not None and self.owner_id != self.id:
            self.owner_id = self.id
            await self.save()

    @after_event(Insert)
    async def _auto_create_group_membership(self) -> None:
        """
        Automatically create GroupMembership when group_id is set.

        If the user has a group_id defined, automatically creates a
        GroupMembership record with MEMBER role by default. This ensures
        consistency between the group_id reference field and the actual
        membership records in the GroupMembership collection.

        Notes
        -----
        - Only creates membership if group_id is not None
        - Default role is MEMBER (can be customized via group_role_required)
        - Uses the user's creator (created_by) as the inviter
        - Status is set to ACTIVE immediately
        - Avoids circular import by lazy importing GroupMembership
        """
        if self.group_id is not None and self.id is not None:
            # Lazy import to avoid circular dependency
            from app.models.group_membership import (
                GroupMembership,
                MembershipStatus,
            )

            # Check if membership already exists
            existing = await GroupMembership.find_one(
                GroupMembership.user_id == self.id,
                GroupMembership.group_id == self.group_id,
            )

            if existing is None:
                # Determine the role: use group_role_required or default to MEMBER
                role = self.group_role_required or GroupRole.MEMBER

                # Create the membership
                membership = GroupMembership(
                    user_id=self.id,
                    group_id=self.group_id,
                    role=role,
                    status=MembershipStatus.ACTIVE,
                    invited_by=self.created_by,
                    created_by=self.created_by,
                    owner_id=self.created_by,
                )
                await membership.insert()

    # ==========================================================================
    # INSTANCE METHODS - AUTHENTICATION
    # ==========================================================================

    async def update_last_login(self) -> None:
        """
        Update the last login timestamp to current time.

        Should be called after successful authentication.

        Examples
        --------
        >>> await user.update_last_login()
        >>> print(user.last_login_at)  # Current UTC time
        """
        self.last_login_at = datetime.now(UTC)
        await self.save()

    async def verify_email(self) -> None:
        """
        Mark user's email as verified.

        Sets email_verified to True and records the verification timestamp.

        Examples
        --------
        >>> await user.verify_email()
        >>> assert user.email_verified is True
        >>> assert user.email_verified_at is not None
        """
        self.email_verified = True
        self.email_verified_at = datetime.now(UTC)
        await self.save()

    # ==========================================================================
    # INSTANCE METHODS - PROFILE
    # ==========================================================================

    @property
    def full_name(self) -> str | None:
        """
        Get user's full name.

        Returns
        -------
        str | None
            Combined first and last name, or None if neither is set.

        Examples
        --------
        >>> user.first_name = "John"
        >>> user.last_name = "Doe"
        >>> print(user.full_name)
        'John Doe'
        """
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name or self.last_name

    @property
    def display_name(self) -> str:
        """
        Get user's display name.

        Returns full name if available, otherwise username.

        Returns
        -------
        str
            The name to display for this user.

        Examples
        --------
        >>> print(user.display_name)
        'John Doe'  # or 'john_doe' if no name set
        """
        return self.full_name or self.username

    @property
    def initials(self) -> str:
        """
        Get user's initials for avatar fallback.

        Returns
        -------
        str
            1-2 character initials based on name or username.

        Examples
        --------
        >>> user.first_name = "John"
        >>> user.last_name = "Doe"
        >>> print(user.initials)
        'JD'

        >>> user.first_name = None
        >>> user.username = "alice"
        >>> print(user.initials)
        'AL'
        """
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        if self.first_name:
            return self.first_name[:2].upper()
        return self.username[:2].upper()

    # ==========================================================================
    # INSTANCE METHODS - ROLE CHECKS
    # ==========================================================================

    def is_admin(self) -> bool:
        """
        Check if user has admin privileges.

        Returns
        -------
        bool
            True if user is ADMIN or SUPER_ADMIN.

        Examples
        --------
        >>> if user.is_admin():
        ...     print("User has admin access")
        """
        return self.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)

    def is_super_admin(self) -> bool:
        """
        Check if user is a super administrator.

        Returns
        -------
        bool
            True if user is SUPER_ADMIN.

        Examples
        --------
        >>> if user.is_super_admin():
        ...     print("User has full system access")
        """
        return self.role == UserRole.SUPER_ADMIN

    def has_role(self, role: UserRole) -> bool:
        """
        Check if user has at least the specified role level.

        Role hierarchy: USER < ADMIN < SUPER_ADMIN

        Parameters
        ----------
        role : UserRole
            The minimum required role.

        Returns
        -------
        bool
            True if user's role is >= the required role.

        Examples
        --------
        >>> user.role = UserRole.ADMIN
        >>> user.has_role(UserRole.USER)
        True
        >>> user.has_role(UserRole.SUPER_ADMIN)
        False
        """
        role_hierarchy = {
            UserRole.USER: 0,
            UserRole.ADMIN: 1,
            UserRole.SUPER_ADMIN: 2,
        }
        return role_hierarchy[self.role] >= role_hierarchy[role]

    # ==========================================================================
    # CLASS METHODS - QUERIES
    # ==========================================================================

    @classmethod
    async def find_by_email(cls, email: str) -> Self | None:
        """
        Find a user by their email address.

        Parameters
        ----------
        email : str
            The email address to search for.

        Returns
        -------
        Self | None
            The user if found, None otherwise.

        Examples
        --------
        >>> user = await User.find_by_email("john@example.com")
        >>> if user:
        ...     print(f"Found user: {user.username}")
        """
        return await cls.find_one(
            cls.email == email.lower(),
            cls.is_active == True,  # noqa: E712
        )

    @classmethod
    async def find_by_username(cls, username: str) -> Self | None:
        """
        Find a user by their username.

        Parameters
        ----------
        username : str
            The username to search for.

        Returns
        -------
        Self | None
            The user if found, None otherwise.

        Examples
        --------
        >>> user = await User.find_by_username("john_doe")
        >>> if user:
        ...     print(f"Found user: {user.email}")
        """
        return await cls.find_one(
            cls.username == username,
            cls.is_active == True,  # noqa: E712
        )

    @classmethod
    async def find_by_email_or_username(cls, identifier: str) -> Self | None:
        """
        Find a user by email or username.

        Useful for login forms where user can enter either.

        Parameters
        ----------
        identifier : str
            Email address or username to search for.

        Returns
        -------
        Self | None
            The user if found, None otherwise.

        Examples
        --------
        >>> user = await User.find_by_email_or_username("john@example.com")
        >>> user = await User.find_by_email_or_username("john_doe")
        """
        # Check if identifier looks like an email
        if "@" in identifier:
            return await cls.find_by_email(identifier)
        return await cls.find_by_username(identifier)

    @classmethod
    async def find_by_role(
        cls,
        role: UserRole,
        include_deleted: bool = False,
    ) -> list[Self]:
        """
        Find all users with a specific role.

        Parameters
        ----------
        role : UserRole
            The role to filter by.
        include_deleted : bool, optional
            If True, include soft-deleted users. Default False.

        Returns
        -------
        list[Self]
            List of users with the specified role.

        Examples
        --------
        >>> admins = await User.find_by_role(UserRole.ADMIN)
        >>> print(f"Found {len(admins)} administrators")
        """
        query: dict = {"role": role}

        if not include_deleted:
            query["is_active"] = True

        return await cls.find(query).to_list()

    @classmethod
    async def email_exists(cls, email: str) -> bool:
        """
        Check if an email address is already registered.

        Parameters
        ----------
        email : str
            The email address to check.

        Returns
        -------
        bool
            True if email is already in use, False otherwise.

        Examples
        --------
        >>> if await User.email_exists("john@example.com"):
        ...     raise ValueError("Email already registered")
        """
        user = await cls.find_one(cls.email == email.lower())
        return user is not None

    @classmethod
    async def username_exists(cls, username: str) -> bool:
        """
        Check if a username is already taken.

        Parameters
        ----------
        username : str
            The username to check.

        Returns
        -------
        bool
            True if username is already in use, False otherwise.

        Examples
        --------
        >>> if await User.username_exists("john_doe"):
        ...     raise ValueError("Username already taken")
        """
        user = await cls.find_one(cls.username == username)
        return user is not None

    @classmethod
    async def find_by_group(
        cls,
        group_id: PydanticObjectId,
        include_deleted: bool = False,
    ) -> list[Self]:
        """
        Find all users with a specific default group.

        This method finds users based on their `group_id` field which represents
        their default/primary group. For complete group membership queries,
        use the GroupMembership model instead.

        Parameters
        ----------
        group_id : PydanticObjectId
            The group ID to filter by.
        include_deleted : bool, optional
            If True, include soft-deleted users. Default False.

        Returns
        -------
        list[Self]
            List of users with the specified default group.

        Examples
        --------
        >>> users = await User.find_by_group(group.id)
        >>> print(f"Found {len(users)} users in group")

        Notes
        -----
        This only finds users where group_id matches. It does NOT query
        the GroupMembership model. For full membership queries including
        roles and status, use GroupMembership.find() instead.
        """
        query: dict = {"group_id": group_id}

        if not include_deleted:
            query["is_active"] = True

        return await cls.find(query).to_list()

    # ==========================================================================
    # INSTANCE METHODS - GROUP CHECKS
    # ==========================================================================

    def has_group_role(self, role: GroupRole) -> bool:
        """
        Check if user meets the minimum group role requirement.

        This compares the required group role (group_role_required field)
        against the provided role using the GroupRole hierarchy.

        Parameters
        ----------
        role : GroupRole
            The group role to check against the requirement.

        Returns
        -------
        bool
            True if user's required role is satisfied by the provided role,
            or if no group role is required.

        Examples
        --------
        >>> user.group_role_required = GroupRole.MEMBER
        >>> user.has_group_role(GroupRole.ADMIN)
        True  # ADMIN >= MEMBER
        >>> user.has_group_role(GroupRole.GUEST)
        False  # GUEST < MEMBER

        >>> user.group_role_required = None
        >>> user.has_group_role(GroupRole.GUEST)
        True  # No requirement

        Notes
        -----
        GroupRole hierarchy: GUEST < MEMBER < ADMIN < OWNER
        If group_role_required is None, this always returns True.
        """
        # No requirement means anyone can pass
        if self.group_role_required is None:
            return True

        # Check hierarchy
        role_hierarchy = {
            GroupRole.GUEST: 0,
            GroupRole.MEMBER: 1,
            GroupRole.ADMIN: 2,
            GroupRole.OWNER: 3,
        }

        return role_hierarchy[role] >= role_hierarchy[self.group_role_required]

    def belongs_to_group(self, group_id: PydanticObjectId) -> bool:
        """
        Check if user's default group matches the specified group.

        This only checks the group_id field. For complete membership
        verification including roles and status, use the GroupMembership model.

        Parameters
        ----------
        group_id : PydanticObjectId
            The group ID to check against.

        Returns
        -------
        bool
            True if user's group_id matches, False otherwise.

        Examples
        --------
        >>> if user.belongs_to_group(group.id):
        ...     print("User belongs to this group")

        Notes
        -----
        This is a simple equality check on the group_id field.
        Use GroupMembership queries for comprehensive membership checks.
        """
        return self.group_id == group_id if self.group_id is not None else False

    # ==========================================================================
    # INSTANCE METHODS - SERIALIZATION
    # ==========================================================================

    def to_public_dict(
        self,
        exclude_fields: set[str] | None = None,
    ) -> dict[str, Any]:
        """
        Convert user to a dictionary safe for API responses.

        Automatically excludes sensitive fields like hashed_password.

        Parameters
        ----------
        exclude_fields : set[str] | None, optional
            Additional field names to exclude from the output.

        Returns
        -------
        dict[str, Any]
            Dictionary representation safe for API responses.

        Examples
        --------
        >>> data = user.to_public_dict()
        >>> assert "hashed_password" not in data
        >>> assert "id" not in data
        """
        # Always exclude sensitive fields
        sensitive_fields = {"hashed_password"}

        if exclude_fields:
            sensitive_fields = sensitive_fields.union(exclude_fields)

        return super().to_public_dict(exclude_fields=sensitive_fields)
