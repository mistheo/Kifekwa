"""
Unit tests for hybrid ownership (user + group) permission checkers.

Tests the hybrid ownership system where resources can be owned by either
individual users or groups, with permissions based on group roles.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from beanie import PydanticObjectId

# Import to register permission checkers
from examples.permissions.hybrid_ownership import (
    is_user_or_group_admin,
    is_user_or_group_member,
    is_user_or_group_owner,
    is_user_owner_or_group_member,
)

from app.core.context.types import UserContext, UserRole
from app.models.base import BaseFastForgeDocument
from app.models.group import Group
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.models.user import User


# Test model with hybrid ownership support
class HybridResource(BaseFastForgeDocument):
    """Resource model supporting both user and group ownership."""

    name: str
    content: str | None = None
    group_id: PydanticObjectId | None = None

    class Settings:
        """Beanie settings."""

        name = "hybrid_resources"


@pytest.fixture
async def resource_owner(
    init_test_db: None,  # noqa: ARG001
    mock_user_id: PydanticObjectId,
    hashed_password: str,
) -> User:
    """Create the resource owner user."""
    user = User(
        email="resource_owner@test.com",
        username="resource_owner",
        hashed_password=hashed_password,
        role=UserRole.USER,
        created_by=mock_user_id,
        owner_id=mock_user_id,
    )
    await user.insert()
    return user


@pytest.fixture
async def test_group(resource_owner: User) -> Group:
    """Create a test group."""
    group = Group(
        name="Test Hybrid Group",
        slug="test-hybrid-group",
        description="A group for hybrid ownership testing",
        is_public=False,
        created_by=resource_owner.id,
        owner_id=resource_owner.id,
    )
    await group.insert()
    return group


@pytest.fixture
async def group_owner_user(test_group: Group) -> User:
    """Create a user who is the group owner."""
    user = User(
        email="group_owner@test.com",
        username="group_owner",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create owner membership
    membership = GroupMembership(
        user_id=user.id,
        group_id=test_group.id,
        role=GroupRole.OWNER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership.insert()

    return user


@pytest.fixture
async def group_admin_user(test_group: Group) -> User:
    """Create a user who is a group admin."""
    user = User(
        email="group_admin@test.com",
        username="group_admin",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create admin membership
    membership = GroupMembership(
        user_id=user.id,
        group_id=test_group.id,
        role=GroupRole.ADMIN,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership.insert()

    return user


@pytest.fixture
async def group_member_user(test_group: Group) -> User:
    """Create a user who is a regular group member."""
    user = User(
        email="group_member@test.com",
        username="group_member",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create member membership
    membership = GroupMembership(
        user_id=user.id,
        group_id=test_group.id,
        role=GroupRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership.insert()

    return user


@pytest.fixture
async def group_guest_user(test_group: Group) -> User:
    """Create a user who is a group guest."""
    user = User(
        email="group_guest@test.com",
        username="group_guest",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create guest membership
    membership = GroupMembership(
        user_id=user.id,
        group_id=test_group.id,
        role=GroupRole.GUEST,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership.insert()

    return user


@pytest.fixture
async def non_member_user() -> User:
    """Create a user who is not a member of any group."""
    user = User(
        email="non_member@test.com",
        username="non_member",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()
    return user


@pytest.fixture
async def admin_user() -> User:
    """Create an admin user."""
    user = User(
        email="admin@test.com",
        username="admin",
        hashed_password="hashed_password",
        role=UserRole.ADMIN,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()
    return user


@pytest.fixture
async def user_owned_resource(
    resource_owner: User,
    init_test_db: None,  # noqa: ARG001
    mock_db,
) -> HybridResource:
    """Create a resource owned by an individual user (no group)."""
    # Initialize Beanie for HybridResource model
    from beanie import init_beanie

    await init_beanie(
        database=mock_db.test_db,
        document_models=[User, Group, GroupMembership, HybridResource],
    )

    resource = HybridResource(
        name="User Owned Resource",
        content="This resource is owned by a user",
        group_id=None,  # No group ownership
        created_by=resource_owner.id,
        owner_id=resource_owner.id,
    )
    await resource.insert()
    return resource


@pytest.fixture
async def group_owned_resource(
    test_group: Group,
    resource_owner: User,
    init_test_db: None,  # noqa: ARG001
) -> HybridResource:
    """Create a resource owned by a group."""
    resource = HybridResource(
        name="Group Owned Resource",
        content="This resource is owned by a group",
        group_id=test_group.id,
        created_by=resource_owner.id,
        owner_id=resource_owner.id,  # Individual created it, but group owns it
    )
    await resource.insert()
    return resource


@pytest.mark.unit
class TestUserOrGroupOwner:
    """Test suite for user_or_group_owner permission checker."""

    async def test_direct_owner_has_access(
        self, resource_owner: User, user_owned_resource: HybridResource
    ) -> None:
        """Test that direct owner has access to their resource."""
        user_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_owner(user_context, user_owned_resource)

        assert has_access is True

    async def test_group_owner_has_access_to_group_resource(
        self, group_owner_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group owner has access to group-owned resource."""
        user_context = UserContext(
            id=str(group_owner_user.id),
            email=group_owner_user.email,
            username=group_owner_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_owner(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_admin_no_owner_access(
        self, group_admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group admin does NOT have owner access (only OWNER role)."""
        user_context = UserContext(
            id=str(group_admin_user.id),
            email=group_admin_user.email,
            username=group_admin_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_owner(user_context, group_owned_resource)

        assert has_access is False

    async def test_group_member_no_owner_access(
        self, group_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that regular group member does NOT have owner access."""
        user_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_owner(user_context, group_owned_resource)

        assert has_access is False

    async def test_non_member_no_access(
        self, non_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that non-member has no owner access."""
        user_context = UserContext(
            id=str(non_member_user.id),
            email=non_member_user.email,
            username=non_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_owner(user_context, group_owned_resource)

        assert has_access is False

    async def test_admin_has_access(
        self, admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that admin always has owner access."""
        user_context = UserContext(
            id=str(admin_user.id),
            email=admin_user.email,
            username=admin_user.username,
            role=UserRole.ADMIN,
        )

        has_access = await is_user_or_group_owner(user_context, group_owned_resource)

        assert has_access is True


@pytest.mark.unit
class TestUserOrGroupAdmin:
    """Test suite for user_or_group_admin permission checker."""

    async def test_direct_owner_has_admin_access(
        self, resource_owner: User, user_owned_resource: HybridResource
    ) -> None:
        """Test that direct owner has admin access to their resource."""
        user_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_admin(user_context, user_owned_resource)

        assert has_access is True

    async def test_group_owner_has_admin_access(
        self, group_owner_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group owner has admin access to group resource."""
        user_context = UserContext(
            id=str(group_owner_user.id),
            email=group_owner_user.email,
            username=group_owner_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_admin(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_admin_has_admin_access(
        self, group_admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group admin has admin access to group resource."""
        user_context = UserContext(
            id=str(group_admin_user.id),
            email=group_admin_user.email,
            username=group_admin_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_admin(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_member_no_admin_access(
        self, group_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that regular group member does NOT have admin access."""
        user_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_admin(user_context, group_owned_resource)

        assert has_access is False

    async def test_group_guest_no_admin_access(
        self, group_guest_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group guest does NOT have admin access."""
        user_context = UserContext(
            id=str(group_guest_user.id),
            email=group_guest_user.email,
            username=group_guest_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_admin(user_context, group_owned_resource)

        assert has_access is False

    async def test_admin_user_has_access(
        self, admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that admin always has admin access."""
        user_context = UserContext(
            id=str(admin_user.id),
            email=admin_user.email,
            username=admin_user.username,
            role=UserRole.ADMIN,
        )

        has_access = await is_user_or_group_admin(user_context, group_owned_resource)

        assert has_access is True


@pytest.mark.unit
class TestUserOrGroupMember:
    """Test suite for user_or_group_member permission checker."""

    async def test_direct_owner_has_member_access(
        self, resource_owner: User, user_owned_resource: HybridResource
    ) -> None:
        """Test that direct owner has member access to their resource."""
        user_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, user_owned_resource)

        assert has_access is True

    async def test_group_owner_has_member_access(
        self, group_owner_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group owner has member access."""
        user_context = UserContext(
            id=str(group_owner_user.id),
            email=group_owner_user.email,
            username=group_owner_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_admin_has_member_access(
        self, group_admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group admin has member access."""
        user_context = UserContext(
            id=str(group_admin_user.id),
            email=group_admin_user.email,
            username=group_admin_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_member_has_member_access(
        self, group_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that regular group member has member access."""
        user_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_guest_has_member_access(
        self, group_guest_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group guest has member access."""
        user_context = UserContext(
            id=str(group_guest_user.id),
            email=group_guest_user.email,
            username=group_guest_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_non_member_no_access(
        self, non_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that non-member has no member access."""
        user_context = UserContext(
            id=str(non_member_user.id),
            email=non_member_user.email,
            username=non_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is False

    async def test_admin_has_access(
        self, admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that admin always has member access."""
        user_context = UserContext(
            id=str(admin_user.id),
            email=admin_user.email,
            username=admin_user.username,
            role=UserRole.ADMIN,
        )

        has_access = await is_user_or_group_member(user_context, group_owned_resource)

        assert has_access is True


@pytest.mark.unit
class TestUserOwnerOrGroupMember:
    """Test suite for user_owner_or_group_member permission checker."""

    async def test_direct_owner_has_access(
        self, resource_owner: User, user_owned_resource: HybridResource
    ) -> None:
        """Test that direct owner has access."""
        user_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        has_access = await is_user_owner_or_group_member(user_context, user_owned_resource)

        assert has_access is True

    async def test_resource_owner_has_access_even_if_in_group(
        self, resource_owner: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that resource creator (owner_id) has access even in group context."""
        user_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        has_access = await is_user_owner_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_member_has_access(
        self, group_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group member has access to group resource."""
        user_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_owner_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_group_guest_has_access(
        self, group_guest_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that group guest has access (member check, not role hierarchy)."""
        user_context = UserContext(
            id=str(group_guest_user.id),
            email=group_guest_user.email,
            username=group_guest_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_owner_or_group_member(user_context, group_owned_resource)

        assert has_access is True

    async def test_non_member_no_access(
        self, non_member_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that non-member has no access."""
        user_context = UserContext(
            id=str(non_member_user.id),
            email=non_member_user.email,
            username=non_member_user.username,
            role=UserRole.USER,
        )

        has_access = await is_user_owner_or_group_member(user_context, group_owned_resource)

        assert has_access is False

    async def test_admin_has_access(
        self, admin_user: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that admin always has access."""
        user_context = UserContext(
            id=str(admin_user.id),
            email=admin_user.email,
            username=admin_user.username,
            role=UserRole.ADMIN,
        )

        has_access = await is_user_owner_or_group_member(user_context, group_owned_resource)

        assert has_access is True


@pytest.mark.unit
class TestHybridOwnershipScenarios:
    """Test suite for complex hybrid ownership scenarios."""

    async def test_user_owned_vs_group_owned_different_access(
        self,
        resource_owner: User,
        group_member_user: User,
        user_owned_resource: HybridResource,
        group_owned_resource: HybridResource,
    ) -> None:
        """Test that access differs between user-owned and group-owned resources."""
        member_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )

        # Group member should NOT have access to user-owned resource
        has_access_user_owned = await is_user_or_group_member(member_context, user_owned_resource)
        assert has_access_user_owned is False

        # Group member SHOULD have access to group-owned resource
        has_access_group_owned = await is_user_or_group_member(member_context, group_owned_resource)
        assert has_access_group_owned is True

    async def test_group_role_hierarchy_for_admin_permission(
        self,
        group_owner_user: User,
        group_admin_user: User,
        group_member_user: User,
        group_guest_user: User,
        group_owned_resource: HybridResource,
    ) -> None:
        """Test that group role hierarchy is respected for admin permissions."""
        # Group owner should have admin access
        owner_context = UserContext(
            id=str(group_owner_user.id),
            email=group_owner_user.email,
            username=group_owner_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_admin(owner_context, group_owned_resource) is True

        # Group admin should have admin access
        admin_context = UserContext(
            id=str(group_admin_user.id),
            email=group_admin_user.email,
            username=group_admin_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_admin(admin_context, group_owned_resource) is True

        # Group member should NOT have admin access
        member_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_admin(member_context, group_owned_resource) is False

        # Group guest should NOT have admin access
        guest_context = UserContext(
            id=str(group_guest_user.id),
            email=group_guest_user.email,
            username=group_guest_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_admin(guest_context, group_owned_resource) is False

    async def test_all_group_roles_have_member_access(
        self,
        group_owner_user: User,
        group_admin_user: User,
        group_member_user: User,
        group_guest_user: User,
        group_owned_resource: HybridResource,
    ) -> None:
        """Test that all group roles have member-level access."""
        users = [group_owner_user, group_admin_user, group_member_user, group_guest_user]

        for user in users:
            user_context = UserContext(
                id=str(user.id),
                email=user.email,
                username=user.username,
                role=UserRole.USER,
            )
            has_access = await is_user_or_group_member(user_context, group_owned_resource)
            assert has_access is True, f"User {user.username} should have member access"

    async def test_only_group_owner_has_ownership_rights(
        self,
        group_owner_user: User,
        group_admin_user: User,
        group_member_user: User,
        group_owned_resource: HybridResource,
    ) -> None:
        """Test that only GROUP_OWNER role grants ownership rights."""
        # Group owner should have ownership
        owner_context = UserContext(
            id=str(group_owner_user.id),
            email=group_owner_user.email,
            username=group_owner_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_owner(owner_context, group_owned_resource) is True

        # Group admin should NOT have ownership
        admin_context = UserContext(
            id=str(group_admin_user.id),
            email=group_admin_user.email,
            username=group_admin_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_owner(admin_context, group_owned_resource) is False

        # Group member should NOT have ownership
        member_context = UserContext(
            id=str(group_member_user.id),
            email=group_member_user.email,
            username=group_member_user.username,
            role=UserRole.USER,
        )
        assert await is_user_or_group_owner(member_context, group_owned_resource) is False

    async def test_direct_owner_takes_precedence_over_group(
        self, resource_owner: User, group_owned_resource: HybridResource
    ) -> None:
        """Test that direct owner_id takes precedence even in group context."""
        # resource_owner is the creator (owner_id) but not necessarily group owner
        owner_context = UserContext(
            id=str(resource_owner.id),
            email=resource_owner.email,
            username=resource_owner.username,
            role=UserRole.USER,
        )

        # Should have access via direct ownership, not group membership
        has_owner_access = await is_user_or_group_owner(owner_context, group_owned_resource)
        has_admin_access = await is_user_or_group_admin(owner_context, group_owned_resource)
        has_member_access = await is_user_or_group_member(owner_context, group_owned_resource)

        assert has_owner_access is True
        assert has_admin_access is True
        assert has_member_access is True
