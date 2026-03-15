"""
User model for Kifekwa application.

This module contains the User model for username-based authentication
without email. Users authenticate with username/password and can recover
their account using a one-time recovery code.
"""

from __future__ import annotations

from datetime import UTC, datetime, time
from enum import Enum
from re import match
from typing import Annotated, Any, ClassVar, Self

from beanie import Insert, after_event, before_event
from pydantic import BaseModel, Field, field_validator
from pymongo import ASCENDING, IndexModel

from app.models.base import BaseFastForgeDocument as BFFDocument

# =============================================================================
# ENUMS
# =============================================================================


class UserRole(str, Enum):
    """
    User roles in the system with hierarchical privileges.

    Hierarchy: USER < ADMIN < SUPER_ADMIN

    Attributes
    ----------
    USER : str
        Standard user with basic permissions.
    ADMIN : str
        Administrator with elevated permissions.
    SUPER_ADMIN : str
        Super administrator with full system access.
    """

    USER = "user"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class DevicePlatform(str, Enum):
    """
    Platform types for device tokens.

    Used to identify the source platform of FCM/APNS tokens
    for push notification delivery.

    Attributes
    ----------
    ANDROID : str
        Android mobile device.
    IOS : str
        iOS mobile device (iPhone, iPad).
    WEB : str
        Web browser (PWA).
    DESKTOP : str
        Desktop application (Windows, macOS, Linux).
    """

    ANDROID = "android"
    IOS = "ios"
    WEB = "web"
    DESKTOP = "desktop"


# =============================================================================
# EMBEDDED DOCUMENTS
# =============================================================================


class DeviceToken(BaseModel):
    """
    FCM/APNS device token for push notifications.

    Stores the token, platform type, and last update timestamp
    for each registered device.

    Attributes
    ----------
    token : str
        The FCM or APNS token string.
    platform : DevicePlatform
        The platform type (android, ios, web, desktop).
    updated_at : datetime
        When this token was last registered/updated.
    """

    token: Annotated[
        str,
        Field(
            min_length=1,
            description="FCM or APNS token string",
        ),
    ]
    platform: Annotated[
        DevicePlatform,
        Field(description="Device platform type"),
    ]
    updated_at: Annotated[
        datetime,
        Field(
            default_factory=lambda: datetime.now(UTC),
            description="Last token registration timestamp",
        ),
    ]


class NotifChannels(BaseModel):
    """
    Notification delivery channels configuration.

    Controls which channels are enabled for receiving notifications.

    Attributes
    ----------
    push : bool
        Enable FCM push notifications. Default True.
    in_app : bool
        Enable in-application notifications. Default True.
    email : bool
        Enable email notifications (future). Default False.
    """

    push: Annotated[
        bool,
        Field(default=True, description="Enable FCM push notifications"),
    ]
    in_app: Annotated[
        bool,
        Field(default=True, description="Enable in-app notifications"),
    ]
    email: Annotated[
        bool,
        Field(default=False, description="Enable email notifications (future)"),
    ]


class QuietHours(BaseModel):
    """
    Do not disturb time range.

    Defines a time window during which notifications should be silenced.
    The range can span midnight (e.g., 22:00 to 07:00).

    Attributes
    ----------
    start : time
        Start time of quiet period (e.g., 22:00).
    end : time
        End time of quiet period (e.g., 07:00).
    """

    start: Annotated[
        time,
        Field(description="Start time of quiet period (HH:MM)"),
    ]
    end: Annotated[
        time,
        Field(description="End time of quiet period (HH:MM)"),
    ]


class TimeReminder(BaseModel):
    """
    Fixed-time reminder configuration.

    Allows users to receive reminders at a specific time of day,
    a certain number of days before an event.

    Attributes
    ----------
    time : time
        Time of day to send reminder (e.g., 07:00).
    days_before : int
        Number of days before event. 0 = day of event.
    """

    time: Annotated[
        time,
        Field(description="Time of day for reminder (HH:MM)"),
    ]
    days_before: Annotated[
        int,
        Field(
            default=0,
            ge=0,
            description="Days before event (0 = day of event)",
        ),
    ]


class UserNotificationPreferences(BaseModel):
    """
    User's personal notification preferences.

    Comprehensive configuration for how and when a user receives
    notifications for events and reminders.

    Attributes
    ----------
    enabled : bool
        Master switch for all notifications. Default True.
    default_reminders : list[int]
        Minutes before event for reminders. Default [15, 60].
    custom_time_reminders : list[TimeReminder]
        Fixed-time reminder configurations.
    quiet_hours : QuietHours | None
        Do not disturb time range, if configured.
    channels : NotifChannels
        Which delivery channels are enabled.
    """

    enabled: Annotated[
        bool,
        Field(default=True, description="Master notification switch"),
    ]
    default_reminders: Annotated[
        list[int],
        Field(
            default_factory=lambda: [15, 60],
            description="Default reminder times in minutes before event",
        ),
    ]
    custom_time_reminders: Annotated[
        list[TimeReminder],
        Field(
            default_factory=list,
            description="Fixed-time reminder configurations",
        ),
    ]
    quiet_hours: Annotated[
        QuietHours | None,
        Field(default=None, description="Do not disturb configuration"),
    ]
    channels: Annotated[
        NotifChannels,
        Field(
            default_factory=NotifChannels,
            description="Notification channel preferences",
        ),
    ]


# =============================================================================
# USER MODEL
# =============================================================================


class User(BFFDocument):
    """
    User model for username-based authentication without email.

    Users authenticate with username/password and can recover their account
    using a one-time recovery code displayed at registration. The model
    implements the self-ownership pattern where users become their own
    owners after creation.

    Authentication Flow
    -------------------
    1. Registration: username + password -> receive recovery_code (ONE TIME)
    2. Login: username + password -> JWT tokens
    3. Recovery: username + recovery_code -> reset password, new recovery_code

    Attributes
    ----------
    username : str
        Unique login identifier. 3-30 chars, alphanumeric + underscore.
    hashed_password : str
        Bcrypt hashed password. Never exposed in API.
    display_name : str | None
        Optional display name for UI. Falls back to username.
    role : UserRole
        System role (USER, ADMIN, SUPER_ADMIN). Default USER.
    recovery_code_hash : str | None
        Bcrypt hash of 8-char recovery code. Used for password recovery.
    preferred_color : str | None
        Hex color (#RRGGBB) for avatar fallback.
    last_login_at : datetime | None
        Timestamp of last successful login.
    notification_preferences : UserNotificationPreferences
        Embedded notification configuration.
    device_tokens : list[DeviceToken]
        FCM/APNS tokens for push notifications.

    Notes
    -----
    - No email field by design (username-based auth)
    - Recovery code replaces email-based password recovery
    - Self-ownership pattern: owner_id = self.id after insert
    """

    # =========================================================================
    # CLASS CONFIGURATION
    # =========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - users are deactivated, not permanently removed."""

    # =========================================================================
    # AUTHENTICATION FIELDS
    # =========================================================================

    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=30,
            pattern=r"^[a-zA-Z0-9_]+$",
            description="Unique username (alphanumeric and underscores only)",
            examples=["john_doe", "alice123"],
        ),
    ]
    """
    User's unique login identifier.

    Must be 3-30 characters, alphanumeric and underscores only.
    Case-sensitive and unique across all users.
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
    Excluded from serialization via to_public_dict method.
    """

    recovery_code_hash: Annotated[
        str | None,
        Field(
            default=None,
            description="Bcrypt hash of 8-char recovery code",
        ),
    ]
    """
    Bcrypt hash of the recovery code.

    The recovery code is an 8-character alphanumeric string displayed
    ONCE at registration. User must save it for account recovery.
    When recovery is performed, a new code is generated.
    """

    # =========================================================================
    # PROFILE FIELDS
    # =========================================================================

    display_name: Annotated[
        str | None,
        Field(
            default=None,
            max_length=50,
            description="Display name for UI",
            examples=["John Doe", "Alice"],
        ),
    ]
    """
    Optional display name for UI.

    If not set, username is used as display name.
    Maximum 50 characters.
    """

    role: Annotated[
        UserRole,
        Field(
            default=UserRole.USER,
            description="User's system role",
            examples=[UserRole.USER, UserRole.ADMIN],
        ),
    ]
    """
    User's role determining their permissions.

    Default is USER. Can be elevated to ADMIN or SUPER_ADMIN
    by administrators with appropriate permissions.
    """

    preferred_color: Annotated[
        str | None,
        Field(
            default=None,
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Preferred color for avatar fallback (hex format)",
            examples=["#4F46E5", "#10B981"],
        ),
    ]
    """
    Preferred color for avatar fallback.

    Must be in hex format #RRGGBB (e.g., #4F46E5).
    Used to generate colored avatar with initials.
    """

    # =========================================================================
    # ACTIVITY FIELDS
    # =========================================================================

    last_login_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="Timestamp of last successful login",
        ),
    ]
    """
    Timestamp of user's last successful login.

    Updated each time user authenticates successfully.
    None if user has never logged in after registration.
    """

    # =========================================================================
    # NOTIFICATION FIELDS
    # =========================================================================

    notification_preferences: Annotated[
        UserNotificationPreferences,
        Field(
            default_factory=UserNotificationPreferences,
            description="User notification preferences",
        ),
    ]
    """
    User's notification configuration.

    Embedded document containing all notification preferences
    including default reminders, quiet hours, and channel settings.
    """

    device_tokens: Annotated[
        list[DeviceToken],
        Field(
            default_factory=list,
            description="FCM/APNS device tokens for push notifications",
        ),
    ]
    """
    List of registered device tokens.

    Each device the user has registered for push notifications
    is stored with its token, platform, and last update time.
    """

    # =========================================================================
    # VALIDATORS
    # =========================================================================

    @field_validator("preferred_color", mode="before")
    @classmethod
    def validate_hex_color(cls, value: str | None) -> str | None:
        """
        Validate and normalize preferred_color to uppercase hex format.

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
        """
        if value is None:
            return None

        if not match(r"^#[0-9A-Fa-f]{6}$", value):
            msg = "preferred_color must be in hex format #RRGGBB"
            raise ValueError(msg)

        return value.upper()

    @field_validator("last_login_at", mode="before")
    @classmethod
    def ensure_timezone_aware(cls, value: datetime | str | None) -> datetime | None:
        """
        Ensure datetime field is timezone-aware (UTC).

        When datetimes are retrieved from MongoDB, they may lose timezone
        information. This validator ensures they are always UTC-aware.

        Parameters
        ----------
        value : datetime | str | None
            The datetime value to validate.

        Returns
        -------
        datetime | None
            The datetime with UTC timezone, or None if input is None.
        """
        if value is None:
            return None

        if isinstance(value, str):
            value = datetime.fromisoformat(value)

        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value

    # =========================================================================
    # BEANIE SETTINGS
    # =========================================================================

    class Settings:
        """Beanie document settings for User collection."""

        name = "users"
        """MongoDB collection name."""

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("username", ASCENDING)], unique=True),
            IndexModel([("role", ASCENDING)]),
            IndexModel([("role", ASCENDING), ("is_active", ASCENDING)]),
        ]

    # =========================================================================
    # LIFECYCLE HOOKS
    # =========================================================================

    @before_event(Insert)
    async def _set_default_preferred_color(self) -> None:
        """Set default preferred color if not provided."""
        if self.preferred_color is None:
            self.preferred_color = "#E54646"

    @after_event(Insert)
    async def _set_self_ownership(self) -> None:
        """
        Set user as their own owner after insert.

        Implements the self-ownership pattern where users manage
        their own profiles while tracking who created the account.
        """
        if self.id is not None and self.owner_id != self.id:
            self.owner_id = self.id
            await self.save()

    # =========================================================================
    # INSTANCE METHODS - AUTHENTICATION
    # =========================================================================

    async def update_last_login(self) -> None:
        """
        Update the last login timestamp to current time.

        Should be called after successful authentication.
        """
        self.last_login_at = datetime.now(UTC)
        await self.save()

    # =========================================================================
    # INSTANCE METHODS - PROFILE
    # =========================================================================

    @property
    def display_name_or_username(self) -> str:
        """
        Get display name or fall back to username.

        Returns
        -------
        str
            The display_name if set, otherwise username.
        """
        return self.display_name or self.username

    @property
    def initials(self) -> str:
        """
        Get user's initials for avatar fallback.

        Returns
        -------
        str
            1-2 character initials based on display_name or username.
        """
        name = self.display_name or self.username
        parts = name.split()
        min_parts_for_two_initials = 2

        if len(parts) >= min_parts_for_two_initials:
            return f"{parts[0][0]}{parts[1][0]}".upper()

        return name[:2].upper()

    # =========================================================================
    # INSTANCE METHODS - ROLE CHECKS
    # =========================================================================

    def is_admin(self) -> bool:
        """
        Check if user has admin privileges.

        Returns
        -------
        bool
            True if user is ADMIN or SUPER_ADMIN.
        """
        return self.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN)

    def is_super_admin(self) -> bool:
        """
        Check if user is a super administrator.

        Returns
        -------
        bool
            True if user is SUPER_ADMIN.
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
        """
        role_hierarchy = {
            UserRole.USER: 0,
            UserRole.ADMIN: 1,
            UserRole.SUPER_ADMIN: 2,
        }
        return role_hierarchy[self.role] >= role_hierarchy[role]

    # =========================================================================
    # INSTANCE METHODS - DEVICE TOKENS
    # =========================================================================

    async def add_device_token(self, token: str, platform: DevicePlatform) -> None:
        """
        Add or update a device token for push notifications.

        If a token with the same value exists, its platform and timestamp
        are updated. Otherwise, a new token entry is added.

        Parameters
        ----------
        token : str
            The FCM or APNS token string.
        platform : DevicePlatform
            The platform type (android, ios, web, desktop).
        """
        now = datetime.now(UTC)

        for existing in self.device_tokens:
            if existing.token == token:
                existing.platform = platform
                existing.updated_at = now
                await self.save()
                return

        self.device_tokens.append(DeviceToken(token=token, platform=platform, updated_at=now))
        await self.save()

    async def remove_device_token(self, token: str) -> None:
        """
        Remove a device token.

        Parameters
        ----------
        token : str
            The token string to remove.
        """
        self.device_tokens = [dt for dt in self.device_tokens if dt.token != token]
        await self.save()

    # =========================================================================
    # CLASS METHODS - QUERIES
    # =========================================================================

    @classmethod
    async def find_by_username(cls, username: str) -> Self | None:
        """
        Find an active user by username.

        Parameters
        ----------
        username : str
            The username to search for.

        Returns
        -------
        Self | None
            The user if found and active, None otherwise.
        """
        return await cls.find_one(
            cls.username == username,
            cls.is_active == True,  # noqa: E712
        )

    @classmethod
    async def username_exists(cls, username: str) -> bool:
        """
        Check if a username is already taken.

        Checks all users including soft-deleted ones to prevent
        username reuse.

        Parameters
        ----------
        username : str
            The username to check.

        Returns
        -------
        bool
            True if username is already in use.
        """
        user = await cls.find_one(cls.username == username)
        return user is not None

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
        """
        query: dict[str, Any] = {"role": role}

        if not include_deleted:
            query["is_active"] = True

        return await cls.find(query).to_list()

    # =========================================================================
    # INSTANCE METHODS - SERIALIZATION
    # =========================================================================

    def to_public_dict(
        self,
        exclude_fields: set[str] | None = None,
    ) -> dict[str, Any]:
        """
        Convert user to a dictionary safe for API responses.

        Automatically excludes sensitive fields like hashed_password
        and recovery_code_hash.

        Parameters
        ----------
        exclude_fields : set[str] | None, optional
            Additional field names to exclude from the output.

        Returns
        -------
        dict[str, Any]
            Dictionary representation safe for API responses.
        """
        sensitive_fields = {"hashed_password", "recovery_code_hash"}

        if exclude_fields:
            sensitive_fields = sensitive_fields.union(exclude_fields)

        return super().to_public_dict(exclude_fields=sensitive_fields)
