"""Tests for UserRole enum with hierarchical comparison."""

import pytest

from app.core.context.types import UserRole


class TestUserRoleEnum:
    """Test suite for UserRole enum basic functionality."""

    def test_role_values(self):
        """Test that all role values are correct."""
        assert UserRole.SUPER_ADMIN.value == "super_admin"
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.USER.value == "user"
        assert UserRole.GUEST.value == "guest"

    def test_role_string_representation(self):
        """Test that roles can be used as strings."""
        # UserRole is a str enum, so we can compare directly
        assert UserRole.ADMIN == "admin"
        assert UserRole.USER == "user"
        assert UserRole.GUEST == "guest"
        assert UserRole.SUPER_ADMIN == "super_admin"

    def test_role_from_string(self):
        """Test creating roles from string values."""
        assert UserRole("admin") == UserRole.ADMIN
        assert UserRole("user") == UserRole.USER
        assert UserRole("guest") == UserRole.GUEST
        assert UserRole("super_admin") == UserRole.SUPER_ADMIN

    def test_invalid_role_raises_error(self):
        """Test that invalid role strings raise ValueError."""
        with pytest.raises(ValueError, match="'invalid_role' is not a valid UserRole"):
            UserRole("invalid_role")


class TestUserRoleLevel:
    """Test suite for role privilege levels."""

    def test_guest_level(self):
        """Test GUEST has lowest privilege level."""
        assert UserRole.GUEST.level == 1

    def test_user_level(self):
        """Test USER has level 2."""
        assert UserRole.USER.level == 2

    def test_admin_level(self):
        """Test ADMIN has level 3."""
        assert UserRole.ADMIN.level == 3

    def test_super_admin_level(self):
        """Test SUPER_ADMIN has highest privilege level."""
        assert UserRole.SUPER_ADMIN.level == 4

    def test_level_hierarchy(self):
        """Test that levels form proper hierarchy."""
        assert UserRole.GUEST.level < UserRole.USER.level
        assert UserRole.USER.level < UserRole.ADMIN.level
        assert UserRole.ADMIN.level < UserRole.SUPER_ADMIN.level


class TestUserRoleGreaterThanOrEqual:
    """Test suite for >= comparison operator."""

    def test_super_admin_gte_admin(self):
        """Test SUPER_ADMIN >= ADMIN."""
        assert UserRole.SUPER_ADMIN >= UserRole.ADMIN

    def test_super_admin_gte_user(self):
        """Test SUPER_ADMIN >= USER."""
        assert UserRole.SUPER_ADMIN >= UserRole.USER

    def test_super_admin_gte_guest(self):
        """Test SUPER_ADMIN >= GUEST."""
        assert UserRole.SUPER_ADMIN >= UserRole.GUEST

    def test_admin_gte_user(self):
        """Test ADMIN >= USER."""
        assert UserRole.ADMIN >= UserRole.USER

    def test_admin_gte_guest(self):
        """Test ADMIN >= GUEST."""
        assert UserRole.ADMIN >= UserRole.GUEST

    def test_user_gte_guest(self):
        """Test USER >= GUEST."""
        assert UserRole.USER >= UserRole.GUEST

    def test_role_gte_itself(self):
        """Test that any role >= itself."""
        assert UserRole.SUPER_ADMIN >= UserRole.SUPER_ADMIN
        assert UserRole.ADMIN >= UserRole.ADMIN
        assert UserRole.USER >= UserRole.USER
        assert UserRole.GUEST >= UserRole.GUEST

    def test_user_not_gte_admin(self):
        """Test USER not >= ADMIN."""
        assert not (UserRole.USER >= UserRole.ADMIN)

    def test_guest_not_gte_user(self):
        """Test GUEST not >= USER."""
        assert not (UserRole.GUEST >= UserRole.USER)

    def test_admin_not_gte_super_admin(self):
        """Test ADMIN not >= SUPER_ADMIN."""
        assert not (UserRole.ADMIN >= UserRole.SUPER_ADMIN)


class TestUserRoleGreaterThan:
    """Test suite for > comparison operator."""

    def test_super_admin_gt_admin(self):
        """Test SUPER_ADMIN > ADMIN."""
        assert UserRole.SUPER_ADMIN > UserRole.ADMIN

    def test_super_admin_gt_user(self):
        """Test SUPER_ADMIN > USER."""
        assert UserRole.SUPER_ADMIN > UserRole.USER

    def test_super_admin_gt_guest(self):
        """Test SUPER_ADMIN > GUEST."""
        assert UserRole.SUPER_ADMIN > UserRole.GUEST

    def test_admin_gt_user(self):
        """Test ADMIN > USER."""
        assert UserRole.ADMIN > UserRole.USER

    def test_admin_gt_guest(self):
        """Test ADMIN > GUEST."""
        assert UserRole.ADMIN > UserRole.GUEST

    def test_user_gt_guest(self):
        """Test USER > GUEST."""
        assert UserRole.USER > UserRole.GUEST

    def test_role_not_gt_itself(self):
        """Test that no role > itself."""
        assert not (UserRole.SUPER_ADMIN > UserRole.SUPER_ADMIN)
        assert not (UserRole.ADMIN > UserRole.ADMIN)
        assert not (UserRole.USER > UserRole.USER)
        assert not (UserRole.GUEST > UserRole.GUEST)

    def test_user_not_gt_admin(self):
        """Test USER not > ADMIN."""
        assert not (UserRole.USER > UserRole.ADMIN)

    def test_guest_not_gt_user(self):
        """Test GUEST not > USER."""
        assert not (UserRole.GUEST > UserRole.USER)


class TestUserRoleLessThanOrEqual:
    """Test suite for <= comparison operator."""

    def test_guest_lte_user(self):
        """Test GUEST <= USER."""
        assert UserRole.GUEST <= UserRole.USER

    def test_guest_lte_admin(self):
        """Test GUEST <= ADMIN."""
        assert UserRole.GUEST <= UserRole.ADMIN

    def test_guest_lte_super_admin(self):
        """Test GUEST <= SUPER_ADMIN."""
        assert UserRole.GUEST <= UserRole.SUPER_ADMIN

    def test_user_lte_admin(self):
        """Test USER <= ADMIN."""
        assert UserRole.USER <= UserRole.ADMIN

    def test_user_lte_super_admin(self):
        """Test USER <= SUPER_ADMIN."""
        assert UserRole.USER <= UserRole.SUPER_ADMIN

    def test_admin_lte_super_admin(self):
        """Test ADMIN <= SUPER_ADMIN."""
        assert UserRole.ADMIN <= UserRole.SUPER_ADMIN

    def test_role_lte_itself(self):
        """Test that any role <= itself."""
        assert UserRole.SUPER_ADMIN <= UserRole.SUPER_ADMIN
        assert UserRole.ADMIN <= UserRole.ADMIN
        assert UserRole.USER <= UserRole.USER
        assert UserRole.GUEST <= UserRole.GUEST

    def test_admin_not_lte_user(self):
        """Test ADMIN not <= USER."""
        assert not (UserRole.ADMIN <= UserRole.USER)

    def test_super_admin_not_lte_admin(self):
        """Test SUPER_ADMIN not <= ADMIN."""
        assert not (UserRole.SUPER_ADMIN <= UserRole.ADMIN)


class TestUserRoleLessThan:
    """Test suite for < comparison operator."""

    def test_guest_lt_user(self):
        """Test GUEST < USER."""
        assert UserRole.GUEST < UserRole.USER

    def test_guest_lt_admin(self):
        """Test GUEST < ADMIN."""
        assert UserRole.GUEST < UserRole.ADMIN

    def test_guest_lt_super_admin(self):
        """Test GUEST < SUPER_ADMIN."""
        assert UserRole.GUEST < UserRole.SUPER_ADMIN

    def test_user_lt_admin(self):
        """Test USER < ADMIN."""
        assert UserRole.USER < UserRole.ADMIN

    def test_user_lt_super_admin(self):
        """Test USER < SUPER_ADMIN."""
        assert UserRole.USER < UserRole.SUPER_ADMIN

    def test_admin_lt_super_admin(self):
        """Test ADMIN < SUPER_ADMIN."""
        assert UserRole.ADMIN < UserRole.SUPER_ADMIN

    def test_role_not_lt_itself(self):
        """Test that no role < itself."""
        assert not (UserRole.SUPER_ADMIN < UserRole.SUPER_ADMIN)
        assert not (UserRole.ADMIN < UserRole.ADMIN)
        assert not (UserRole.USER < UserRole.USER)
        assert not (UserRole.GUEST < UserRole.GUEST)

    def test_admin_not_lt_user(self):
        """Test ADMIN not < USER."""
        assert not (UserRole.ADMIN < UserRole.USER)

    def test_super_admin_not_lt_admin(self):
        """Test SUPER_ADMIN not < ADMIN."""
        assert not (UserRole.SUPER_ADMIN < UserRole.ADMIN)


class TestUserRoleHasPermission:
    """Test suite for has_permission method."""

    def test_super_admin_has_all_permissions(self):
        """Test SUPER_ADMIN has permission for all roles."""
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.SUPER_ADMIN)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.ADMIN)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.USER)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.GUEST)

    def test_admin_has_user_and_guest_permissions(self):
        """Test ADMIN has permission for USER and GUEST."""
        assert UserRole.ADMIN.has_permission(UserRole.ADMIN)
        assert UserRole.ADMIN.has_permission(UserRole.USER)
        assert UserRole.ADMIN.has_permission(UserRole.GUEST)

    def test_admin_does_not_have_super_admin_permission(self):
        """Test ADMIN does not have SUPER_ADMIN permission."""
        assert not UserRole.ADMIN.has_permission(UserRole.SUPER_ADMIN)

    def test_user_has_guest_permission(self):
        """Test USER has permission for GUEST."""
        assert UserRole.USER.has_permission(UserRole.USER)
        assert UserRole.USER.has_permission(UserRole.GUEST)

    def test_user_does_not_have_admin_permission(self):
        """Test USER does not have ADMIN permission."""
        assert not UserRole.USER.has_permission(UserRole.ADMIN)
        assert not UserRole.USER.has_permission(UserRole.SUPER_ADMIN)

    def test_guest_only_has_guest_permission(self):
        """Test GUEST only has permission for GUEST."""
        assert UserRole.GUEST.has_permission(UserRole.GUEST)
        assert not UserRole.GUEST.has_permission(UserRole.USER)
        assert not UserRole.GUEST.has_permission(UserRole.ADMIN)
        assert not UserRole.GUEST.has_permission(UserRole.SUPER_ADMIN)


class TestUserRoleComparisonEdgeCases:
    """Test suite for edge cases in role comparisons."""

    def test_comparison_with_non_role_returns_not_implemented(self):
        """Test comparison with non-UserRole returns NotImplemented."""
        assert UserRole.ADMIN.__ge__("admin") == NotImplemented
        assert UserRole.ADMIN.__gt__("admin") == NotImplemented
        assert UserRole.ADMIN.__le__("admin") == NotImplemented
        assert UserRole.ADMIN.__lt__("admin") == NotImplemented

    def test_all_roles_comparable(self):
        """Test that all role pairs can be compared."""
        roles = [UserRole.GUEST, UserRole.USER, UserRole.ADMIN, UserRole.SUPER_ADMIN]

        for role1 in roles:
            for role2 in roles:
                # Should not raise an exception
                _ = role1 >= role2
                _ = role1 > role2
                _ = role1 <= role2
                _ = role1 < role2
                _ = role1.has_permission(role2)


class TestUserRoleHierarchyScenarios:
    """Test suite for real-world permission scenarios."""

    def test_permission_escalation_chain(self):
        """Test permission escalation from guest to super admin."""
        # Guest can only do guest things
        assert UserRole.GUEST.has_permission(UserRole.GUEST)

        # User can do guest and user things
        assert UserRole.USER.has_permission(UserRole.GUEST)
        assert UserRole.USER.has_permission(UserRole.USER)

        # Admin can do guest, user, and admin things
        assert UserRole.ADMIN.has_permission(UserRole.GUEST)
        assert UserRole.ADMIN.has_permission(UserRole.USER)
        assert UserRole.ADMIN.has_permission(UserRole.ADMIN)

        # Super admin can do everything
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.GUEST)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.USER)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.ADMIN)
        assert UserRole.SUPER_ADMIN.has_permission(UserRole.SUPER_ADMIN)

    def test_access_control_example(self):
        """Test realistic access control scenario."""

        def can_access_admin_panel(user_role: UserRole) -> bool:
            """Example: Admin panel requires ADMIN or higher."""
            return user_role >= UserRole.ADMIN

        assert can_access_admin_panel(UserRole.SUPER_ADMIN)
        assert can_access_admin_panel(UserRole.ADMIN)
        assert not can_access_admin_panel(UserRole.USER)
        assert not can_access_admin_panel(UserRole.GUEST)

    def test_minimum_role_check_example(self):
        """Test checking minimum required role."""

        def requires_minimum_role(user_role: UserRole, minimum: UserRole) -> bool:
            """Check if user has at least the minimum role."""
            return user_role.has_permission(minimum)

        # Admin trying to access user-level resource
        assert requires_minimum_role(UserRole.ADMIN, UserRole.USER)

        # User trying to access admin resource
        assert not requires_minimum_role(UserRole.USER, UserRole.ADMIN)

        # Super admin can access anything
        assert requires_minimum_role(UserRole.SUPER_ADMIN, UserRole.ADMIN)
        assert requires_minimum_role(UserRole.SUPER_ADMIN, UserRole.USER)

    def test_sorted_by_privilege(self):
        """Test that roles can be sorted by privilege level."""
        roles = [UserRole.USER, UserRole.SUPER_ADMIN, UserRole.GUEST, UserRole.ADMIN]
        sorted_roles = sorted(roles, key=lambda r: r.level)

        assert sorted_roles == [
            UserRole.GUEST,
            UserRole.USER,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        ]
