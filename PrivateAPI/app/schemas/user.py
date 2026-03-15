"""
User schemas for Kifekwa API.

This module contains Pydantic schemas for user-related API requests
and responses, including notification preferences and device tokens.
"""

from __future__ import annotations

from datetime import datetime, time
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.user import DevicePlatform, UserRole

# =============================================================================
# NOTIFICATION PREFERENCE SCHEMAS
# =============================================================================


class NotifChannelsSchema(BaseModel):
    """
    Notification delivery channels configuration.

    Attributes
    ----------
    push : bool
        Enable FCM push notifications.
    in_app : bool
        Enable in-app notifications.
    email : bool
        Enable email notifications (future).
    """

    push: bool = Field(default=True, description="Enable FCM push notifications")
    in_app: bool = Field(default=True, description="Enable in-app notifications")
    email: bool = Field(default=False, description="Enable email notifications")

    model_config = {"from_attributes": True}


class QuietHoursSchema(BaseModel):
    """
    Do not disturb time range.

    Attributes
    ----------
    start : time
        Start time of quiet period (HH:MM).
    end : time
        End time of quiet period (HH:MM).
    """

    start: time = Field(description="Start time of quiet period")
    end: time = Field(description="End time of quiet period")

    model_config = {"from_attributes": True}


class TimeReminderSchema(BaseModel):
    """
    Fixed-time reminder configuration.

    Attributes
    ----------
    reminder_time : time
        Time of day for reminder (HH:MM).
    days_before : int
        Days before event (0 = day of event).
    """

    reminder_time: time = Field(
        description="Time of day for reminder",
        alias="time",
    )
    days_before: int = Field(default=0, ge=0, description="Days before event")

    model_config = {"from_attributes": True, "populate_by_name": True}


class UserNotificationPreferencesSchema(BaseModel):
    """
    User's notification preferences (read response).

    Attributes
    ----------
    enabled : bool
        Master notification switch.
    default_reminders : list[int]
        Default reminder times in minutes before event.
    custom_time_reminders : list[TimeReminderSchema]
        Fixed-time reminder configurations.
    quiet_hours : QuietHoursSchema | None
        Do not disturb configuration.
    channels : NotifChannelsSchema
        Notification channel preferences.
    """

    enabled: bool = Field(default=True, description="Master notification switch")
    default_reminders: list[int] = Field(
        default_factory=lambda: [15, 60],
        description="Reminder times in minutes before event",
    )
    custom_time_reminders: list[TimeReminderSchema] = Field(
        default_factory=list,
        description="Fixed-time reminders",
    )
    quiet_hours: QuietHoursSchema | None = Field(
        default=None,
        description="Do not disturb configuration",
    )
    channels: NotifChannelsSchema = Field(
        default_factory=NotifChannelsSchema,
        description="Channel preferences",
    )

    model_config = {"from_attributes": True}


class UserNotificationPreferencesUpdate(BaseModel):
    """
    Partial update schema for notification preferences.

    All fields are optional to allow partial updates via PATCH.
    """

    enabled: bool | None = Field(default=None, description="Master notification switch")
    default_reminders: list[int] | None = Field(
        default=None,
        description="Reminder times in minutes before event",
    )
    custom_time_reminders: list[TimeReminderSchema] | None = Field(
        default=None,
        description="Fixed-time reminders",
    )
    quiet_hours: QuietHoursSchema | None = Field(
        default=None,
        description="Do not disturb configuration",
    )
    channels: NotifChannelsSchema | None = Field(
        default=None,
        description="Channel preferences",
    )


# =============================================================================
# DEVICE TOKEN SCHEMAS
# =============================================================================


class DeviceTokenRequest(BaseModel):
    """
    Request schema for registering a device token.

    Attributes
    ----------
    token : str
        The FCM or APNS token string.
    platform : DevicePlatform
        The device platform type.
    """

    token: str = Field(
        min_length=1,
        description="FCM or APNS token string",
    )
    platform: DevicePlatform = Field(description="Device platform type")


class DeviceTokenResponse(BaseModel):
    """
    Response schema for device token information.

    Attributes
    ----------
    token : str
        The FCM or APNS token string.
    platform : DevicePlatform
        The device platform type.
    updated_at : datetime
        When this token was last registered.
    """

    token: str = Field(description="FCM or APNS token string")
    platform: DevicePlatform = Field(description="Device platform type")
    updated_at: datetime = Field(description="Last registration timestamp")

    model_config = {"from_attributes": True}


# =============================================================================
# USER RESPONSE SCHEMAS
# =============================================================================


class UserPublicResponse(BaseModel):
    """
    Public user information visible to other users.

    Contains only non-sensitive information that can be shared
    with other users in the system.

    Attributes
    ----------
    public_id : UUID
        User's public identifier.
    username : str
        User's username.
    display_name : str | None
        User's display name.
    preferred_color : str | None
        User's preferred avatar color.
    created_at : datetime
        Account creation timestamp.
    """

    public_id: UUID = Field(description="User's public identifier")
    username: str = Field(description="Username")
    display_name: str | None = Field(default=None, description="Display name")
    preferred_color: str | None = Field(default=None, description="Avatar color")
    created_at: datetime = Field(description="Account creation timestamp")

    model_config = {"from_attributes": True}


class UserMeResponse(BaseModel):
    """
    Full user information for the authenticated user.

    Contains all user data including notification preferences,
    returned when user fetches their own profile.

    Attributes
    ----------
    public_id : UUID
        User's public identifier.
    username : str
        User's username.
    display_name : str | None
        User's display name.
    role : UserRole
        User's system role.
    preferred_color : str | None
        User's preferred avatar color.
    notification_preferences : UserNotificationPreferencesSchema
        User's notification configuration.
    created_at : datetime
        Account creation timestamp.
    updated_at : datetime
        Last update timestamp.
    last_login_at : datetime | None
        Last login timestamp.
    """

    public_id: UUID = Field(description="User's public identifier")
    username: str = Field(description="Username")
    display_name: str | None = Field(default=None, description="Display name")
    role: UserRole = Field(description="System role")
    preferred_color: str | None = Field(default=None, description="Avatar color")
    notification_preferences: UserNotificationPreferencesSchema = Field(
        description="Notification preferences"
    )
    created_at: datetime = Field(description="Account creation timestamp")
    updated_at: datetime = Field(description="Last update timestamp")
    last_login_at: datetime | None = Field(
        default=None,
        description="Last login timestamp",
    )

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    """
    Request schema for updating user profile.

    All fields are optional to allow partial updates via PATCH.

    Attributes
    ----------
    display_name : str | None
        New display name.
    preferred_color : str | None
        New preferred avatar color (hex format).
    """

    display_name: str | None = Field(
        default=None,
        max_length=50,
        description="Display name",
    )
    preferred_color: str | None = Field(
        default=None,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Avatar color in hex format (#RRGGBB)",
    )
