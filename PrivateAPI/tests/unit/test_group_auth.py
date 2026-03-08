"""
Unit tests for group authentication and authorization.

Tests the GroupAuthService and group-based permission checkers.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from beanie import PydanticObjectId

from app.core.context.types import UserContext
from app.core.enums.group_auth import GroupAuthLevel
from app.models.group import Group
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.models.user import User, UserRole
from app.services.group_auth import GroupAuthService


@pytest.fixture
async def owner_user(
    init_test_db: None,  # noqa: ARG001
    mock_user_id: PydanticObjectId,
    hashed_password: str,
) -> User:
    """Create the owner user for testing."""
    user = User(
        email="owner@test.com",
        username="owner_user",
        hashed_password=hashed_password,
        role=UserRole.USER,
        created_by=mock_user_id,
        owner_id=mock_user_id,
    )
    await user.insert()
    return user


@pytest.fixture
async def sample_group(owner_user: User) -> Group:
    """Create a sample group for testing."""
    group = Group(
        name="Test Group",
        slug="test-group",
        description="A test group for unit testing",
        is_public=False,
        created_by=owner_user.id,
        owner_id=owner_user.id,
    )
    await group.insert()
    return group


@pytest.fixture
async def sample_owner_membership(owner_user: User, sample_group: Group) -> GroupMembership:
    """Create owner membership for owner user."""
    membership = GroupMembership(
        user_id=owner_user.id,
        group_id=sample_group.id,
        role=GroupRole.OWNER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=owner_user.id,
        owner_id=owner_user.id,
    )
    await membership.insert()
    return membership


@pytest.fixture
async def sample_admin_user(sample_group: Group) -> User:
    """Create an admin user in the test group."""
    admin = User(
        email="admin@test.com",
        username="admin_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await admin.insert()

    # Create admin membership
    membership = GroupMembership(
        user_id=admin.id,
        group_id=sample_group.id,
        role=GroupRole.ADMIN,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=admin.id,
        owner_id=admin.id,
    )
    await membership.insert()

    return admin


@pytest.fixture
async def sample_member_user(sample_group: Group) -> User:
    """Create a regular member user in the test group."""
    member = User(
        email="member@test.com",
        username="member_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await member.insert()

    # Create member membership
    membership = GroupMembership(
        user_id=member.id,
        group_id=sample_group.id,
        role=GroupRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=member.id,
        owner_id=member.id,
    )
    await membership.insert()

    return member


@pytest.fixture
async def sample_guest_user(sample_group: Group) -> User:
    """Create a guest user in the test group."""
    guest = User(
        email="guest@test.com",
        username="guest_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await guest.insert()

    # Create guest membership
    membership = GroupMembership(
        user_id=guest.id,
        group_id=sample_group.id,
        role=GroupRole.GUEST,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=guest.id,
        owner_id=guest.id,
    )
    await membership.insert()

    return guest


@pytest.fixture
async def non_member_user() -> User:
    """Create a user who is not a member of the test group."""
    user = User(
        email="nonmember@test.com",
        username="nonmember_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()
    return user


@pytest.mark.unit
class TestGroupAuthService:
    """Test suite for GroupAuthService."""

    async def test_get_user_membership(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test retrieving user membership."""
        membership = await GroupAuthService.get_user_membership(owner_user.id, sample_group.id)

        assert membership is not None
        assert membership.user_id == owner_user.id
        assert membership.group_id == sample_group.id
        assert membership.role == GroupRole.OWNER

    async def test_get_user_membership_not_found(
        self, non_member_user: User, sample_group: Group
    ) -> None:
        """Test retrieving membership when user is not a member."""
        membership = await GroupAuthService.get_user_membership(non_member_user.id, sample_group.id)

        assert membership is None

    async def test_is_group_member_owner(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test that owner is recognized as a group member."""
        is_member = await GroupAuthService.is_group_member(owner_user.id, sample_group.id)

        assert is_member is True

    async def test_is_group_member_admin(
        self, sample_admin_user: User, sample_group: Group
    ) -> None:
        """Test that admin is recognized as a group member."""
        is_member = await GroupAuthService.is_group_member(sample_admin_user.id, sample_group.id)

        assert is_member is True

    async def test_is_group_member_regular_member(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test that regular member is recognized as a group member."""
        is_member = await GroupAuthService.is_group_member(sample_member_user.id, sample_group.id)

        assert is_member is True

    async def test_is_group_member_guest(
        self, sample_guest_user: User, sample_group: Group
    ) -> None:
        """Test that guest is recognized as a group member."""
        is_member = await GroupAuthService.is_group_member(sample_guest_user.id, sample_group.id)

        assert is_member is True

    async def test_is_group_member_non_member(
        self, non_member_user: User, sample_group: Group
    ) -> None:
        """Test that non-member is not recognized as a group member."""
        is_member = await GroupAuthService.is_group_member(non_member_user.id, sample_group.id)

        assert is_member is False

    async def test_is_group_admin_owner(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test that owner has admin privileges."""
        is_admin = await GroupAuthService.is_group_admin(owner_user.id, sample_group.id)

        assert is_admin is True

    async def test_is_group_admin_admin(self, sample_admin_user: User, sample_group: Group) -> None:
        """Test that admin has admin privileges."""
        is_admin = await GroupAuthService.is_group_admin(sample_admin_user.id, sample_group.id)

        assert is_admin is True

    async def test_is_group_admin_member(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test that regular member does not have admin privileges."""
        is_admin = await GroupAuthService.is_group_admin(sample_member_user.id, sample_group.id)

        assert is_admin is False

    async def test_is_group_admin_guest(self, sample_guest_user: User, sample_group: Group) -> None:
        """Test that guest does not have admin privileges."""
        is_admin = await GroupAuthService.is_group_admin(sample_guest_user.id, sample_group.id)

        assert is_admin is False

    async def test_is_group_owner_owner(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test that owner is recognized as group owner."""
        is_owner = await GroupAuthService.is_group_owner(owner_user.id, sample_group.id)

        assert is_owner is True

    async def test_is_group_owner_admin(self, sample_admin_user: User, sample_group: Group) -> None:
        """Test that admin is not recognized as owner."""
        is_owner = await GroupAuthService.is_group_owner(sample_admin_user.id, sample_group.id)

        assert is_owner is False

    async def test_is_group_owner_member(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test that regular member is not recognized as owner."""
        is_owner = await GroupAuthService.is_group_owner(sample_member_user.id, sample_group.id)

        assert is_owner is False

    async def test_has_group_role_owner_vs_member(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test role hierarchy: owner has member privileges."""
        has_role = await GroupAuthService.has_group_role(
            owner_user.id, sample_group.id, GroupRole.MEMBER
        )

        assert has_role is True

    async def test_has_group_role_member_vs_admin(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test role hierarchy: member does not have admin privileges."""
        has_role = await GroupAuthService.has_group_role(
            sample_member_user.id, sample_group.id, GroupRole.ADMIN
        )

        assert has_role is False

    async def test_has_group_role_admin_vs_member(
        self, sample_admin_user: User, sample_group: Group
    ) -> None:
        """Test role hierarchy: admin has member privileges."""
        has_role = await GroupAuthService.has_group_role(
            sample_admin_user.id, sample_group.id, GroupRole.MEMBER
        )

        assert has_role is True

    async def test_has_group_role_guest_vs_member(
        self, sample_guest_user: User, sample_group: Group
    ) -> None:
        """Test role hierarchy: guest does not have member privileges."""
        has_role = await GroupAuthService.has_group_role(
            sample_guest_user.id, sample_group.id, GroupRole.MEMBER
        )

        assert has_role is False

    async def test_verify_group_access_member_level(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test verifying GROUP_MEMBER access level."""
        user_context = UserContext(
            id=str(sample_member_user.id),
            email=sample_member_user.email,
            username=sample_member_user.username,
            role=UserRole.USER,
        )

        has_access = await GroupAuthService.verify_group_access(
            user_context, sample_group.id, GroupAuthLevel.GROUP_MEMBER
        )

        assert has_access is True

    async def test_verify_group_access_admin_level(
        self, sample_admin_user: User, sample_group: Group
    ) -> None:
        """Test verifying GROUP_ADMIN access level."""
        user_context = UserContext(
            id=str(sample_admin_user.id),
            email=sample_admin_user.email,
            username=sample_admin_user.username,
            role=UserRole.USER,
        )

        has_access = await GroupAuthService.verify_group_access(
            user_context, sample_group.id, GroupAuthLevel.GROUP_ADMIN
        )

        assert has_access is True

    async def test_verify_group_access_owner_level(
        self, owner_user: User, sample_group: Group, sample_owner_membership: GroupMembership
    ) -> None:
        """Test verifying GROUP_OWNER access level."""
        user_context = UserContext(
            id=str(owner_user.id),
            email=owner_user.email,
            username=owner_user.username,
            role=UserRole.USER,
        )

        has_access = await GroupAuthService.verify_group_access(
            user_context, sample_group.id, GroupAuthLevel.GROUP_OWNER
        )

        assert has_access is True

    async def test_verify_group_access_denied_member_as_admin(
        self, sample_member_user: User, sample_group: Group
    ) -> None:
        """Test that regular member is denied admin access."""
        user_context = UserContext(
            id=str(sample_member_user.id),
            email=sample_member_user.email,
            username=sample_member_user.username,
            role=UserRole.USER,
        )

        has_access = await GroupAuthService.verify_group_access(
            user_context, sample_group.id, GroupAuthLevel.GROUP_ADMIN
        )

        assert has_access is False

    async def test_verify_group_access_denied_non_member(
        self, non_member_user: User, sample_group: Group
    ) -> None:
        """Test that non-member is denied group access."""
        user_context = UserContext(
            id=str(non_member_user.id),
            email=non_member_user.email,
            username=non_member_user.username,
            role=UserRole.USER,
        )

        has_access = await GroupAuthService.verify_group_access(
            user_context, sample_group.id, GroupAuthLevel.GROUP_MEMBER
        )

        assert has_access is False


@pytest.mark.unit
class TestGroupAuthEnum:
    """Test suite for GroupAuthLevel enum."""

    def test_group_auth_level_values(self) -> None:
        """Test GroupAuthLevel enum values."""
        assert GroupAuthLevel.GROUP_MEMBER.value == "group_member"
        assert GroupAuthLevel.GROUP_ADMIN.value == "group_admin"
        assert GroupAuthLevel.GROUP_OWNER.value == "group_owner"

    def test_group_auth_level_str(self) -> None:
        """Test GroupAuthLevel string representation."""
        assert str(GroupAuthLevel.GROUP_MEMBER) == "group_member"
        assert str(GroupAuthLevel.GROUP_ADMIN) == "group_admin"
        assert str(GroupAuthLevel.GROUP_OWNER) == "group_owner"

    def test_group_auth_level_repr(self) -> None:
        """Test GroupAuthLevel repr."""
        assert repr(GroupAuthLevel.GROUP_MEMBER) == "<GroupAuthLevel.GROUP_MEMBER: 'group_member'>"
        assert repr(GroupAuthLevel.GROUP_ADMIN) == "<GroupAuthLevel.GROUP_ADMIN: 'group_admin'>"
        assert repr(GroupAuthLevel.GROUP_OWNER) == "<GroupAuthLevel.GROUP_OWNER: 'group_owner'>"
