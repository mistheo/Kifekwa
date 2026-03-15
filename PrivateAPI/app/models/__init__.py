"""Models package for kifekwa framework."""

from app.models.base import BaseFastForgeDocument
from app.models.event import (
    Event,
    EventStatus,
    MonthlyMode,
    NotifRule,
    RecurrenceFrequency,
    RecurrenceRule,
)
from app.models.group import Group
from app.models.period import Period, PeriodCategory
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.models.user import (
    DevicePlatform,
    DeviceToken,
    NotifChannels,
    QuietHours,
    TimeReminder,
    User,
    UserNotificationPreferences,
    UserRole,
)

__all__ = [
    "BaseFastForgeDocument",
    "DevicePlatform",
    "DeviceToken",
    "Event",
    "EventStatus",
    "Group",
    "GroupMembership",
    "GroupRole",
    "MembershipStatus",
    "MonthlyMode",
    "NotifChannels",
    "NotifRule",
    "Period",
    "PeriodCategory",
    "QuietHours",
    "RecurrenceFrequency",
    "RecurrenceRule",
    "TimeReminder",
    "User",
    "UserNotificationPreferences",
    "UserRole",
]
