"""
Unit tests for EventService.

This module contains comprehensive tests for the EventService class,
covering CRUD operations, permission checks, filtering, and pagination.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.event import (
    Event,
    EventOccurrenceOverride,
    EventStatus,
    NotifRule,
    RecurrenceFrequency,
    RecurrenceRule,
)
from app.models.group import Group
from app.models.group_membership import GroupMembership
from app.models.user import User
from app.schemas.event_schemas import EventCreate, EventUpdate, OccurrenceOverrideRequest
from app.services.event_service import EventService


# =============================================================================
# CREATE TESTS
# =============================================================================


class TestEventServiceCreate:
    """Tests for EventService.create() method."""

    @pytest.mark.asyncio
    async def test_create_event_success(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_event_create_with_group_factory,
    ) -> None:
        """Test successful event creation with basic data."""
        event_create = sample_event_create_with_group_factory(
            str(test_group.public_id)
        )
        response = await EventService.create(event_create, test_user.id)

        assert response.title == event_create.title
        assert response.description == event_create.description
        assert response.start_datetime == event_create.start_datetime
        assert response.end_datetime == event_create.end_datetime
        assert response.status == EventStatus.CONFIRMED
        assert response.id is not None
        assert str(test_group.public_id) in response.invited_groups

    @pytest.mark.asyncio
    async def test_create_event_with_all_fields(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test event creation with all optional fields populated."""
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Full Event",
            description="A fully populated event",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=3),
            all_day=False,
            location="Conference Room B",
            color="#FFD6A5",
            status=EventStatus.TENTATIVE,
            invited_users=[str(other_user.public_id)],
            invited_groups=[str(test_group.public_id)],
        )

        response = await EventService.create(event_data, test_user.id)

        assert response.title == "Full Event"
        assert response.location == "Conference Room B"
        assert response.color == "#FFD6A5"
        assert response.status == EventStatus.TENTATIVE
        assert response.invited_users == [str(other_user.public_id)]
        assert response.invited_groups == [str(test_group.public_id)]

    @pytest.mark.asyncio
    async def test_create_event_with_recurrence(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_recurrence_rule: RecurrenceRule,
    ) -> None:
        """Test event creation with recurrence rule."""
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Recurring Event",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            recurrence=sample_recurrence_rule,
            invited_groups=[str(test_group.public_id)],
        )

        response = await EventService.create(event_data, test_user.id)

        assert response.recurrence is not None
        assert response.recurrence.frequency == RecurrenceFrequency.WEEKLY
        assert response.recurrence.days_of_week == [0, 2]

    @pytest.mark.asyncio
    async def test_create_event_with_notifications(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_notification_rules: list[NotifRule],
    ) -> None:
        """Test event creation with notification rules."""
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Event with Notifications",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            notification_rules=sample_notification_rules,
            invited_groups=[str(test_group.public_id)],
        )

        response = await EventService.create(event_data, test_user.id)

        assert len(response.notification_rules) == 2
        assert response.notification_rules[0].offset_minutes == 15
        assert response.notification_rules[1].offset_minutes == 60


# =============================================================================
# GET TESTS
# =============================================================================


class TestEventServiceGet:
    """Tests for EventService.get() method."""

    @pytest.mark.asyncio
    async def test_get_event_by_owner(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test that owner can retrieve their event."""
        event = await EventService.get(sample_event.public_id, test_user.id)

        assert event.id == sample_event.id
        assert event.title == sample_event.title

    @pytest.mark.asyncio
    async def test_get_event_by_invited_user(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_event_with_invites: Event,
    ) -> None:
        """Test that invited user can retrieve the event."""
        event = await EventService.get(
            sample_event_with_invites.public_id, other_user.id
        )

        assert event.id == sample_event_with_invites.id

    @pytest.mark.asyncio
    async def test_get_event_by_group_member(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        test_group: Group,
        sample_event_data: dict,
    ) -> None:
        """Test that group member can retrieve event invited to their group."""
        # Create membership for other_user in test_group
        membership = GroupMembership(
            user_id=other_user.id,
            group_id=test_group.id,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await membership.insert()

        # Create event with group invitation
        event = Event(
            **sample_event_data,
            invited_groups=[str(test_group.public_id)],
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # other_user should be able to access via group membership
        result = await EventService.get(event.public_id, other_user.id)
        assert result.id == event.id

    @pytest.mark.asyncio
    async def test_get_event_not_found(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test 404 error when event doesn't exist."""
        fake_id = uuid4()

        with pytest.raises(HTTPException) as exc_info:
            await EventService.get(fake_id, test_user.id)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_get_event_forbidden(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_event: Event,
    ) -> None:
        """Test 403 error when user has no permission to view."""
        with pytest.raises(HTTPException) as exc_info:
            await EventService.get(sample_event.public_id, other_user.id)

        assert exc_info.value.status_code == 403
        assert "permission" in exc_info.value.detail.lower()


# =============================================================================
# LIST TESTS
# =============================================================================


class TestEventServiceList:
    """Tests for EventService.list_events() method."""

    @pytest.mark.asyncio
    async def test_list_events_owner_only(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test listing events shows user's own events."""
        response = await EventService.list_events(test_user.id)

        assert response.metadata["total"] >= 1
        event_ids = [item.id for item in response.items]
        assert str(sample_event.public_id) in event_ids

    @pytest.mark.asyncio
    async def test_list_events_with_invited(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_event_with_invites: Event,
    ) -> None:
        """Test that invited user sees events in their list."""
        response = await EventService.list_events(other_user.id)

        event_ids = [item.id for item in response.items]
        assert str(sample_event_with_invites.public_id) in event_ids

    @pytest.mark.asyncio
    async def test_list_events_filter_date_range(
        self,
        init_test_db: None,
        test_user: User,
        multiple_events: list[Event],
    ) -> None:
        """Test filtering events by date range."""
        now = datetime.now(UTC)
        # Filter to get only events in next 2 days
        start_date = now
        end_date = now + timedelta(days=2)

        response = await EventService.list_events(
            test_user.id,
            start_date=start_date,
            end_date=end_date,
        )

        # Should only get events within range
        for item in response.items:
            assert item.start_datetime >= start_date
            assert item.start_datetime <= end_date

    @pytest.mark.asyncio
    async def test_list_events_filter_group(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        sample_event_with_invites: Event,
    ) -> None:
        """Test filtering events by group."""
        response = await EventService.list_events(
            test_user.id,
            group_id=test_group.public_id,
        )

        # All returned events should have this group in invited_groups
        for item in response.items:
            assert str(test_group.public_id) in item.invited_groups

    @pytest.mark.asyncio
    async def test_list_events_pagination(
        self,
        init_test_db: None,
        test_user: User,
        multiple_events: list[Event],
    ) -> None:
        """Test pagination works correctly."""
        # Get first page with limit 2
        response = await EventService.list_events(
            test_user.id,
            page=1,
            limit=2,
        )

        assert len(response.items) == 2
        assert response.metadata["page"] == 1
        assert response.metadata["limit"] == 2
        assert response.metadata["total"] >= 5
        assert response.metadata["pages"] >= 3

        # Get second page
        response2 = await EventService.list_events(
            test_user.id,
            page=2,
            limit=2,
        )

        assert len(response2.items) == 2
        assert response2.metadata["page"] == 2

        # Ensure different events on different pages
        page1_ids = {item.id for item in response.items}
        page2_ids = {item.id for item in response2.items}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_list_events_empty(
        self,
        init_test_db: None,
        other_user: User,
    ) -> None:
        """Test listing when user has no events."""
        response = await EventService.list_events(other_user.id)

        assert response.metadata["total"] == 0
        assert len(response.items) == 0


# =============================================================================
# UPDATE TESTS
# =============================================================================


class TestEventServiceUpdate:
    """Tests for EventService.update() method."""

    @pytest.mark.asyncio
    async def test_update_event_by_owner(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
        sample_event_update: EventUpdate,
    ) -> None:
        """Test that owner can update their event."""
        response = await EventService.update(
            sample_event.public_id,
            sample_event_update,
            test_user.id,
        )

        assert response.title == "Updated Event Title"
        assert response.description == "Updated description"

    @pytest.mark.asyncio
    async def test_update_event_partial(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test partial update only modifies specified fields."""
        original_description = sample_event.description
        update = EventUpdate(title="Only Title Changed")

        response = await EventService.update(
            sample_event.public_id,
            update,
            test_user.id,
        )

        assert response.title == "Only Title Changed"
        assert response.description == original_description

    @pytest.mark.asyncio
    async def test_update_event_forbidden(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_event: Event,
    ) -> None:
        """Test 403 error when non-owner tries to update."""
        update = EventUpdate(title="Attempted Update")

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update(
                sample_event.public_id,
                update,
                other_user.id,
            )

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_update_event_invalid_dates(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test 400 error when updating start_datetime to after end_datetime."""
        # Update only start_datetime to be after the existing end_datetime
        # This will make end <= start when combined with existing data
        update = EventUpdate(
            start_datetime=sample_event.end_datetime + timedelta(hours=1),
        )

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update(
                sample_event.public_id,
                update,
                test_user.id,
            )

        assert exc_info.value.status_code == 400
        assert "after" in exc_info.value.detail.lower()


# =============================================================================
# DELETE TESTS
# =============================================================================


class TestEventServiceDelete:
    """Tests for EventService.delete() method."""

    @pytest.mark.asyncio
    async def test_delete_event_by_owner(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test that owner can soft delete their event."""
        await EventService.delete(sample_event.public_id, test_user.id)

        # Verify soft delete - event should still exist but be inactive
        event = await Event.get(sample_event.id)
        assert event is not None
        assert event.is_active is False
        assert event.deleted_at is not None
        assert event.deleted_by == test_user.id

    @pytest.mark.asyncio
    async def test_delete_event_forbidden(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_event: Event,
    ) -> None:
        """Test 403 error when non-owner tries to delete."""
        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete(sample_event.public_id, other_user.id)

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_event_not_found(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test 404 error when deleting non-existent event."""
        fake_id = uuid4()

        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete(fake_id, test_user.id)

        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_deleted_event_not_in_list(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test that deleted events don't appear in list."""
        # Delete the event
        await EventService.delete(sample_event.public_id, test_user.id)

        # List should not include deleted event
        response = await EventService.list_events(test_user.id)

        event_ids = [item.id for item in response.items]
        assert str(sample_event.public_id) not in event_ids


# =============================================================================
# HELPER METHOD TESTS
# =============================================================================


class TestEventServiceHelpers:
    """Tests for EventService helper methods."""

    @pytest.mark.asyncio
    async def test_can_view_event_owner(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test _can_view_event returns True for owner."""
        can_view = await EventService._can_view_event(sample_event, test_user.id)
        assert can_view is True

    @pytest.mark.asyncio
    async def test_can_view_event_invited_user(
        self,
        init_test_db: None,
        other_user: User,
        sample_event_with_invites: Event,
    ) -> None:
        """Test _can_view_event returns True for invited user."""
        can_view = await EventService._can_view_event(
            sample_event_with_invites, other_user.id
        )
        assert can_view is True

    @pytest.mark.asyncio
    async def test_can_view_event_no_permission(
        self,
        init_test_db: None,
        other_user: User,
        sample_event: Event,
    ) -> None:
        """Test _can_view_event returns False when no permission."""
        can_view = await EventService._can_view_event(sample_event, other_user.id)
        assert can_view is False

    @pytest.mark.asyncio
    async def test_to_response_conversion(
        self,
        init_test_db: None,
        sample_event: Event,
    ) -> None:
        """Test _to_response correctly converts Event to EventResponse."""
        response = EventService._to_response(sample_event)

        assert response.id == str(sample_event.public_id)
        assert response.title == sample_event.title
        assert response.description == sample_event.description
        assert response.start_datetime == sample_event.start_datetime
        assert response.end_datetime == sample_event.end_datetime
        assert response.status == sample_event.status


# =============================================================================
# GROUP VALIDATION TESTS
# =============================================================================


class TestEventServiceGroupValidation:
    """Tests for EventService group validation logic."""

    @pytest.mark.asyncio
    async def test_create_event_without_groups_fails(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test that creating an event without groups raises 400."""
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Event Without Groups",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            invited_groups=[],
        )

        with pytest.raises(HTTPException) as exc_info:
            await EventService.create(event_data, test_user.id)

        assert exc_info.value.status_code == 400
        assert "at least one group" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_create_event_with_nonexistent_group_fails(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test that creating an event with non-existent group raises 400."""
        now = datetime.now(UTC)
        fake_group_id = str(uuid4())
        event_data = EventCreate(
            title="Event With Fake Group",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            invited_groups=[str(test_group.public_id), fake_group_id],
        )

        with pytest.raises(HTTPException) as exc_info:
            await EventService.create(event_data, test_user.id)

        assert exc_info.value.status_code == 400
        assert "do not exist" in exc_info.value.detail.lower()
        assert fake_group_id in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_create_event_not_member_of_group_fails(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test that creating event for group user is not member of fails."""
        # other_user is NOT a member of test_group
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Event For Group Not Member Of",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            invited_groups=[str(test_group.public_id)],
        )

        with pytest.raises(HTTPException) as exc_info:
            await EventService.create(event_data, other_user.id)

        assert exc_info.value.status_code == 400
        assert "not a member" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_create_event_with_valid_group_succeeds(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test successful event creation with valid group."""
        now = datetime.now(UTC)
        event_data = EventCreate(
            title="Event With Valid Group",
            start_datetime=now + timedelta(days=1),
            end_datetime=now + timedelta(days=1, hours=1),
            invited_groups=[str(test_group.public_id)],
        )

        response = await EventService.create(event_data, test_user.id)

        assert response.title == "Event With Valid Group"
        assert response.invited_groups == [str(test_group.public_id)]

    @pytest.mark.asyncio
    async def test_update_event_removing_all_groups_fails(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_event_data: dict,
    ) -> None:
        """Test that updating event to have no groups raises 400."""
        # Create event with group
        event = Event(
            **sample_event_data,
            invited_groups=[str(test_group.public_id)],
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Try to update with empty groups
        update = EventUpdate(invited_groups=[])

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update(event.public_id, update, test_user.id)

        assert exc_info.value.status_code == 400
        assert "at least one group" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_update_event_to_nonmember_group_fails(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_event_data: dict,
    ) -> None:
        """Test updating event to group user is not member of fails."""
        # Create another group that test_user is NOT a member of
        other_group = Group(
            name="Other Group",
            description="A group test_user is not in",
            created_by=other_user.id,
            owner_id=other_user.id,
        )
        await other_group.insert()

        # Create event with test_group
        event = Event(
            **sample_event_data,
            invited_groups=[str(test_group.public_id)],
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Try to update to other_group
        update = EventUpdate(invited_groups=[str(other_group.public_id)])

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update(event.public_id, update, test_user.id)

        assert exc_info.value.status_code == 400
        assert "not a member" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_update_event_groups_valid_succeeds(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
        sample_event_data: dict,
    ) -> None:
        """Test updating event groups with valid groups succeeds."""
        # Create a second group and membership for test_user
        second_group = Group(
            name="Second Group",
            description="Another group for test_user",
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await second_group.insert()
        second_membership = GroupMembership(
            user_id=test_user.id,
            group_id=second_group.id,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await second_membership.insert()

        # Create event with test_group
        event = Event(
            **sample_event_data,
            invited_groups=[str(test_group.public_id)],
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Update to second_group
        update = EventUpdate(invited_groups=[str(second_group.public_id)])

        response = await EventService.update(event.public_id, update, test_user.id)

        assert response.invited_groups == [str(second_group.public_id)]


class TestEventServiceValidationHelpers:
    """Tests for EventService validation helper methods."""

    @pytest.mark.asyncio
    async def test_validate_groups_exist_all_exist(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
    ) -> None:
        """Test _validate_groups_exist with all existing groups."""
        existing, non_existing = await EventService._validate_groups_exist(
            [str(test_group.public_id)]
        )

        assert str(test_group.public_id) in existing
        assert len(non_existing) == 0

    @pytest.mark.asyncio
    async def test_validate_groups_exist_some_missing(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
    ) -> None:
        """Test _validate_groups_exist with some non-existent groups."""
        fake_id = str(uuid4())
        existing, non_existing = await EventService._validate_groups_exist(
            [str(test_group.public_id), fake_id]
        )

        assert str(test_group.public_id) in existing
        assert fake_id in non_existing

    @pytest.mark.asyncio
    async def test_validate_groups_exist_empty_list(
        self,
        init_test_db: None,
    ) -> None:
        """Test _validate_groups_exist with empty list."""
        existing, non_existing = await EventService._validate_groups_exist([])

        assert existing == []
        assert non_existing == []

    @pytest.mark.asyncio
    async def test_validate_groups_exist_invalid_uuid(
        self,
        init_test_db: None,
    ) -> None:
        """Test _validate_groups_exist with invalid UUID format."""
        existing, non_existing = await EventService._validate_groups_exist(
            ["not-a-valid-uuid"]
        )

        assert len(existing) == 0
        assert "not-a-valid-uuid" in non_existing

    @pytest.mark.asyncio
    async def test_validate_user_membership_is_member(
        self,
        init_test_db: None,
        test_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test _validate_user_group_membership when user is member."""
        member_of, not_member_of = await EventService._validate_user_group_membership(
            test_user.id, [str(test_group.public_id)]
        )

        assert str(test_group.public_id) in member_of
        assert len(not_member_of) == 0

    @pytest.mark.asyncio
    async def test_validate_user_membership_not_member(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        test_group: Group,
        test_group_membership: GroupMembership,
    ) -> None:
        """Test _validate_user_group_membership when user is not member."""
        # other_user is not a member of test_group
        member_of, not_member_of = await EventService._validate_user_group_membership(
            other_user.id, [str(test_group.public_id)]
        )

        assert len(member_of) == 0
        assert str(test_group.public_id) in not_member_of

    @pytest.mark.asyncio
    async def test_validate_user_membership_empty_list(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test _validate_user_group_membership with empty list."""
        member_of, not_member_of = await EventService._validate_user_group_membership(
            test_user.id, []
        )

        assert member_of == []
        assert not_member_of == []


# =============================================================================
# OCCURRENCE OPERATION TESTS
# =============================================================================


class TestEventServiceUpdateOccurrence:
    """Tests for EventService.update_occurrence() method."""

    @pytest.mark.asyncio
    async def test_update_occurrence_success(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test successful occurrence update."""
        # Create recurring event
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Update a specific occurrence
        occurrence_date = date(2026, 3, 17)  # A Monday
        override = OccurrenceOverrideRequest(
            title="Special Meeting",
            location="Board Room",
        )

        response = await EventService.update_occurrence(
            event.public_id,
            occurrence_date,
            override,
            test_user.id,
        )

        # Verify override was stored
        date_key = occurrence_date.isoformat()
        assert date_key in response.overrides
        assert response.overrides[date_key].title == "Special Meeting"
        assert response.overrides[date_key].location == "Board Room"

    @pytest.mark.asyncio
    async def test_update_occurrence_merge_existing(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test updating an occurrence that already has an override."""
        occurrence_date = date(2026, 3, 17)
        date_key = occurrence_date.isoformat()

        # Create recurring event with existing override
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            overrides={
                date_key: EventOccurrenceOverride(
                    title="Initial Title",
                    color="#FFFFFF",
                )
            },
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Update the same occurrence with new data
        override = OccurrenceOverrideRequest(
            title="Updated Title",
            location="New Location",
        )

        response = await EventService.update_occurrence(
            event.public_id,
            occurrence_date,
            override,
            test_user.id,
        )

        # Verify override was merged
        assert response.overrides[date_key].title == "Updated Title"
        assert response.overrides[date_key].location == "New Location"
        assert response.overrides[date_key].color == "#FFFFFF"  # Preserved

    @pytest.mark.asyncio
    async def test_update_occurrence_non_recurring_fails(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test that updating occurrence of non-recurring event fails."""
        override = OccurrenceOverrideRequest(title="New Title")

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update_occurrence(
                sample_event.public_id,
                date(2026, 3, 17),
                override,
                test_user.id,
            )

        assert exc_info.value.status_code == 400
        assert "non-recurring" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_update_occurrence_excluded_date_fails(
        self,
        init_test_db: None,
        test_user: User,
        sample_event_data: dict,
    ) -> None:
        """Test that updating an excluded date fails."""
        excluded_date = date(2026, 3, 17)

        # Create recurring event with excluded date
        recurrence = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[0],
            excluded_dates=[excluded_date],
        )
        event = Event(
            **sample_event_data,
            recurrence=recurrence,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        override = OccurrenceOverrideRequest(title="New Title")

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update_occurrence(
                event.public_id,
                excluded_date,
                override,
                test_user.id,
            )

        assert exc_info.value.status_code == 400
        assert "excluded" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_update_occurrence_forbidden(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that non-owner cannot update occurrence."""
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        override = OccurrenceOverrideRequest(title="New Title")

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update_occurrence(
                event.public_id,
                date(2026, 3, 17),
                override,
                other_user.id,
            )

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_update_occurrence_not_found(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test 404 error when event doesn't exist."""
        fake_id = uuid4()
        override = OccurrenceOverrideRequest(title="New Title")

        with pytest.raises(HTTPException) as exc_info:
            await EventService.update_occurrence(
                fake_id,
                date(2026, 3, 17),
                override,
                test_user.id,
            )

        assert exc_info.value.status_code == 404


class TestEventServiceDeleteOccurrence:
    """Tests for EventService.delete_occurrence() method."""

    @pytest.mark.asyncio
    async def test_delete_occurrence_success(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test successful occurrence deletion."""
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        occurrence_date = date(2026, 3, 17)

        response = await EventService.delete_occurrence(
            event.public_id,
            occurrence_date,
            test_user.id,
        )

        # Verify date was added to excluded_dates
        assert occurrence_date in response.recurrence.excluded_dates

    @pytest.mark.asyncio
    async def test_delete_occurrence_removes_override(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that deleting occurrence removes any existing override."""
        occurrence_date = date(2026, 3, 17)
        date_key = occurrence_date.isoformat()

        # Create event with override for this date
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            overrides={
                date_key: EventOccurrenceOverride(title="Custom Title")
            },
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        response = await EventService.delete_occurrence(
            event.public_id,
            occurrence_date,
            test_user.id,
        )

        # Verify override was removed
        assert date_key not in response.overrides
        # And date is excluded
        assert occurrence_date in response.recurrence.excluded_dates

    @pytest.mark.asyncio
    async def test_delete_occurrence_non_recurring_fails(
        self,
        init_test_db: None,
        test_user: User,
        sample_event: Event,
    ) -> None:
        """Test that deleting occurrence of non-recurring event fails."""
        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete_occurrence(
                sample_event.public_id,
                date(2026, 3, 17),
                test_user.id,
            )

        assert exc_info.value.status_code == 400
        assert "non-recurring" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_delete_occurrence_already_excluded_fails(
        self,
        init_test_db: None,
        test_user: User,
        sample_event_data: dict,
    ) -> None:
        """Test that deleting already excluded date fails."""
        excluded_date = date(2026, 3, 17)

        recurrence = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[0],
            excluded_dates=[excluded_date],
        )
        event = Event(
            **sample_event_data,
            recurrence=recurrence,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete_occurrence(
                event.public_id,
                excluded_date,
                test_user.id,
            )

        assert exc_info.value.status_code == 400
        assert "already excluded" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_delete_occurrence_forbidden(
        self,
        init_test_db: None,
        test_user: User,
        other_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that non-owner cannot delete occurrence."""
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete_occurrence(
                event.public_id,
                date(2026, 3, 17),
                other_user.id,
            )

        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_delete_occurrence_not_found(
        self,
        init_test_db: None,
        test_user: User,
    ) -> None:
        """Test 404 error when event doesn't exist."""
        fake_id = uuid4()

        with pytest.raises(HTTPException) as exc_info:
            await EventService.delete_occurrence(
                fake_id,
                date(2026, 3, 17),
                test_user.id,
            )

        assert exc_info.value.status_code == 404


class TestEventServiceToResponseWithOverrides:
    """Tests for EventService._to_response() with occurrence overrides."""

    @pytest.mark.asyncio
    async def test_to_response_applies_override(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that _to_response applies overrides for occurrences."""
        occurrence_date = date(2026, 3, 17)
        date_key = occurrence_date.isoformat()

        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            overrides={
                date_key: EventOccurrenceOverride(
                    title="Overridden Title",
                    location="New Location",
                    status=EventStatus.TENTATIVE,
                )
            },
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        # Get response for this specific occurrence
        response = EventService._to_response(
            event,
            is_occurrence=True,
            occurrence_date=occurrence_date,
        )

        # Verify override was applied
        assert response.title == "Overridden Title"
        assert response.location == "New Location"
        assert response.status == EventStatus.TENTATIVE
        # Original values preserved where no override
        assert response.description == sample_event_data["description"]

    @pytest.mark.asyncio
    async def test_to_response_no_override_for_date(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that _to_response uses original values when no override."""
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            overrides={},
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        occurrence_date = date(2026, 3, 17)
        response = EventService._to_response(
            event,
            is_occurrence=True,
            occurrence_date=occurrence_date,
        )

        # Original values should be used
        assert response.title == sample_event_data["title"]
        assert response.location == sample_event_data["location"]

    @pytest.mark.asyncio
    async def test_to_response_includes_overrides_dict(
        self,
        init_test_db: None,
        test_user: User,
        sample_recurrence_rule: RecurrenceRule,
        sample_event_data: dict,
    ) -> None:
        """Test that response includes the full overrides dict."""
        event = Event(
            **sample_event_data,
            recurrence=sample_recurrence_rule,
            overrides={
                "2026-03-17": EventOccurrenceOverride(title="Override 1"),
                "2026-03-24": EventOccurrenceOverride(title="Override 2"),
            },
            created_by=test_user.id,
            owner_id=test_user.id,
        )
        await event.insert()

        response = EventService._to_response(event)

        assert len(response.overrides) == 2
        assert "2026-03-17" in response.overrides
        assert "2026-03-24" in response.overrides
