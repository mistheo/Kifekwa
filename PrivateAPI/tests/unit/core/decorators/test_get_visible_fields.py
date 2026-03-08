"""
Unit tests for get_visible_fields() function.

Tests the field visibility resolution algorithm for different access levels,
ownership, admin status, group memberships, and strict/hierarchical modes.
"""

from __future__ import annotations

import pytest

from app.core.decorators import get_visible_fields
from app.core.registry import FieldVisibilityConfig


@pytest.fixture
def basic_config() -> FieldVisibilityConfig:
    """Create a basic field visibility configuration for testing."""
    return FieldVisibilityConfig(
        public=["id", "name"],
        users=["email"],
        owner=["phone"],
        admin=["internal_notes"],
        groups={"premium": ["discount"], "vip": ["vip_perks"]},
    )


@pytest.mark.unit
class TestGetVisibleFieldsPublic:
    """Tests for public access level (unauthenticated users)."""

    def test_public_level_non_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test public access includes public fields + system fields."""
        fields = get_visible_fields(basic_config, access_level="public")

        # Should include public fields
        assert "id" in fields
        assert "name" in fields

        # Should include system fields
        assert "public_id" in fields
        assert "created_at" in fields
        assert "updated_at" in fields
        assert "is_active" in fields
        assert "deleted_at" in fields

        # Should NOT include higher level fields
        assert "email" not in fields
        assert "phone" not in fields
        assert "internal_notes" not in fields

    def test_public_level_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test public access in strict mode only includes public fields."""
        fields = get_visible_fields(basic_config, access_level="public", strict=True)

        # Should include public fields
        assert "id" in fields
        assert "name" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include higher level fields
        assert "email" not in fields
        assert "phone" not in fields

    def test_no_access_level_defaults_to_public(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that None access level defaults to public."""
        fields = get_visible_fields(basic_config)

        assert "id" in fields
        assert "name" in fields
        assert "email" not in fields

    def test_public_without_system_fields(self, basic_config: FieldVisibilityConfig) -> None:
        """Test public access without system fields."""
        fields = get_visible_fields(
            basic_config, access_level="public", include_system_fields=False
        )

        assert "id" in fields
        assert "name" in fields

        # Should NOT include system fields
        assert "public_id" not in fields
        assert "created_at" not in fields


@pytest.mark.unit
class TestGetVisibleFieldsUsers:
    """Tests for users access level (authenticated users)."""

    def test_users_level_non_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test users access includes public + users fields (hierarchical)."""
        fields = get_visible_fields(basic_config, access_level="users")

        # Should include public fields (inherited)
        assert "id" in fields
        assert "name" in fields

        # Should include users fields
        assert "email" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include higher level fields
        assert "phone" not in fields
        assert "internal_notes" not in fields

    def test_users_level_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test users access in strict mode only includes users fields."""
        fields = get_visible_fields(basic_config, access_level="users", strict=True)

        # Should include users fields only
        assert "email" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include public fields (strict mode)
        assert "id" not in fields
        assert "name" not in fields

        # Should NOT include higher level fields
        assert "phone" not in fields

    def test_users_with_group_membership(self, basic_config: FieldVisibilityConfig) -> None:
        """Test users access with premium group membership."""
        fields = get_visible_fields(basic_config, access_level="users", user_groups=["premium"])

        # Should include public + users fields
        assert "id" in fields
        assert "email" in fields

        # Should include premium group fields
        assert "discount" in fields

        # Should NOT include other groups
        assert "vip_perks" not in fields

    def test_users_with_multiple_groups(self, basic_config: FieldVisibilityConfig) -> None:
        """Test users access with multiple group memberships."""
        fields = get_visible_fields(
            basic_config, access_level="users", user_groups=["premium", "vip"]
        )

        # Should include both group fields
        assert "discount" in fields
        assert "vip_perks" in fields


@pytest.mark.unit
class TestGetVisibleFieldsOwner:
    """Tests for owner access level (resource owners)."""

    def test_owner_level_non_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test owner access includes public + users + owner fields."""
        fields = get_visible_fields(basic_config, access_level="users", is_owner=True)

        # Should include public fields
        assert "id" in fields
        assert "name" in fields

        # Should include users fields
        assert "email" in fields

        # Should include owner fields
        assert "phone" in fields

        # Should NOT include admin fields
        assert "internal_notes" not in fields

    def test_owner_level_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test owner access in strict mode only includes owner fields."""
        fields = get_visible_fields(basic_config, access_level="owner", is_owner=True, strict=True)

        # Should include owner fields only
        assert "phone" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include lower level fields in strict mode
        assert "id" not in fields
        assert "email" not in fields

    def test_owner_requires_users_level(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that owner flag requires at least users access level."""
        # Public user with owner flag should not see owner fields
        fields = get_visible_fields(basic_config, access_level="public", is_owner=True)

        assert "id" in fields
        assert "email" not in fields
        assert "phone" not in fields

    def test_owner_with_groups(self, basic_config: FieldVisibilityConfig) -> None:
        """Test owner access with group membership."""
        fields = get_visible_fields(
            basic_config,
            access_level="users",
            is_owner=True,
            user_groups=["premium"],
        )

        # Should include all owner fields + premium group
        assert "phone" in fields
        assert "discount" in fields


@pytest.mark.unit
class TestGetVisibleFieldsAdmin:
    """Tests for admin access level (administrators)."""

    def test_admin_level_non_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test admin access includes all fields from all levels."""
        fields = get_visible_fields(basic_config, is_admin=True)

        # Should include all level fields
        assert "id" in fields
        assert "name" in fields
        assert "email" in fields
        assert "phone" in fields
        assert "internal_notes" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include group fields (unless explicitly in groups)
        assert "discount" not in fields

    def test_admin_level_strict(self, basic_config: FieldVisibilityConfig) -> None:
        """Test admin access in strict mode only includes admin fields."""
        fields = get_visible_fields(basic_config, is_admin=True, strict=True)

        # Should include admin fields only
        assert "internal_notes" in fields

        # Should include system fields
        assert "public_id" in fields

        # Should NOT include lower level fields in strict mode
        assert "id" not in fields
        assert "email" not in fields

    def test_admin_with_groups(self, basic_config: FieldVisibilityConfig) -> None:
        """Test admin access with group membership."""
        fields = get_visible_fields(basic_config, is_admin=True, user_groups=["premium", "vip"])

        # Should include all level fields + all group fields
        assert "internal_notes" in fields
        assert "discount" in fields
        assert "vip_perks" in fields

    def test_admin_overrides_access_level(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that is_admin flag overrides access_level parameter."""
        fields = get_visible_fields(basic_config, access_level="public", is_admin=True)

        # Should see admin fields despite public access level
        assert "internal_notes" in fields
        assert "id" in fields


@pytest.mark.unit
class TestGetVisibleFieldsGroups:
    """Tests for group-based field visibility."""

    def test_single_group(self, basic_config: FieldVisibilityConfig) -> None:
        """Test single group membership adds group fields."""
        fields = get_visible_fields(basic_config, access_level="users", user_groups=["premium"])

        assert "discount" in fields
        assert "vip_perks" not in fields

    def test_multiple_groups(self, basic_config: FieldVisibilityConfig) -> None:
        """Test multiple group memberships add all group fields."""
        fields = get_visible_fields(
            basic_config, access_level="users", user_groups=["premium", "vip"]
        )

        assert "discount" in fields
        assert "vip_perks" in fields

    def test_nonexistent_group(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that nonexistent group is silently ignored."""
        fields = get_visible_fields(basic_config, access_level="users", user_groups=["nonexistent"])

        # Should not raise error, just skip the group
        assert "discount" not in fields
        assert "email" in fields  # Normal fields still work

    def test_empty_groups_list(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that empty groups list works correctly."""
        fields = get_visible_fields(basic_config, access_level="users", user_groups=[])

        assert "email" in fields
        assert "discount" not in fields

    def test_groups_with_strict_mode(self, basic_config: FieldVisibilityConfig) -> None:
        """Test groups work correctly in strict mode."""
        fields = get_visible_fields(
            basic_config,
            access_level="users",
            user_groups=["premium"],
            strict=True,
        )

        # Should include users fields (strict) + premium group
        assert "email" in fields
        assert "discount" in fields

        # Should NOT include public fields in strict mode
        assert "id" not in fields


@pytest.mark.unit
class TestGetVisibleFieldsSystemFields:
    """Tests for system field handling."""

    def test_system_fields_included_by_default(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that system fields are included by default."""
        fields = get_visible_fields(basic_config, access_level="public")

        assert "public_id" in fields
        assert "created_at" in fields
        assert "updated_at" in fields
        assert "is_active" in fields
        assert "deleted_at" in fields

    def test_system_fields_can_be_excluded(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that system fields can be excluded via parameter."""
        fields = get_visible_fields(
            basic_config, access_level="public", include_system_fields=False
        )

        assert "public_id" not in fields
        assert "created_at" not in fields
        assert "updated_at" not in fields
        assert "is_active" not in fields
        assert "deleted_at" not in fields

        # User fields should still be there
        assert "id" in fields
        assert "name" in fields

    def test_system_fields_with_all_access_levels(
        self, basic_config: FieldVisibilityConfig
    ) -> None:
        """Test system fields work with all access levels."""
        for level in ["public", "users"]:
            fields = get_visible_fields(basic_config, access_level=level)
            assert "public_id" in fields
            assert "created_at" in fields


@pytest.mark.unit
class TestGetVisibleFieldsHierarchy:
    """Tests for hierarchical access level behavior."""

    def test_hierarchy_public_to_admin(self, basic_config: FieldVisibilityConfig) -> None:
        """Test full hierarchy from public to admin."""
        # Public sees: public
        public_fields = get_visible_fields(
            basic_config, access_level="public", include_system_fields=False
        )
        assert public_fields == {"id", "name"}

        # Users sees: public + users
        users_fields = get_visible_fields(
            basic_config, access_level="users", include_system_fields=False
        )
        assert users_fields == {"id", "name", "email"}

        # Owner sees: public + users + owner
        owner_fields = get_visible_fields(
            basic_config,
            access_level="users",
            is_owner=True,
            include_system_fields=False,
        )
        assert owner_fields == {"id", "name", "email", "phone"}

        # Admin sees: all
        admin_fields = get_visible_fields(basic_config, is_admin=True, include_system_fields=False)
        assert admin_fields == {"id", "name", "email", "phone", "internal_notes"}

    def test_hierarchy_disabled_in_strict_mode(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that strict mode disables hierarchy."""
        # Users in strict mode only see users fields
        users_strict = get_visible_fields(
            basic_config, access_level="users", strict=True, include_system_fields=False
        )
        assert users_strict == {"email"}

        # Public fields are not inherited
        assert "id" not in users_strict
        assert "name" not in users_strict


@pytest.mark.unit
class TestGetVisibleFieldsEdgeCases:
    """Tests for edge cases and special scenarios."""

    def test_empty_config(self) -> None:
        """Test with completely empty configuration."""
        config = FieldVisibilityConfig()
        fields = get_visible_fields(config, access_level="users", include_system_fields=False)

        # Should be empty (no fields configured)
        assert len(fields) == 0

    def test_empty_config_with_system_fields(self) -> None:
        """Test empty config still includes system fields."""
        config = FieldVisibilityConfig()
        fields = get_visible_fields(config, access_level="users")

        # Should only have system fields
        assert "public_id" in fields
        assert len(fields) == 5  # 5 system fields

    def test_case_insensitive_access_level(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that access level is case-insensitive."""
        fields_lower = get_visible_fields(
            basic_config, access_level="users", include_system_fields=False
        )
        fields_upper = get_visible_fields(
            basic_config, access_level="USERS", include_system_fields=False
        )
        fields_mixed = get_visible_fields(
            basic_config, access_level="Users", include_system_fields=False
        )

        assert fields_lower == fields_upper == fields_mixed

    def test_all_parameters_combined(self, basic_config: FieldVisibilityConfig) -> None:
        """Test with all parameters set."""
        fields = get_visible_fields(
            basic_config,
            access_level="users",
            is_owner=True,
            is_admin=False,
            user_groups=["premium", "vip"],
            include_system_fields=True,
            strict=False,
        )

        # Should include: public + users + owner + groups + system
        assert "id" in fields  # public
        assert "email" in fields  # users
        assert "phone" in fields  # owner
        assert "discount" in fields  # premium group
        assert "vip_perks" in fields  # vip group
        assert "public_id" in fields  # system

        # Should NOT include admin
        assert "internal_notes" not in fields

    def test_return_type_is_set(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that return type is a set."""
        fields = get_visible_fields(basic_config, access_level="public")

        assert isinstance(fields, set)

    def test_no_duplicate_fields(self, basic_config: FieldVisibilityConfig) -> None:
        """Test that result contains no duplicate fields."""
        # Create config with intentional duplicates across levels
        config = FieldVisibilityConfig(
            public=["id", "name"],
            users=["id", "email"],  # 'id' is duplicate
            owner=["id", "phone"],  # 'id' is duplicate again
        )

        fields = get_visible_fields(config, access_level="owner", include_system_fields=False)

        # Set automatically handles duplicates
        assert list(fields).count("id") == 1
