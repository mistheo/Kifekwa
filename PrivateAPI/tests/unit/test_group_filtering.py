"""
Unit tests for group filtering in QueryBuilder.

Tests the group filtering functionality in the QueryBuilder class.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from beanie import PydanticObjectId

from app.api.query import GroupFilterParams, QueryBuilder
from app.core.context.types import UserContext
from app.core.registry import ModelConfig
from app.models.base import BaseFastForgeDocument
from app.models.group import Group
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.models.user import User, UserRole


# Resource model with group_id field for testing group filtering
class GroupFilterResource(BaseFastForgeDocument):
    """Resource model with group_id for group filtering tests."""

    name: str
    group_id: PydanticObjectId | None = None

    class Settings:
        """Beanie settings."""

        name = "test_resources"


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
async def group1(owner_user: User) -> Group:
    """Create first test group."""
    group = Group(
        name="Test Group 1",
        slug="test-group-1",
        description="First test group for unit testing",
        is_public=False,
        created_by=owner_user.id,
        owner_id=owner_user.id,
    )
    await group.insert()
    return group


@pytest.fixture
async def group2(owner_user: User) -> Group:
    """Create second test group."""
    group = Group(
        name="Test Group 2",
        slug="test-group-2",
        description="Second test group for unit testing",
        is_public=False,
        created_by=owner_user.id,
        owner_id=owner_user.id,
    )
    await group.insert()
    return group


@pytest.fixture
async def member_user(group1: Group) -> User:
    """Create a member user in group1."""
    user = User(
        email="member@test.com",
        username="member_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create membership in group1
    membership = GroupMembership(
        user_id=user.id,
        group_id=group1.id,
        role=GroupRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership.insert()

    return user


@pytest.fixture
async def multi_group_user(group1: Group, group2: Group) -> User:
    """Create a user who is member of both groups."""
    user = User(
        email="multigroup@test.com",
        username="multigroup_user",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_by=PydanticObjectId(),
        owner_id=PydanticObjectId(),
    )
    await user.insert()

    # Create membership in group1
    membership1 = GroupMembership(
        user_id=user.id,
        group_id=group1.id,
        role=GroupRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership1.insert()

    # Create membership in group2
    membership2 = GroupMembership(
        user_id=user.id,
        group_id=group2.id,
        role=GroupRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        joined_at=datetime.now(UTC),
        created_by=user.id,
        owner_id=user.id,
    )
    await membership2.insert()

    return user


@pytest.fixture
async def group1_resources(
    group1: Group,
    owner_user: User,
    init_test_db: None,  # noqa: ARG001
    mock_db: Any,
) -> list[GroupFilterResource]:
    """Create resources associated with group1."""
    # Initialize Beanie for GroupFilterResource model
    from beanie import init_beanie

    await init_beanie(
        database=mock_db.test_db,
        document_models=[User, Group, GroupMembership, GroupFilterResource],
    )

    resources = []
    for i in range(3):
        resource = GroupFilterResource(
            name=f"Resource {i + 1} in Group 1",
            group_id=group1.id,
            created_by=owner_user.id,
            owner_id=owner_user.id,
        )
        await resource.insert()
        resources.append(resource)
    return resources


@pytest.fixture
async def group2_resources(
    group2: Group,
    owner_user: User,
    init_test_db: None,  # noqa: ARG001
) -> list[GroupFilterResource]:
    """Create resources associated with group2."""
    resources = []
    for i in range(2):
        resource = GroupFilterResource(
            name=f"Resource {i + 1} in Group 2",
            group_id=group2.id,
            created_by=owner_user.id,
            owner_id=owner_user.id,
        )
        await resource.insert()
        resources.append(resource)
    return resources


@pytest.fixture
def resource_model_config() -> ModelConfig:
    """Create a mock model config for testing."""
    return ModelConfig(
        model_class=GroupFilterResource,
        table_name="test_resources",
        filterable_fields={"name", "group_id"},
        sortable_fields={"name", "created_at"},
        field_visibility={},
    )


@pytest.mark.unit
class TestGroupFilterParams:
    """Test suite for GroupFilterParams."""

    def test_default_values(self) -> None:
        """Test default values for GroupFilterParams."""
        params = GroupFilterParams()

        assert params.group_id is None
        assert params.my_groups is False

    def test_group_id_validation_valid(self) -> None:
        """Test valid group_id format."""
        valid_id = "507f1f77bcf86cd799439011"
        params = GroupFilterParams(group_id=valid_id)

        assert params.group_id == valid_id

    def test_group_id_validation_invalid_length(self) -> None:
        """Test invalid group_id length."""
        with pytest.raises(ValueError, match="must be a valid 24-character hex string"):
            GroupFilterParams(group_id="invalid")

    def test_group_id_validation_empty_string(self) -> None:
        """Test empty string returns None."""
        params = GroupFilterParams(group_id="")

        assert params.group_id is None

    def test_group_id_validation_whitespace(self) -> None:
        """Test whitespace-only string returns None."""
        params = GroupFilterParams(group_id="   ")

        assert params.group_id is None

    def test_my_groups_true(self) -> None:
        """Test setting my_groups to True."""
        params = GroupFilterParams(my_groups=True)

        assert params.my_groups is True
        assert params.group_id is None


@pytest.mark.unit
class TestGroupFiltering:
    """Test suite for group filtering in QueryBuilder."""

    async def test_filter_by_specific_group(
        self,
        group1: Group,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test filtering resources by specific group_id."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        group_filters = GroupFilterParams(group_id=str(group1.id))

        query = await builder.build_query(group_filters=group_filters)
        results = await query.to_list()

        # Should only return resources from group1 (3 resources)
        assert len(results) == 3
        for result in results:
            assert result.group_id == group1.id
            assert result.name in [
                "Resource 1 in Group 1",
                "Resource 2 in Group 1",
                "Resource 3 in Group 1",
            ]

    async def test_filter_by_my_groups_single(
        self,
        member_user: User,
        group1: Group,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test filtering resources by user's groups (single group)."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        user_context = UserContext(
            id=str(member_user.id),
            email=member_user.email,
            username=member_user.username,
            role=UserRole.USER,
        )

        group_filters = GroupFilterParams(my_groups=True)

        query = await builder.build_query(group_filters=group_filters, user=user_context)
        results = await query.to_list()

        # Should only return resources from group1 (member_user is only in group1)
        assert len(results) == 3
        for result in results:
            assert result.group_id == group1.id

    async def test_filter_by_my_groups_multiple(
        self,
        multi_group_user: User,
        group1: Group,
        group2: Group,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test filtering resources by user's groups (multiple groups)."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        user_context = UserContext(
            id=str(multi_group_user.id),
            email=multi_group_user.email,
            username=multi_group_user.username,
            role=UserRole.USER,
        )

        group_filters = GroupFilterParams(my_groups=True)

        query = await builder.build_query(group_filters=group_filters, user=user_context)
        results = await query.to_list()

        # Should return resources from both groups
        assert len(results) == 5
        group_ids = {result.group_id for result in results}
        assert group_ids == {group1.id, group2.id}

    async def test_filter_by_my_groups_no_memberships(
        self,
        owner_user: User,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test filtering when user has no group memberships."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        # Create a new user with no memberships
        new_user = User(
            email="nomembership@test.com",
            username="nomembership_user",
            hashed_password="hashed_password",
            role=UserRole.USER,
            created_by=PydanticObjectId(),
            owner_id=PydanticObjectId(),
        )
        await new_user.insert()

        user_context = UserContext(
            id=str(new_user.id),
            email=new_user.email,
            username=new_user.username,
            role=UserRole.USER,
        )

        group_filters = GroupFilterParams(my_groups=True)

        query = await builder.build_query(group_filters=group_filters, user=user_context)
        results = await query.to_list()

        # Should return no results
        assert len(results) == 0

    async def test_no_group_filter(
        self,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test query without group filtering returns all resources."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        group_filters = GroupFilterParams()

        query = await builder.build_query(group_filters=group_filters)
        results = await query.to_list()

        # Should return all resources (5 total: 3 from group1 + 2 from group2)
        assert len(results) == 5

    async def test_count_total_with_group_filter(
        self,
        group1: Group,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test count_total includes group filtering."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        group_filters = GroupFilterParams(group_id=str(group1.id))

        total = await builder.count_total(group_filters=group_filters)

        # Should count only resources from group1
        assert total == 3

    async def test_count_total_with_my_groups(
        self,
        multi_group_user: User,
        group1_resources: list[GroupFilterResource],
        group2_resources: list[GroupFilterResource],
        resource_model_config: ModelConfig,
    ) -> None:
        """Test count_total with my_groups filtering."""
        builder = QueryBuilder(GroupFilterResource, resource_model_config)

        user_context = UserContext(
            id=str(multi_group_user.id),
            email=multi_group_user.email,
            username=multi_group_user.username,
            role=UserRole.USER,
        )

        group_filters = GroupFilterParams(my_groups=True)

        total = await builder.count_total(group_filters=group_filters, user=user_context)

        # Should count resources from both groups
        assert total == 5
