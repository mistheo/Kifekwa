"""
Unit tests for GroupMembership model.

This module contains comprehensive tests for the GroupMembership model including
enums, field validation, relationships, and index configuration.
"""

from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from beanie import PydanticObjectId

from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus


@pytest.fixture(autouse=True)
def mock_beanie_collection():
    """Mock Beanie collection to avoid database initialization during tests."""
    with patch.object(GroupMembership, "get_pymongo_collection", return_value=MagicMock()):
        yield


@pytest.mark.unit
class TestGroupRoleEnum:
    """Test suite for GroupRole enum."""

    def test_role_values(self) -> None:
        """
        Test that all role values are correct.

        Given the GroupRole enum
        When accessing the values
        Then they should match expected strings
        """
        assert GroupRole.OWNER.value == "owner"
        assert GroupRole.ADMIN.value == "admin"
        assert GroupRole.MEMBER.value == "member"
        assert GroupRole.GUEST.value == "guest"

    def test_role_string_representation(self) -> None:
        """
        Test that roles can be used as strings.

        Given GroupRole values
        When comparing with strings
        Then they should match
        """
        assert GroupRole.OWNER == "owner"
        assert GroupRole.ADMIN == "admin"
        assert GroupRole.MEMBER == "member"
        assert GroupRole.GUEST == "guest"

    def test_role_from_string(self) -> None:
        """
        Test creating roles from string values.

        Given valid role strings
        When creating GroupRole instances
        Then they should match enum values
        """
        assert GroupRole("owner") == GroupRole.OWNER
        assert GroupRole("admin") == GroupRole.ADMIN
        assert GroupRole("member") == GroupRole.MEMBER
        assert GroupRole("guest") == GroupRole.GUEST

    def test_invalid_role_raises_error(self) -> None:
        """
        Test that invalid role strings raise ValueError.

        Given an invalid role string
        When creating a GroupRole
        Then ValueError should be raised
        """
        with pytest.raises(ValueError, match="'invalid_role' is not a valid GroupRole"):
            GroupRole("invalid_role")


@pytest.mark.unit
class TestMembershipStatusEnum:
    """Test suite for MembershipStatus enum."""

    def test_status_values(self) -> None:
        """
        Test that all status values are correct.

        Given the MembershipStatus enum
        When accessing the values
        Then they should match expected strings
        """
        assert MembershipStatus.ACTIVE.value == "active"
        assert MembershipStatus.PENDING.value == "pending"
        assert MembershipStatus.SUSPENDED.value == "suspended"

    def test_status_string_representation(self) -> None:
        """
        Test that statuses can be used as strings.

        Given MembershipStatus values
        When comparing with strings
        Then they should match
        """
        assert MembershipStatus.ACTIVE == "active"
        assert MembershipStatus.PENDING == "pending"
        assert MembershipStatus.SUSPENDED == "suspended"

    def test_status_from_string(self) -> None:
        """
        Test creating statuses from string values.

        Given valid status strings
        When creating MembershipStatus instances
        Then they should match enum values
        """
        assert MembershipStatus("active") == MembershipStatus.ACTIVE
        assert MembershipStatus("pending") == MembershipStatus.PENDING
        assert MembershipStatus("suspended") == MembershipStatus.SUSPENDED

    def test_invalid_status_raises_error(self) -> None:
        """
        Test that invalid status strings raise ValueError.

        Given an invalid status string
        When creating a MembershipStatus
        Then ValueError should be raised
        """
        with pytest.raises(ValueError, match="'invalid_status' is not a valid MembershipStatus"):
            MembershipStatus("invalid_status")


@pytest.mark.unit
class TestGroupMembershipModel:
    """Test suite for GroupMembership model basic functionality."""

    def test_membership_creation_minimal_fields(self) -> None:
        """
        Test creating a membership with minimal required fields.

        Given user_id and group_id
        When creating a GroupMembership
        Then default values should be set correctly
        """
        user_id = PydanticObjectId()
        group_id = PydanticObjectId()
        creator_id = PydanticObjectId()

        membership = GroupMembership(
            user_id=user_id,
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert membership.user_id == user_id
        assert membership.group_id == group_id
        assert membership.role == GroupRole.MEMBER  # Default
        assert membership.status == MembershipStatus.ACTIVE  # Default
        assert membership.joined_at is None
        assert membership.invited_by is None
        assert membership.can_invite is None
        assert membership.can_edit_resources is None
        assert membership.can_delete_resources is None
        assert membership.custom_title is None
        assert membership.notes is None

    def test_membership_creation_all_fields(self) -> None:
        """
        Test creating a membership with all fields.

        Given all membership fields
        When creating a GroupMembership
        Then all fields should be set correctly
        """
        user_id = PydanticObjectId()
        group_id = PydanticObjectId()
        creator_id = PydanticObjectId()
        inviter_id = PydanticObjectId()
        joined_time = datetime.now(UTC)

        membership = GroupMembership(
            user_id=user_id,
            group_id=group_id,
            role=GroupRole.ADMIN,
            status=MembershipStatus.ACTIVE,
            joined_at=joined_time,
            invited_by=inviter_id,
            can_invite=True,
            can_edit_resources=True,
            can_delete_resources=False,
            custom_title="Team Lead",
            notes="Promoted to team lead on 2025-01-01",
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert membership.user_id == user_id
        assert membership.group_id == group_id
        assert membership.role == GroupRole.ADMIN
        assert membership.status == MembershipStatus.ACTIVE
        assert membership.joined_at == joined_time
        assert membership.invited_by == inviter_id
        assert membership.can_invite is True
        assert membership.can_edit_resources is True
        assert membership.can_delete_resources is False
        assert membership.custom_title == "Team Lead"
        assert membership.notes == "Promoted to team lead on 2025-01-01"

    def test_membership_soft_delete_enabled(self) -> None:
        """
        Test that soft delete is enabled for memberships.

        Given the GroupMembership model
        When checking soft delete configuration
        Then it should be enabled
        """
        assert GroupMembership._soft_delete_enabled is True


@pytest.mark.unit
class TestGroupMembershipRoles:
    """Test suite for different membership roles."""

    def test_owner_role(self) -> None:
        """
        Test creating membership with OWNER role.

        Given OWNER role
        When creating membership
        Then role should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            role=GroupRole.OWNER,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.OWNER
        assert membership.role == "owner"

    def test_admin_role(self) -> None:
        """
        Test creating membership with ADMIN role.

        Given ADMIN role
        When creating membership
        Then role should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            role=GroupRole.ADMIN,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.ADMIN
        assert membership.role == "admin"

    def test_member_role_default(self) -> None:
        """
        Test that MEMBER is the default role.

        Given no role specified
        When creating membership
        Then role should default to MEMBER
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.MEMBER

    def test_guest_role(self) -> None:
        """
        Test creating membership with GUEST role.

        Given GUEST role
        When creating membership
        Then role should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            role=GroupRole.GUEST,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.GUEST
        assert membership.role == "guest"


@pytest.mark.unit
class TestGroupMembershipStatus:
    """Test suite for membership statuses."""

    def test_active_status_default(self) -> None:
        """
        Test that ACTIVE is the default status.

        Given no status specified
        When creating membership
        Then status should default to ACTIVE
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.status == MembershipStatus.ACTIVE

    def test_pending_status(self) -> None:
        """
        Test creating membership with PENDING status.

        Given PENDING status
        When creating membership
        Then status should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            status=MembershipStatus.PENDING,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.status == MembershipStatus.PENDING
        assert membership.status == "pending"

    def test_suspended_status(self) -> None:
        """
        Test creating membership with SUSPENDED status.

        Given SUSPENDED status
        When creating membership
        Then status should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            status=MembershipStatus.SUSPENDED,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.status == MembershipStatus.SUSPENDED
        assert membership.status == "suspended"


@pytest.mark.unit
class TestGroupMembershipCustomPermissions:
    """Test suite for custom permission overrides."""

    def test_custom_permissions_none_by_default(self) -> None:
        """
        Test that custom permissions default to None.

        Given no custom permissions specified
        When creating membership
        Then all custom permissions should be None
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.can_invite is None
        assert membership.can_edit_resources is None
        assert membership.can_delete_resources is None

    def test_custom_invite_permission(self) -> None:
        """
        Test setting custom invite permission.

        Given can_invite=True
        When creating membership
        Then permission should be set
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            can_invite=True,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.can_invite is True

    def test_custom_edit_permission(self) -> None:
        """
        Test setting custom edit permission.

        Given can_edit_resources=True
        When creating membership
        Then permission should be set
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            can_edit_resources=True,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.can_edit_resources is True

    def test_custom_delete_permission(self) -> None:
        """
        Test setting custom delete permission.

        Given can_delete_resources=False
        When creating membership
        Then permission should be set
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            can_delete_resources=False,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.can_delete_resources is False

    def test_mixed_custom_permissions(self) -> None:
        """
        Test setting mix of custom permissions.

        Given some custom permissions set, others None
        When creating membership
        Then permissions should be set correctly
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            can_invite=True,
            can_edit_resources=None,  # Use role default
            can_delete_resources=False,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.can_invite is True
        assert membership.can_edit_resources is None
        assert membership.can_delete_resources is False


@pytest.mark.unit
class TestGroupMembershipMetadata:
    """Test suite for metadata fields."""

    def test_custom_title(self) -> None:
        """
        Test setting custom title.

        Given a custom title
        When creating membership
        Then title should be set
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            custom_title="Senior Developer",
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.custom_title == "Senior Developer"

    def test_notes(self) -> None:
        """
        Test setting internal notes.

        Given internal notes
        When creating membership
        Then notes should be set
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            notes="Joined via invitation on 2025-01-01",
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.notes == "Joined via invitation on 2025-01-01"

    def test_joined_at_timestamp(self) -> None:
        """
        Test setting joined_at timestamp.

        Given a join timestamp
        When creating membership
        Then timestamp should be set
        """
        joined_time = datetime.now(UTC)
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            joined_at=joined_time,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.joined_at == joined_time

    def test_invited_by(self) -> None:
        """
        Test setting invited_by user.

        Given an inviter user ID
        When creating membership
        Then inviter should be recorded
        """
        inviter_id = PydanticObjectId()
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            invited_by=inviter_id,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.invited_by == inviter_id


@pytest.mark.unit
class TestGroupMembershipMongoDBSettings:
    """Test suite for MongoDB settings and indexes."""

    def test_collection_name(self) -> None:
        """
        Test collection name is 'group_memberships'.

        Given the GroupMembership model
        When checking Settings
        Then collection name should be 'group_memberships'
        """
        assert GroupMembership.Settings.name == "group_memberships"

    def test_indexes_defined(self) -> None:
        """
        Test all required indexes are defined.

        Given the GroupMembership model
        When checking Settings.indexes
        Then all 6 indexes should be defined
        """
        indexes = GroupMembership.Settings.indexes
        assert len(indexes) == 6

    def test_unique_user_group_index(self) -> None:
        """
        Test unique composite index on user_id and group_id.

        Given the GroupMembership indexes
        When checking for user_id+group_id index
        Then it should be unique
        """
        indexes = GroupMembership.Settings.indexes
        unique_index = next(
            (idx for idx in indexes if idx.document.get("name") == "unique_user_group"),
            None,
        )

        assert unique_index is not None
        assert unique_index.document["unique"] is True

    def test_group_id_index(self) -> None:
        """
        Test index on group_id exists.

        Given the GroupMembership indexes
        When checking for group_id index
        Then it should exist
        """
        indexes = GroupMembership.Settings.indexes
        group_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_group_id"),
            None,
        )

        assert group_index is not None

    def test_user_id_index(self) -> None:
        """
        Test index on user_id exists.

        Given the GroupMembership indexes
        When checking for user_id index
        Then it should exist
        """
        indexes = GroupMembership.Settings.indexes
        user_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_user_id"),
            None,
        )

        assert user_index is not None

    def test_role_index(self) -> None:
        """
        Test index on role exists.

        Given the GroupMembership indexes
        When checking for role index
        Then it should exist
        """
        indexes = GroupMembership.Settings.indexes
        role_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_role"),
            None,
        )

        assert role_index is not None

    def test_status_index(self) -> None:
        """
        Test index on status exists.

        Given the GroupMembership indexes
        When checking for status index
        Then it should exist
        """
        indexes = GroupMembership.Settings.indexes
        status_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_status"),
            None,
        )

        assert status_index is not None

    def test_composite_group_status_role_index(self) -> None:
        """
        Test composite index on group_id, status, and role.

        Given the GroupMembership indexes
        When checking for composite index
        Then it should exist
        """
        indexes = GroupMembership.Settings.indexes
        composite_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_group_status_role"),
            None,
        )

        assert composite_index is not None


@pytest.mark.unit
class TestGroupMembershipRealWorldScenarios:
    """Test suite for real-world usage scenarios."""

    def test_create_owner_membership(self) -> None:
        """
        Test creating group owner membership.

        Given a user creating a group
        When creating OWNER membership
        Then membership should be created with full rights
        """
        user_id = PydanticObjectId()
        group_id = PydanticObjectId()

        membership = GroupMembership(
            user_id=user_id,
            group_id=group_id,
            role=GroupRole.OWNER,
            status=MembershipStatus.ACTIVE,
            joined_at=datetime.now(UTC),
            created_by=user_id,
            owner_id=user_id,
        )

        assert membership.role == GroupRole.OWNER
        assert membership.status == MembershipStatus.ACTIVE
        assert membership.joined_at is not None

    def test_create_pending_membership_via_invitation(self) -> None:
        """
        Test creating pending membership from invitation.

        Given a user invited to join
        When creating PENDING membership
        Then invitation details should be recorded
        """
        user_id = PydanticObjectId()
        group_id = PydanticObjectId()
        inviter_id = PydanticObjectId()

        membership = GroupMembership(
            user_id=user_id,
            group_id=group_id,
            role=GroupRole.MEMBER,
            status=MembershipStatus.PENDING,
            invited_by=inviter_id,
            created_by=inviter_id,
            owner_id=inviter_id,
        )

        assert membership.status == MembershipStatus.PENDING
        assert membership.invited_by == inviter_id
        assert membership.joined_at is None  # Not joined yet

    def test_create_admin_with_custom_permissions(self) -> None:
        """
        Test creating admin with custom permission restrictions.

        Given an admin who shouldn't delete
        When creating membership with custom permissions
        Then permissions should override role defaults
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            role=GroupRole.ADMIN,
            status=MembershipStatus.ACTIVE,
            can_delete_resources=False,  # Override: admins usually can delete
            custom_title="Content Moderator",
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.ADMIN
        assert membership.can_delete_resources is False
        assert membership.custom_title == "Content Moderator"

    def test_create_member_with_invite_privilege(self) -> None:
        """
        Test creating member with special invite privilege.

        Given a trusted member
        When granting invite permission
        Then member should be able to invite despite being MEMBER role
        """
        membership = GroupMembership(
            user_id=PydanticObjectId(),
            group_id=PydanticObjectId(),
            role=GroupRole.MEMBER,
            status=MembershipStatus.ACTIVE,
            can_invite=True,  # Special privilege
            custom_title="Ambassador",
            notes="Trusted member allowed to invite others",
            joined_at=datetime.now(UTC),
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )

        assert membership.role == GroupRole.MEMBER
        assert membership.can_invite is True
        assert membership.custom_title == "Ambassador"
