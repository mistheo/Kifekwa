"""
Unit tests for User model.

This module contains comprehensive tests for the User model including
authentication fields, roles, profile fields, group extension, and hooks.
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId

from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.models.user import User, UserRole


@pytest.fixture(autouse=True)
def mock_beanie_collection():
    """Mock Beanie collection to avoid database initialization during tests."""
    with (
        patch.object(User, "get_pymongo_collection", return_value=MagicMock()),
        patch.object(GroupMembership, "get_pymongo_collection", return_value=MagicMock()),
    ):
        yield


@pytest.mark.unit
class TestUserRoleEnum:
    """Test suite for UserRole enum."""

    def test_role_values(self) -> None:
        """
        Test that all role values are correct.

        Given the UserRole enum
        When accessing the values
        Then they should match expected strings
        """
        assert UserRole.USER.value == "user"
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.SUPER_ADMIN.value == "super_admin"

    def test_role_string_representation(self) -> None:
        """
        Test that roles can be used as strings.

        Given UserRole values
        When comparing with strings
        Then they should match
        """
        assert UserRole.USER == "user"
        assert UserRole.ADMIN == "admin"
        assert UserRole.SUPER_ADMIN == "super_admin"

    def test_role_from_string(self) -> None:
        """
        Test creating roles from string values.

        Given valid role strings
        When creating UserRole instances
        Then they should match enum values
        """
        assert UserRole("user") == UserRole.USER
        assert UserRole("admin") == UserRole.ADMIN
        assert UserRole("super_admin") == UserRole.SUPER_ADMIN

    def test_invalid_role_raises_error(self) -> None:
        """
        Test that invalid role strings raise ValueError.

        Given an invalid role string
        When creating a UserRole
        Then ValueError should be raised
        """
        with pytest.raises(ValueError, match="'invalid_role' is not a valid UserRole"):
            UserRole("invalid_role")


@pytest.mark.unit
class TestUserModelBasic:
    """Test suite for User model basic functionality."""

    def test_user_creation_minimal_fields(self) -> None:
        """
        Test creating a User with minimal required fields.

        Given only required fields
        When creating a User instance
        Then default values should be set correctly
        """
        creator_id = PydanticObjectId()
        user = User(
            email="john@example.com",
            username="john_doe",
            hashed_password="$2b$12$hashedpassword",
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.email == "john@example.com"
        assert user.username == "john_doe"
        assert user.hashed_password == "$2b$12$hashedpassword"
        assert user.role == UserRole.USER  # Default
        assert user.email_verified is False  # Default
        assert user.email_verified_at is None
        assert user.first_name is None
        assert user.last_name is None
        assert user.bio is None
        assert user.avatar_url is None
        assert user.preferred_color is None
        assert user.last_login_at is None
        assert user.settings is None
        assert user.group_id is None  # Default
        assert user.group_role_required is None  # Default

    def test_user_creation_all_fields(self) -> None:
        """
        Test creating a User with all fields.

        Given all user fields
        When creating a User instance
        Then all fields should be set correctly
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        verified_time = datetime.now(UTC)
        login_time = datetime.now(UTC)

        user = User(
            email="john@example.com",
            username="john_doe",
            hashed_password="$2b$12$hashedpassword",
            role=UserRole.ADMIN,
            email_verified=True,
            email_verified_at=verified_time,
            first_name="John",
            last_name="Doe",
            bio="Software developer",
            avatar_url="https://example.com/avatar.jpg",
            preferred_color="#4F46E5",
            last_login_at=login_time,
            settings={"theme": "dark"},
            group_id=group_id,
            group_role_required=GroupRole.MEMBER,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.email == "john@example.com"
        assert user.username == "john_doe"
        assert user.role == UserRole.ADMIN
        assert user.email_verified is True
        assert user.email_verified_at == verified_time
        assert user.first_name == "John"
        assert user.last_name == "Doe"
        assert user.bio == "Software developer"
        assert user.avatar_url == "https://example.com/avatar.jpg"
        assert user.preferred_color == "#4F46E5"
        assert user.last_login_at == login_time
        assert user.settings == {"theme": "dark"}
        assert user.group_id == group_id
        assert user.group_role_required == GroupRole.MEMBER

    def test_user_soft_delete_enabled(self) -> None:
        """
        Test that soft delete is enabled for users.

        Given a User model
        When checking soft delete configuration
        Then it should be enabled
        """
        assert User._soft_delete_enabled is True


@pytest.mark.unit
class TestUserGroupExtension:
    """Test suite for User model group extension fields."""

    def test_group_id_optional_none_by_default(self) -> None:
        """
        Test group_id is optional and None by default.

        Given no group_id specified
        When creating a User
        Then group_id should be None
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.group_id is None

    def test_group_id_accepts_object_id(self) -> None:
        """
        Test group_id accepts PydanticObjectId.

        Given a valid PydanticObjectId
        When setting group_id
        Then it should be stored correctly
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.group_id == group_id
        assert isinstance(user.group_id, PydanticObjectId)

    def test_group_role_required_optional_none_by_default(self) -> None:
        """
        Test group_role_required is optional and None by default.

        Given no group_role_required specified
        When creating a User
        Then group_role_required should be None
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.group_role_required is None

    def test_group_role_required_accepts_group_roles(self) -> None:
        """
        Test group_role_required accepts all GroupRole values.

        Given different GroupRole values
        When setting group_role_required
        Then they should be stored correctly
        """
        creator_id = PydanticObjectId()

        test_cases = [
            (GroupRole.GUEST, "guest"),
            (GroupRole.MEMBER, "member"),
            (GroupRole.ADMIN, "admin"),
            (GroupRole.OWNER, "owner"),
        ]

        for role, role_name in test_cases:
            user = User(
                email=f"test_{role_name}@example.com",
                username=f"testuser_{role_name}",
                hashed_password="$2b$12$hashedpassword",
                group_role_required=role,
                created_by=creator_id,
                owner_id=creator_id,
            )
            assert user.group_role_required == role

    def test_backward_compatibility_without_group_fields(self) -> None:
        """
        Test backward compatibility - user creation without group fields.

        Given a user without any group fields
        When creating a User
        Then it should work exactly as before
        """
        creator_id = PydanticObjectId()
        user = User(
            email="legacy@example.com",
            username="legacy_user",
            hashed_password="$2b$12$hashedpassword",
            role=UserRole.USER,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.email == "legacy@example.com"
        assert user.username == "legacy_user"
        assert user.role == UserRole.USER
        assert user.group_id is None
        assert user.group_role_required is None


@pytest.mark.unit
class TestUserGroupMethods:
    """Test suite for User group-related instance methods."""

    def test_has_group_role_no_requirement(self) -> None:
        """
        Test has_group_role returns True when no requirement is set.

        Given a user with group_role_required = None
        When checking any role
        Then should return True
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_role_required=None,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.has_group_role(GroupRole.GUEST) is True
        assert user.has_group_role(GroupRole.MEMBER) is True
        assert user.has_group_role(GroupRole.ADMIN) is True
        assert user.has_group_role(GroupRole.OWNER) is True

    def test_has_group_role_hierarchy_guest_requirement(self) -> None:
        """
        Test has_group_role with GUEST requirement.

        Given a user requiring GUEST role
        When checking different roles
        Then all roles should pass (GUEST is lowest)
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_role_required=GroupRole.GUEST,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.has_group_role(GroupRole.GUEST) is True
        assert user.has_group_role(GroupRole.MEMBER) is True
        assert user.has_group_role(GroupRole.ADMIN) is True
        assert user.has_group_role(GroupRole.OWNER) is True

    def test_has_group_role_hierarchy_member_requirement(self) -> None:
        """
        Test has_group_role with MEMBER requirement.

        Given a user requiring MEMBER role
        When checking different roles
        Then only MEMBER and above should pass
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_role_required=GroupRole.MEMBER,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.has_group_role(GroupRole.GUEST) is False  # GUEST < MEMBER
        assert user.has_group_role(GroupRole.MEMBER) is True
        assert user.has_group_role(GroupRole.ADMIN) is True
        assert user.has_group_role(GroupRole.OWNER) is True

    def test_has_group_role_hierarchy_admin_requirement(self) -> None:
        """
        Test has_group_role with ADMIN requirement.

        Given a user requiring ADMIN role
        When checking different roles
        Then only ADMIN and OWNER should pass
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_role_required=GroupRole.ADMIN,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.has_group_role(GroupRole.GUEST) is False
        assert user.has_group_role(GroupRole.MEMBER) is False
        assert user.has_group_role(GroupRole.ADMIN) is True
        assert user.has_group_role(GroupRole.OWNER) is True

    def test_has_group_role_hierarchy_owner_requirement(self) -> None:
        """
        Test has_group_role with OWNER requirement.

        Given a user requiring OWNER role
        When checking different roles
        Then only OWNER should pass
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_role_required=GroupRole.OWNER,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.has_group_role(GroupRole.GUEST) is False
        assert user.has_group_role(GroupRole.MEMBER) is False
        assert user.has_group_role(GroupRole.ADMIN) is False
        assert user.has_group_role(GroupRole.OWNER) is True

    def test_belongs_to_group_with_no_group(self) -> None:
        """
        Test belongs_to_group when user has no group.

        Given a user with group_id = None
        When checking any group
        Then should return False
        """
        creator_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=None,
            created_by=creator_id,
            owner_id=creator_id,
        )

        test_group_id = PydanticObjectId()
        assert user.belongs_to_group(test_group_id) is False

    def test_belongs_to_group_matching_group(self) -> None:
        """
        Test belongs_to_group when group matches.

        Given a user with a specific group_id
        When checking that group
        Then should return True
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.belongs_to_group(group_id) is True

    def test_belongs_to_group_different_group(self) -> None:
        """
        Test belongs_to_group when group doesn't match.

        Given a user with a specific group_id
        When checking a different group
        Then should return False
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        different_group_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.belongs_to_group(different_group_id) is False


@pytest.mark.unit
class TestUserFindByGroupClassMethod:
    """Test suite for User.find_by_group() class method."""

    @pytest.mark.asyncio
    async def test_find_by_group_returns_matching_users(self) -> None:
        """
        Test find_by_group returns users with matching group_id.

        Given multiple users with different groups
        When searching by group_id
        Then should return only matching users
        """
        group_id = PydanticObjectId()
        creator_id = PydanticObjectId()

        # Create mock users
        user1 = User(
            email="user1@example.com",
            username="user1",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )
        user2 = User(
            email="user2@example.com",
            username="user2",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        # Mock find query
        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[user1, user2])

        with patch.object(User, "find", return_value=mock_cursor):
            result = await User.find_by_group(group_id)

            # Verify the find was called with correct query
            User.find.assert_called_once_with({"group_id": group_id, "is_active": True})
            assert len(result) == 2
            assert result[0] == user1
            assert result[1] == user2

    @pytest.mark.asyncio
    async def test_find_by_group_exclude_deleted_by_default(self) -> None:
        """
        Test find_by_group excludes deleted users by default.

        Given find_by_group called without include_deleted
        When executing the query
        Then should filter is_active = True
        """
        group_id = PydanticObjectId()

        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])

        with patch.object(User, "find", return_value=mock_cursor):
            await User.find_by_group(group_id)

            # Verify is_active filter is included
            call_args = User.find.call_args[0][0]
            assert call_args["is_active"] is True

    @pytest.mark.asyncio
    async def test_find_by_group_include_deleted(self) -> None:
        """
        Test find_by_group can include deleted users.

        Given find_by_group called with include_deleted=True
        When executing the query
        Then should not filter by is_active
        """
        group_id = PydanticObjectId()

        mock_cursor = AsyncMock()
        mock_cursor.to_list = AsyncMock(return_value=[])

        with patch.object(User, "find", return_value=mock_cursor):
            await User.find_by_group(group_id, include_deleted=True)

            # Verify is_active filter is NOT included
            call_args = User.find.call_args[0][0]
            assert "is_active" not in call_args
            assert call_args["group_id"] == group_id


@pytest.mark.unit
class TestUserAutoCreateGroupMembershipHook:
    """Test suite for automatic GroupMembership creation hook."""

    @pytest.mark.asyncio
    async def test_hook_creates_membership_when_group_id_set(self) -> None:
        """
        Test hook creates GroupMembership when group_id is set.

        Given a user with group_id
        When the insert hook runs
        Then a GroupMembership should be created
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user_id = PydanticObjectId()
        user = User(
            id=user_id,  # Simulate after insert
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        # Create a mock membership that will be inserted
        created_memberships = []

        async def mock_insert(self):
            created_memberships.append(self)

        with (
            patch.object(
                GroupMembership,
                "find_one",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch.object(GroupMembership, "insert", mock_insert),
        ):
            # Call the hook directly
            await user._auto_create_group_membership()

            # Verify a membership was created
            assert len(created_memberships) == 1
            membership = created_memberships[0]
            assert membership.user_id == user_id
            assert membership.group_id == group_id
            assert membership.role == GroupRole.MEMBER  # Default
            assert membership.status == MembershipStatus.ACTIVE
            assert membership.invited_by == creator_id
            assert membership.created_by == creator_id
            assert membership.owner_id == creator_id

    @pytest.mark.asyncio
    async def test_hook_uses_group_role_required_when_set(self) -> None:
        """
        Test hook uses group_role_required for membership role.

        Given a user with group_id and group_role_required
        When the insert hook runs
        Then membership should have the specified role
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user_id = PydanticObjectId()
        user = User(
            id=user_id,
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            group_role_required=GroupRole.ADMIN,
            created_by=creator_id,
            owner_id=creator_id,
        )

        created_memberships = []

        async def mock_insert(self):
            created_memberships.append(self)

        with (
            patch.object(
                GroupMembership,
                "find_one",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch.object(GroupMembership, "insert", mock_insert),
        ):
            await user._auto_create_group_membership()

            assert len(created_memberships) == 1
            membership = created_memberships[0]
            assert membership.role == GroupRole.ADMIN  # Uses group_role_required

    @pytest.mark.asyncio
    async def test_hook_skips_when_no_group_id(self) -> None:
        """
        Test hook does nothing when group_id is None.

        Given a user without group_id
        When the insert hook runs
        Then no membership should be created
        """
        creator_id = PydanticObjectId()
        user = User(
            id=PydanticObjectId(),
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=None,
            created_by=creator_id,
            owner_id=creator_id,
        )

        created_memberships = []

        async def mock_insert(self):
            created_memberships.append(self)

        with (
            patch.object(GroupMembership, "find_one", new_callable=AsyncMock) as mock_find,
            patch.object(GroupMembership, "insert", mock_insert),
        ):
            await user._auto_create_group_membership()

            # Verify find_one was never called and no membership created
            mock_find.assert_not_called()
            assert len(created_memberships) == 0

    @pytest.mark.asyncio
    async def test_hook_skips_when_user_id_is_none(self) -> None:
        """
        Test hook does nothing when user.id is None.

        Given a user with group_id but id is None (before insert)
        When the hook runs
        Then no membership should be created
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )
        # Ensure id is None
        user.id = None

        created_memberships = []

        async def mock_insert(self):
            created_memberships.append(self)

        with (
            patch.object(GroupMembership, "find_one", new_callable=AsyncMock) as mock_find,
            patch.object(GroupMembership, "insert", mock_insert),
        ):
            await user._auto_create_group_membership()

            mock_find.assert_not_called()
            assert len(created_memberships) == 0

    @pytest.mark.asyncio
    async def test_hook_skips_when_membership_exists(self) -> None:
        """
        Test hook does not create duplicate membership.

        Given a user with group_id and existing membership
        When the insert hook runs
        Then no new membership should be created
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()
        user = User(
            id=PydanticObjectId(),
            email="test@example.com",
            username="testuser",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        # Mock existing membership
        existing_membership = MagicMock()

        created_memberships = []

        async def mock_insert(self):
            created_memberships.append(self)

        with (
            patch.object(
                GroupMembership,
                "find_one",
                new_callable=AsyncMock,
                return_value=existing_membership,
            ),
            patch.object(GroupMembership, "insert", mock_insert),
        ):
            await user._auto_create_group_membership()

            # Verify no new membership was created
            assert len(created_memberships) == 0


@pytest.mark.unit
class TestUserMongoDBSettings:
    """Test suite for MongoDB settings and indexes."""

    def test_collection_name(self) -> None:
        """
        Test collection name is 'users'.

        Given the User model
        When checking Settings
        Then collection name should be 'users'
        """
        assert User.Settings.name == "users"

    def test_indexes_defined(self) -> None:
        """
        Test all required indexes are defined.

        Given the User model
        When checking Settings.indexes
        Then all 5 indexes should be defined
        """
        indexes = User.Settings.indexes
        assert len(indexes) == 5

    def test_unique_email_index(self) -> None:
        """
        Test unique index on email field.

        Given the User indexes
        When checking for email index
        Then it should be unique
        """
        indexes = User.Settings.indexes
        email_index = next((idx for idx in indexes if "email" in str(idx.document)), None)

        assert email_index is not None
        assert email_index.document["unique"] is True

    def test_unique_username_index(self) -> None:
        """
        Test unique index on username field.

        Given the User indexes
        When checking for username index
        Then it should be unique
        """
        indexes = User.Settings.indexes
        username_index = next((idx for idx in indexes if "username" in str(idx.document)), None)

        assert username_index is not None
        assert username_index.document["unique"] is True

    def test_group_id_index(self) -> None:
        """
        Test index on group_id field exists.

        Given the User indexes
        When checking for group_id index
        Then it should exist for efficient group-based queries
        """
        indexes = User.Settings.indexes
        group_index = next(
            (
                idx
                for idx in indexes
                if "group_id" in str(idx.document) and "role" not in str(idx.document)
            ),
            None,
        )

        assert group_index is not None


@pytest.mark.unit
class TestUserRealWorldScenarios:
    """Test suite for real-world usage scenarios with group extension."""

    def test_create_user_with_default_group_member_role(self) -> None:
        """
        Test creating user assigned to a group with MEMBER role.

        Given a new user joining a group
        When creating the user with group_id
        Then user should have default MEMBER role
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()

        user = User(
            email="newmember@example.com",
            username="newmember",
            hashed_password="$2b$12$hashedpassword",
            group_id=group_id,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.group_id == group_id
        assert user.group_role_required is None  # Will default to MEMBER in hook
        assert user.belongs_to_group(group_id)

    def test_create_user_with_group_admin_requirement(self) -> None:
        """
        Test creating user with elevated group role requirement.

        Given a privileged user in a group
        When creating user with ADMIN role requirement
        Then role checks should work correctly
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()

        user = User(
            email="groupadmin@example.com",
            username="groupadmin",
            hashed_password="$2b$12$hashedpassword",
            role=UserRole.USER,  # System role is USER
            group_id=group_id,
            group_role_required=GroupRole.ADMIN,  # But group role is ADMIN
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.role == UserRole.USER
        assert user.group_role_required == GroupRole.ADMIN
        assert user.has_group_role(GroupRole.ADMIN) is True
        assert user.has_group_role(GroupRole.MEMBER) is False

    def test_create_user_without_group_legacy_behavior(self) -> None:
        """
        Test creating user without group (legacy behavior).

        Given a user not associated with any group
        When creating the user
        Then all group methods should handle None gracefully
        """
        creator_id = PydanticObjectId()

        user = User(
            email="standalone@example.com",
            username="standalone",
            hashed_password="$2b$12$hashedpassword",
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.group_id is None
        assert user.group_role_required is None
        assert user.has_group_role(GroupRole.GUEST) is True  # No requirement
        assert user.has_group_role(GroupRole.OWNER) is True
        assert user.belongs_to_group(PydanticObjectId()) is False

    def test_create_super_admin_in_group(self) -> None:
        """
        Test creating super admin who is also in a group.

        Given a super admin who is part of a group
        When creating the user
        Then both system and group roles should be set
        """
        creator_id = PydanticObjectId()
        group_id = PydanticObjectId()

        user = User(
            email="superadmin@example.com",
            username="superadmin",
            hashed_password="$2b$12$hashedpassword",
            role=UserRole.SUPER_ADMIN,
            group_id=group_id,
            group_role_required=GroupRole.OWNER,
            created_by=creator_id,
            owner_id=creator_id,
        )

        assert user.is_super_admin() is True
        assert user.belongs_to_group(group_id) is True
        assert user.has_group_role(GroupRole.OWNER) is True
        assert user.group_role_required == GroupRole.OWNER
