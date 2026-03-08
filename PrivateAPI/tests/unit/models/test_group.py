"""
Unit tests for Group model.

This module contains comprehensive tests for the Group model including
field validation, slug generation, color validation, and index configuration.
"""

from unittest.mock import MagicMock, patch

import pytest
from beanie import PydanticObjectId
from pydantic import ValidationError

from app.models.group import Group


@pytest.fixture(autouse=True)
def mock_beanie_collection():
    """Mock Beanie collection to avoid database initialization during tests."""
    with patch.object(Group, "get_pymongo_collection", return_value=MagicMock()):
        yield


@pytest.mark.unit
class TestGroupModel:
    """Test suite for Group model basic functionality."""

    def test_group_creation_with_all_fields(self) -> None:
        """
        Test creating a Group with all fields.

        Given all group fields
        When creating a Group instance
        Then all fields should be set correctly
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Python Developers",
            slug="python-developers",
            description="Community for Python enthusiasts",
            avatar_url="https://example.com/avatar.png",
            color="#3B82F6",
            is_public=True,
            max_members=100,
            allow_invitations=True,
            require_approval=False,
            member_count=5,
            resource_count=10,
            tags=["python", "programming", "community"],
            settings={"theme": "dark", "notifications": {"email": True}},
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.name == "Python Developers"
        assert group.slug == "python-developers"
        assert group.description == "Community for Python enthusiasts"
        assert group.avatar_url == "https://example.com/avatar.png"
        assert group.color == "#3B82F6"
        assert group.is_public is True
        assert group.max_members == 100
        assert group.allow_invitations is True
        assert group.require_approval is False
        assert group.member_count == 5
        assert group.resource_count == 10
        assert group.tags == ["python", "programming", "community"]
        assert group.settings == {"theme": "dark", "notifications": {"email": True}}

    def test_group_creation_with_minimal_fields(self) -> None:
        """
        Test creating a Group with minimal required fields.

        Given only required fields (name)
        When creating a Group instance
        Then default values should be set
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Engineering Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.name == "Engineering Team"
        assert group.slug == "engineering-team"  # Auto-generated
        assert group.description is None
        assert group.avatar_url is None
        assert group.color == "#3B82F6"  # Default color
        assert group.is_public is False  # Default private
        assert group.max_members is None  # Unlimited
        assert group.allow_invitations is True  # Default
        assert group.require_approval is False  # Default
        assert group.member_count == 0  # Default
        assert group.resource_count == 0  # Default
        assert group.tags == []  # Empty list
        assert group.settings == {}  # Empty dict

    def test_group_soft_delete_enabled(self) -> None:
        """
        Test that soft delete is enabled for groups.

        Given a Group model
        When checking soft delete configuration
        Then it should be enabled
        """
        assert Group._soft_delete_enabled is True


@pytest.mark.unit
class TestGroupSlugGeneration:
    """Test suite for slug auto-generation."""

    def test_slug_auto_generated_from_name(self) -> None:
        """
        Test slug is auto-generated from name.

        Given a group name without slug
        When creating a Group
        Then slug should be generated from name
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Python Developers",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "python-developers"

    def test_slug_converts_to_lowercase(self) -> None:
        """
        Test slug is converted to lowercase.

        Given a name with uppercase letters
        When slug is generated
        Then slug should be all lowercase
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="ENGINEERING TEAM",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "engineering-team"

    def test_slug_replaces_spaces_with_hyphens(self) -> None:
        """
        Test slug replaces spaces with hyphens.

        Given a name with spaces
        When slug is generated
        Then spaces should be replaced with hyphens
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Data Science Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "data-science-team"

    def test_slug_removes_special_characters(self) -> None:
        """
        Test slug removes special characters.

        Given a name with special characters
        When slug is generated
        Then special characters should be removed
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team #1 @ Company!",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "team-1-company"

    def test_slug_removes_consecutive_hyphens(self) -> None:
        """
        Test slug removes consecutive hyphens.

        Given a name that would create consecutive hyphens
        When slug is generated
        Then consecutive hyphens should be collapsed
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team   #1   @   Company",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "team-1-company"

    def test_slug_removes_leading_trailing_hyphens(self) -> None:
        """
        Test slug removes leading/trailing hyphens.

        Given a name that would create leading/trailing hyphens
        When slug is generated
        Then they should be removed
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="  Team 1  ",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "team-1"

    def test_slug_custom_provided(self) -> None:
        """
        Test custom slug can be provided.

        Given a custom slug
        When creating a Group
        Then custom slug should be used
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Python Developers",
            slug="py-devs",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "py-devs"

    def test_slug_validation_invalid_characters(self) -> None:
        """
        Test slug validation rejects invalid characters.

        Given a slug with uppercase or special characters
        When creating a Group
        Then ValueError should be raised
        """
        owner_id = PydanticObjectId()

        with pytest.raises(ValueError, match="lowercase alphanumeric with hyphens"):
            Group(
                name="Team",
                slug="Invalid_Slug",
                created_by=owner_id,
                owner_id=owner_id,
            )

    def test_slug_validation_allows_valid_format(self) -> None:
        """
        Test slug validation allows valid format.

        Given a valid slug (lowercase, alphanumeric, hyphens)
        When creating a Group
        Then slug should be accepted
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            slug="valid-slug-123",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "valid-slug-123"


@pytest.mark.unit
class TestGroupColorValidation:
    """Test suite for color field validation."""

    def test_color_valid_hex_format(self) -> None:
        """
        Test valid hex color is accepted.

        Given a valid hex color
        When creating a Group
        Then color should be accepted and normalized
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            color="#3b82f6",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.color == "#3B82F6"  # Normalized to uppercase

    def test_color_normalized_to_uppercase(self) -> None:
        """
        Test color is normalized to uppercase.

        Given a lowercase hex color
        When creating a Group
        Then color should be converted to uppercase
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            color="#abcdef",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.color == "#ABCDEF"

    def test_color_invalid_format_no_hash(self) -> None:
        """
        Test invalid color without hash symbol.

        Given a color without # prefix
        When creating a Group
        Then ValidationError should be raised
        """
        owner_id = PydanticObjectId()

        with pytest.raises(ValidationError, match="String should match pattern"):
            Group(
                name="Team",
                color="3B82F6",
                created_by=owner_id,
                owner_id=owner_id,
            )

    def test_color_invalid_format_wrong_length(self) -> None:
        """
        Test invalid color with wrong length.

        Given a color with wrong number of digits
        When creating a Group
        Then ValidationError should be raised
        """
        owner_id = PydanticObjectId()

        with pytest.raises(ValidationError, match="String should match pattern"):
            Group(
                name="Team",
                color="#3B82",
                created_by=owner_id,
                owner_id=owner_id,
            )

    def test_color_invalid_format_non_hex_chars(self) -> None:
        """
        Test invalid color with non-hex characters.

        Given a color with invalid characters
        When creating a Group
        Then ValidationError should be raised
        """
        owner_id = PydanticObjectId()

        with pytest.raises(ValidationError, match="String should match pattern"):
            Group(
                name="Team",
                color="#GGGGGG",
                created_by=owner_id,
                owner_id=owner_id,
            )

    def test_color_default_value(self) -> None:
        """
        Test default color is set.

        Given no color specified
        When creating a Group
        Then default blue color should be used
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.color == "#3B82F6"


@pytest.mark.unit
class TestGroupTagsValidation:
    """Test suite for tags field validation."""

    def test_tags_normalized_to_lowercase(self) -> None:
        """
        Test tags are normalized to lowercase.

        Given tags with mixed case
        When creating a Group
        Then tags should be converted to lowercase
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            tags=["Python", "PROGRAMMING", "Community"],
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.tags == ["python", "programming", "community"]

    def test_tags_duplicates_removed(self) -> None:
        """
        Test duplicate tags are removed.

        Given tags with duplicates
        When creating a Group
        Then duplicates should be removed
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            tags=["python", "Python", "PYTHON", "programming"],
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.tags == ["python", "programming"]

    def test_tags_empty_tags_removed(self) -> None:
        """
        Test empty tags are removed.

        Given tags list with empty strings
        When creating a Group
        Then empty strings should be filtered out
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            tags=["python", "", "  ", "programming"],
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.tags == ["python", "programming"]

    def test_tags_whitespace_stripped(self) -> None:
        """
        Test whitespace is stripped from tags.

        Given tags with surrounding whitespace
        When creating a Group
        Then whitespace should be removed
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            tags=["  python  ", " programming "],
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.tags == ["python", "programming"]

    def test_tags_exceeds_max_length(self) -> None:
        """
        Test tag exceeding max length is rejected.

        Given a tag longer than 50 characters
        When creating a Group
        Then ValueError should be raised
        """
        owner_id = PydanticObjectId()
        long_tag = "a" * 51

        with pytest.raises(ValueError, match="exceeds 50 characters"):
            Group(
                name="Team",
                tags=[long_tag],
                created_by=owner_id,
                owner_id=owner_id,
            )

    def test_tags_empty_list_default(self) -> None:
        """
        Test default tags is empty list.

        Given no tags specified
        When creating a Group
        Then tags should be empty list
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.tags == []


@pytest.mark.unit
class TestGroupConfigurationFields:
    """Test suite for configuration field defaults and validation."""

    def test_is_public_default_false(self) -> None:
        """
        Test is_public defaults to False.

        Given no is_public specified
        When creating a Group
        Then it should be private by default
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.is_public is False

    def test_max_members_none_unlimited(self) -> None:
        """
        Test max_members None means unlimited.

        Given no max_members specified
        When creating a Group
        Then it should be None (unlimited)
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.max_members is None

    def test_allow_invitations_default_true(self) -> None:
        """
        Test allow_invitations defaults to True.

        Given no allow_invitations specified
        When creating a Group
        Then members should be able to invite by default
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.allow_invitations is True

    def test_require_approval_default_false(self) -> None:
        """
        Test require_approval defaults to False.

        Given no require_approval specified
        When creating a Group
        Then approval should not be required by default
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.require_approval is False

    def test_member_count_default_zero(self) -> None:
        """
        Test member_count defaults to 0.

        Given no member_count specified
        When creating a Group
        Then it should start at 0
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.member_count == 0

    def test_resource_count_default_zero(self) -> None:
        """
        Test resource_count defaults to 0.

        Given no resource_count specified
        When creating a Group
        Then it should start at 0
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.resource_count == 0


@pytest.mark.unit
class TestGroupMetadataFields:
    """Test suite for metadata field defaults."""

    def test_settings_default_empty_dict(self) -> None:
        """
        Test settings defaults to empty dict.

        Given no settings specified
        When creating a Group
        Then it should be empty dict
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Team",
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.settings == {}

    def test_settings_custom_values(self) -> None:
        """
        Test custom settings can be stored.

        Given custom settings dict
        When creating a Group
        Then settings should be stored correctly
        """
        owner_id = PydanticObjectId()
        custom_settings = {
            "theme": "dark",
            "notifications": {"email": True, "push": False},
            "features": {"chat": True, "wiki": False},
        }
        group = Group(
            name="Team",
            settings=custom_settings,
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.settings == custom_settings


@pytest.mark.unit
class TestGroupMongoDBSettings:
    """Test suite for MongoDB settings and indexes."""

    def test_collection_name(self) -> None:
        """
        Test collection name is 'groups'.

        Given the Group model
        When checking Settings
        Then collection name should be 'groups'
        """
        assert Group.Settings.name == "groups"

    def test_indexes_defined(self) -> None:
        """
        Test all required indexes are defined.

        Given the Group model
        When checking Settings.indexes
        Then all 6 indexes should be defined
        """
        indexes = Group.Settings.indexes
        assert len(indexes) == 6

    def test_unique_name_index(self) -> None:
        """
        Test unique index on name field.

        Given the Group indexes
        When checking for name index
        Then it should be unique
        """
        indexes = Group.Settings.indexes
        name_index = next((idx for idx in indexes if "name" in str(idx.document)), None)

        assert name_index is not None
        assert name_index.document["unique"] is True

    def test_unique_slug_index(self) -> None:
        """
        Test unique index on slug field.

        Given the Group indexes
        When checking for slug index
        Then it should be unique
        """
        indexes = Group.Settings.indexes
        slug_index = next(
            (idx for idx in indexes if idx.document.get("name") == "unique_slug"), None
        )

        assert slug_index is not None
        assert slug_index.document["unique"] is True

    def test_is_public_index(self) -> None:
        """
        Test index on is_public field.

        Given the Group indexes
        When checking for is_public index
        Then it should exist
        """
        indexes = Group.Settings.indexes
        is_public_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_is_public"),
            None,
        )

        assert is_public_index is not None

    def test_created_by_index(self) -> None:
        """
        Test index on created_by field.

        Given the Group indexes
        When checking for created_by index
        Then it should exist
        """
        indexes = Group.Settings.indexes
        created_by_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_created_by"),
            None,
        )

        assert created_by_index is not None

    def test_composite_index(self) -> None:
        """
        Test composite index on is_public and created_at.

        Given the Group indexes
        When checking for composite index
        Then it should exist with both fields
        """
        indexes = Group.Settings.indexes
        composite_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_public_created"),
            None,
        )

        assert composite_index is not None

    def test_fulltext_index(self) -> None:
        """
        Test full-text index on name, description, tags.

        Given the Group indexes
        When checking for full-text index
        Then it should exist
        """
        indexes = Group.Settings.indexes
        fulltext_index = next(
            (idx for idx in indexes if idx.document.get("name") == "idx_fulltext_search"),
            None,
        )

        assert fulltext_index is not None


@pytest.mark.unit
class TestGroupRealWorldScenarios:
    """Test suite for real-world usage scenarios."""

    def test_create_public_community_group(self) -> None:
        """
        Test creating a public community group.

        Given typical public community settings
        When creating a Group
        Then it should be configured correctly
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Python Developers Community",
            description="A welcoming community for Python developers of all levels",
            is_public=True,
            max_members=1000,
            allow_invitations=True,
            require_approval=False,
            tags=["python", "programming", "community", "learning"],
            color="#3776AB",  # Python blue
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "python-developers-community"
        assert group.is_public is True
        assert group.max_members == 1000
        assert group.require_approval is False
        assert len(group.tags) == 4

    def test_create_private_team_with_approval(self) -> None:
        """
        Test creating a private team with approval required.

        Given typical private team settings
        When creating a Group
        Then it should be configured correctly
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Engineering Team",
            description="Internal engineering team for core product development",
            is_public=False,
            max_members=50,
            allow_invitations=False,
            require_approval=True,
            tags=["engineering", "internal", "team"],
            color="#10B981",  # Green
            settings={"department": "engineering", "slack_channel": "#eng-team"},
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.slug == "engineering-team"
        assert group.is_public is False
        assert group.allow_invitations is False
        assert group.require_approval is True
        assert "engineering" in group.tags

    def test_create_unlimited_open_group(self) -> None:
        """
        Test creating an unlimited open group.

        Given unlimited members and open access
        When creating a Group
        Then it should allow unlimited members
        """
        owner_id = PydanticObjectId()
        group = Group(
            name="Open Source Contributors",
            description="Anyone can join and contribute!",
            is_public=True,
            max_members=None,  # Unlimited
            allow_invitations=True,
            require_approval=False,
            created_by=owner_id,
            owner_id=owner_id,
        )

        assert group.max_members is None
        assert group.is_public is True
        assert group.allow_invitations is True
