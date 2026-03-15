"""
Event-related fixtures for testing.

This module provides fixtures for creating Event instances and related test data.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from beanie import PydanticObjectId

from app.models.event import Event, EventStatus, NotifRule, RecurrenceFrequency, RecurrenceRule
from app.models.group import Group
from app.models.group_membership import GroupMembership, MembershipStatus
from app.models.user import User
from app.schemas.event_schemas import EventCreate, EventUpdate


# =============================================================================
# DATA FIXTURES
# =============================================================================


@pytest.fixture
def sample_event_data() -> dict:
    """
    Create sample event data dictionary for testing.

    Returns
    -------
    dict
        Dictionary with valid event data.
    """
    now = datetime.now(UTC)
    return {
        "title": "Test Event",
        "description": "A test event description",
        "start_datetime": now + timedelta(days=1),
        "end_datetime": now + timedelta(days=1, hours=2),
        "all_day": False,
        "location": "Test Location",
        "color": "#A8D8EA",
        "status": EventStatus.CONFIRMED,
    }


@pytest.fixture
def sample_event_create(sample_event_data: dict) -> EventCreate:
    """
    Create an EventCreate schema for testing (without group, for schema tests).

    Parameters
    ----------
    sample_event_data : dict
        Base event data.

    Returns
    -------
    EventCreate
        Valid EventCreate schema instance (no groups).

    Note
    ----
    This fixture creates an EventCreate without groups. For service-level tests
    that require group validation, use `sample_event_create_with_group` instead.
    """
    return EventCreate(**sample_event_data)


@pytest.fixture
def sample_event_create_with_group_factory(sample_event_data: dict):
    """
    Factory fixture to create EventCreate with a valid group.

    Parameters
    ----------
    sample_event_data : dict
        Base event data.

    Returns
    -------
    Callable
        Factory function that accepts a group_public_id.
    """

    def _create(group_public_id: str) -> EventCreate:
        return EventCreate(
            **sample_event_data,
            invited_groups=[group_public_id],
        )

    return _create


@pytest.fixture
def sample_event_update() -> EventUpdate:
    """
    Create an EventUpdate schema for testing.

    Returns
    -------
    EventUpdate
        Valid EventUpdate schema instance with partial data.
    """
    return EventUpdate(
        title="Updated Event Title",
        description="Updated description",
    )


@pytest.fixture
def sample_recurrence_rule() -> RecurrenceRule:
    """
    Create a sample recurrence rule for testing.

    Returns
    -------
    RecurrenceRule
        Weekly recurrence on Monday and Wednesday.
    """
    return RecurrenceRule(
        frequency=RecurrenceFrequency.WEEKLY,
        interval=1,
        days_of_week=[0, 2],  # Monday, Wednesday
    )


@pytest.fixture
def sample_notification_rules() -> list[NotifRule]:
    """
    Create sample notification rules for testing.

    Returns
    -------
    list[NotifRule]
        List of notification rules.
    """
    return [
        NotifRule(offset_minutes=15, target="all"),
        NotifRule(offset_minutes=60, target="all"),
    ]


# =============================================================================
# DATABASE FIXTURES
# =============================================================================


@pytest_asyncio.fixture
async def test_user(
    init_test_db: None,
    hashed_password: str,
) -> User:
    """
    Create a test user in the database.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    hashed_password : str
        Hashed password for the user.

    Returns
    -------
    User
        Created test user.
    """
    user = User(
        email="testuser@example.com",
        username="testuser",
        hashed_password=hashed_password,
        created_by=PydanticObjectId(),
    )
    await user.insert()
    # Set self-ownership
    user.owner_id = user.id
    user.created_by = user.id
    await user.save()
    return user


@pytest_asyncio.fixture
async def other_user(
    init_test_db: None,
    hashed_password: str,
) -> User:
    """
    Create another test user in the database.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    hashed_password : str
        Hashed password for the user.

    Returns
    -------
    User
        Created second test user.
    """
    user = User(
        email="otheruser@example.com",
        username="otheruser",
        hashed_password=hashed_password,
        created_by=PydanticObjectId(),
    )
    await user.insert()
    user.owner_id = user.id
    user.created_by = user.id
    await user.save()
    return user


@pytest_asyncio.fixture
async def test_group(
    init_test_db: None,
    test_user: User,
) -> Group:
    """
    Create a test group in the database.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    test_user : User
        Owner of the group.

    Returns
    -------
    Group
        Created test group.
    """
    group = Group(
        name="Test Group",
        description="A test group",
        color="#FFD6A5",
        created_by=test_user.id,
        owner_id=test_user.id,
    )
    await group.insert()
    return group


@pytest_asyncio.fixture
async def test_group_membership(
    init_test_db: None,
    test_user: User,
    test_group: Group,
) -> GroupMembership:
    """
    Create a group membership for test_user in test_group.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    test_user : User
        User to add to group.
    test_group : Group
        Group to add user to.

    Returns
    -------
    GroupMembership
        Created membership.
    """
    membership = GroupMembership(
        user_id=test_user.id,
        group_id=test_group.id,
        status=MembershipStatus.ACTIVE,
        created_by=test_user.id,
        owner_id=test_user.id,
    )
    await membership.insert()
    return membership


@pytest_asyncio.fixture
async def sample_event(
    init_test_db: None,
    test_user: User,
    sample_event_data: dict,
) -> Event:
    """
    Create a sample event in the database.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    test_user : User
        Owner of the event.
    sample_event_data : dict
        Event data.

    Returns
    -------
    Event
        Created event.
    """
    event = Event(
        **sample_event_data,
        created_by=test_user.id,
        owner_id=test_user.id,
    )
    await event.insert()
    return event


@pytest_asyncio.fixture
async def sample_event_with_invites(
    init_test_db: None,
    test_user: User,
    other_user: User,
    test_group: Group,
    sample_event_data: dict,
) -> Event:
    """
    Create an event with invited users and groups.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    test_user : User
        Owner of the event.
    other_user : User
        User to invite.
    test_group : Group
        Group to invite.
    sample_event_data : dict
        Event data.

    Returns
    -------
    Event
        Created event with invitations.
    """
    event = Event(
        **sample_event_data,
        invited_users=[str(other_user.public_id)],
        invited_groups=[str(test_group.public_id)],
        created_by=test_user.id,
        owner_id=test_user.id,
    )
    await event.insert()
    return event


@pytest_asyncio.fixture
async def multiple_events(
    init_test_db: None,
    test_user: User,
) -> list[Event]:
    """
    Create multiple events for pagination testing.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    test_user : User
        Owner of the events.

    Returns
    -------
    list[Event]
        List of 5 created events.
    """
    events = []
    now = datetime.now(UTC)

    for i in range(5):
        event = Event(
            title=f"Event {i + 1}",
            description=f"Description {i + 1}",
            start_datetime=now + timedelta(days=i),
            end_datetime=now + timedelta(days=i, hours=1),
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()
        events.append(event)

    return events
