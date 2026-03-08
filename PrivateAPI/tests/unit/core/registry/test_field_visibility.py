"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

import pytest

from app.core.registry import FieldVisibilityConfig


@pytest.mark.unit
class TestFieldVisibilityConfig:
    """Tests for FieldVisibilityConfig dataclass."""

    def test_field_visibility_defaults(self) -> None:
        """Test FieldVisibilityConfig default values."""
        config = FieldVisibilityConfig()
        assert config.public == []
        assert config.users == []
        assert config.owner == []
        assert config.admin == []
        assert config.groups == {}

    def test_field_visibility_with_values(self) -> None:
        """Test FieldVisibilityConfig with custom values."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            users=["id", "name", "email"],
            owner=["id", "name", "email", "phone"],
            admin=["id", "name", "email", "phone", "created_at", "updated_at"],
            groups={"vip": ["discount"], "staff": ["internal_notes"]},
        )

        assert config.public == ["id", "name"]
        assert config.users == ["id", "name", "email"]
        assert config.owner == ["id", "name", "email", "phone"]
        assert config.admin == ["id", "name", "email", "phone", "created_at", "updated_at"]
        assert config.groups == {"vip": ["discount"], "staff": ["internal_notes"]}

    def test_field_visibility_immutable(self) -> None:
        """Test that FieldVisibilityConfig is immutable (frozen)."""
        config = FieldVisibilityConfig(public=["id", "name"])

        with pytest.raises(AttributeError):
            config.public = ["id"]

    def test_get_fields_for_level_public(self) -> None:
        """Test get_fields_for_level for public level."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            users=["id", "name", "email"],
        )

        fields = config.get_fields_for_level("public")
        assert fields == ["id", "name"]

    def test_get_fields_for_level_users(self) -> None:
        """Test get_fields_for_level for users level."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            users=["id", "name", "email"],
        )

        fields = config.get_fields_for_level("users")
        assert fields == ["id", "name", "email"]

    def test_get_fields_for_level_owner(self) -> None:
        """Test get_fields_for_level for owner level."""
        config = FieldVisibilityConfig(
            owner=["id", "name", "email", "phone"],
        )

        fields = config.get_fields_for_level("owner")
        assert fields == ["id", "name", "email", "phone"]

    def test_get_fields_for_level_admin(self) -> None:
        """Test get_fields_for_level for admin level."""
        config = FieldVisibilityConfig(
            admin=["id", "name", "email", "phone", "created_at"],
        )

        fields = config.get_fields_for_level("admin")
        assert fields == ["id", "name", "email", "phone", "created_at"]

    def test_get_fields_for_level_unknown(self) -> None:
        """Test get_fields_for_level for unknown level returns empty list."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
        )

        fields = config.get_fields_for_level("unknown")
        assert fields == []

    def test_get_fields_for_level_empty(self) -> None:
        """Test get_fields_for_level when level has no fields."""
        config = FieldVisibilityConfig()

        fields = config.get_fields_for_level("public")
        assert fields == []

    def test_get_all_listed_fields_empty(self) -> None:
        """Test get_all_listed_fields with no fields configured."""
        config = FieldVisibilityConfig()

        fields = config.get_all_listed_fields()
        assert fields == []

    def test_get_all_listed_fields_single_level(self) -> None:
        """Test get_all_listed_fields with one level."""
        config = FieldVisibilityConfig(public=["id", "name", "email"])

        fields = config.get_all_listed_fields()
        assert fields == ["email", "id", "name"]  # Sorted

    def test_get_all_listed_fields_multiple_levels(self) -> None:
        """Test get_all_listed_fields with multiple levels."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            users=["id", "name", "email"],
            owner=["id", "name", "email", "phone"],
            admin=["id", "name", "email", "phone", "created_at"],
        )

        fields = config.get_all_listed_fields()
        # Should contain unique fields from all levels, sorted
        assert fields == ["created_at", "email", "id", "name", "phone"]

    def test_get_all_listed_fields_with_groups(self) -> None:
        """Test get_all_listed_fields includes group fields."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            groups={"vip": ["discount", "id"], "staff": ["internal_notes"]},
        )

        fields = config.get_all_listed_fields()
        # Should include fields from all groups
        assert fields == ["discount", "id", "internal_notes", "name"]

    def test_get_all_listed_fields_deduplication(self) -> None:
        """Test that get_all_listed_fields removes duplicates."""
        config = FieldVisibilityConfig(
            public=["id", "name", "id"],  # Duplicate in same level
            users=["id", "name", "email"],  # id and name overlap with public
            groups={"vip": ["id", "discount"]},  # id overlaps again
        )

        fields = config.get_all_listed_fields()
        # Each field should appear only once
        assert fields == ["discount", "email", "id", "name"]
        assert fields.count("id") == 1

    def test_get_all_listed_fields_sorting(self) -> None:
        """Test that get_all_listed_fields returns sorted results."""
        config = FieldVisibilityConfig(
            public=["zebra", "apple", "monkey"],
            users=["banana", "cat"],
        )

        fields = config.get_all_listed_fields()
        # Should be alphabetically sorted
        assert fields == ["apple", "banana", "cat", "monkey", "zebra"]

    def test_field_visibility_with_empty_groups(self) -> None:
        """Test FieldVisibilityConfig with empty group dict."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            groups={},
        )

        fields = config.get_all_listed_fields()
        assert fields == ["id", "name"]

    def test_field_visibility_with_group_empty_lists(self) -> None:
        """Test FieldVisibilityConfig with groups having empty field lists."""
        config = FieldVisibilityConfig(
            public=["id", "name"],
            groups={"vip": [], "staff": []},
        )

        fields = config.get_all_listed_fields()
        assert fields == ["id", "name"]

    def test_field_visibility_complex_scenario(self) -> None:
        """Test FieldVisibilityConfig with complex real-world scenario."""
        config = FieldVisibilityConfig(
            public=["id", "username", "avatar_url"],
            users=["id", "username", "avatar_url", "email", "bio"],
            owner=[
                "id",
                "username",
                "avatar_url",
                "email",
                "bio",
                "phone",
                "preferences",
            ],
            admin=[
                "id",
                "username",
                "avatar_url",
                "email",
                "bio",
                "phone",
                "preferences",
                "created_at",
                "updated_at",
                "last_login",
                "ip_address",
            ],
            groups={
                "premium": ["premium_features", "discount_rate"],
                "moderator": ["moderation_tools", "user_reports"],
                "beta_tester": ["beta_features"],
            },
        )

        # Test individual levels
        assert len(config.get_fields_for_level("public")) == 3
        assert len(config.get_fields_for_level("users")) == 5
        assert len(config.get_fields_for_level("owner")) == 7
        assert len(config.get_fields_for_level("admin")) == 11

        # Test all fields
        all_fields = config.get_all_listed_fields()
        # 11 from admin + 5 from groups
        # premium_features, discount_rate, moderation_tools, user_reports, beta_features
        assert len(all_fields) == 16  # All unique fields
        assert "premium_features" in all_fields
        assert "moderation_tools" in all_fields
        assert "beta_features" in all_fields

        # Verify sorting
        assert all_fields == sorted(all_fields)
