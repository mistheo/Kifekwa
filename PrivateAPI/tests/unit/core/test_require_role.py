"""Tests for require_role dependency."""

import pytest
from fastapi import HTTPException

from app.core.context.types import UserContext, UserRole
from app.core.deps import require_role


class TestRequireRoleFactory:
    """Test suite for require_role factory function."""

    def test_factory_returns_callable(self):
        """Test that require_role returns a callable dependency."""
        dependency = require_role(UserRole.USER)
        assert callable(dependency)

    def test_factory_with_different_roles(self):
        """Test creating dependencies for different role levels."""
        guest_dep = require_role(UserRole.GUEST)
        user_dep = require_role(UserRole.USER)
        admin_dep = require_role(UserRole.ADMIN)
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)

        assert callable(guest_dep)
        assert callable(user_dep)
        assert callable(admin_dep)
        assert callable(super_admin_dep)


class TestRequireRoleGuestLevel:
    """Test suite for GUEST level requirements."""

    def test_guest_can_access_guest_endpoint(self):
        """Test that GUEST can access GUEST level endpoint."""
        dependency = require_role(UserRole.GUEST)
        user = UserContext(
            id="1",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        result = dependency(user)
        assert result == user

    def test_user_can_access_guest_endpoint(self):
        """Test that USER can access GUEST level endpoint."""
        dependency = require_role(UserRole.GUEST)
        user = UserContext(
            id="2",
            email="user@example.com",
            role=UserRole.USER,
        )

        result = dependency(user)
        assert result == user

    def test_admin_can_access_guest_endpoint(self):
        """Test that ADMIN can access GUEST level endpoint."""
        dependency = require_role(UserRole.GUEST)
        user = UserContext(
            id="3",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        result = dependency(user)
        assert result == user

    def test_super_admin_can_access_guest_endpoint(self):
        """Test that SUPER_ADMIN can access GUEST level endpoint."""
        dependency = require_role(UserRole.GUEST)
        user = UserContext(
            id="4",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        result = dependency(user)
        assert result == user


class TestRequireRoleUserLevel:
    """Test suite for USER level requirements."""

    def test_guest_cannot_access_user_endpoint(self):
        """Test that GUEST cannot access USER level endpoint."""
        dependency = require_role(UserRole.USER)
        user = UserContext(
            id="1",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "user" in exc_info.value.detail.lower()

    def test_user_can_access_user_endpoint(self):
        """Test that USER can access USER level endpoint."""
        dependency = require_role(UserRole.USER)
        user = UserContext(
            id="2",
            email="user@example.com",
            role=UserRole.USER,
        )

        result = dependency(user)
        assert result == user

    def test_admin_can_access_user_endpoint(self):
        """Test that ADMIN can access USER level endpoint."""
        dependency = require_role(UserRole.USER)
        user = UserContext(
            id="3",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        result = dependency(user)
        assert result == user

    def test_super_admin_can_access_user_endpoint(self):
        """Test that SUPER_ADMIN can access USER level endpoint."""
        dependency = require_role(UserRole.USER)
        user = UserContext(
            id="4",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        result = dependency(user)
        assert result == user


class TestRequireRoleAdminLevel:
    """Test suite for ADMIN level requirements."""

    def test_guest_cannot_access_admin_endpoint(self):
        """Test that GUEST cannot access ADMIN level endpoint."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="1",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "admin" in exc_info.value.detail.lower()

    def test_user_cannot_access_admin_endpoint(self):
        """Test that USER cannot access ADMIN level endpoint."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="2",
            email="user@example.com",
            role=UserRole.USER,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "admin" in exc_info.value.detail.lower()

    def test_admin_can_access_admin_endpoint(self):
        """Test that ADMIN can access ADMIN level endpoint."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="3",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        result = dependency(user)
        assert result == user

    def test_super_admin_can_access_admin_endpoint(self):
        """Test that SUPER_ADMIN can access ADMIN level endpoint."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="4",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        result = dependency(user)
        assert result == user


class TestRequireRoleSuperAdminLevel:
    """Test suite for SUPER_ADMIN level requirements."""

    def test_guest_cannot_access_super_admin_endpoint(self):
        """Test that GUEST cannot access SUPER_ADMIN level endpoint."""
        dependency = require_role(UserRole.SUPER_ADMIN)
        user = UserContext(
            id="1",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "super_admin" in exc_info.value.detail.lower()

    def test_user_cannot_access_super_admin_endpoint(self):
        """Test that USER cannot access SUPER_ADMIN level endpoint."""
        dependency = require_role(UserRole.SUPER_ADMIN)
        user = UserContext(
            id="2",
            email="user@example.com",
            role=UserRole.USER,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "super_admin" in exc_info.value.detail.lower()

    def test_admin_cannot_access_super_admin_endpoint(self):
        """Test that ADMIN cannot access SUPER_ADMIN level endpoint."""
        dependency = require_role(UserRole.SUPER_ADMIN)
        user = UserContext(
            id="3",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403
        assert "super_admin" in exc_info.value.detail.lower()

    def test_super_admin_can_access_super_admin_endpoint(self):
        """Test that SUPER_ADMIN can access SUPER_ADMIN level endpoint."""
        dependency = require_role(UserRole.SUPER_ADMIN)
        user = UserContext(
            id="4",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        result = dependency(user)
        assert result == user


class TestRequireRoleHttpExceptionDetails:
    """Test suite for HTTPException details."""

    def test_exception_has_correct_status_code(self):
        """Test that exception has 403 status code."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="1",
            email="user@example.com",
            role=UserRole.USER,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        assert exc_info.value.status_code == 403

    def test_exception_detail_includes_required_role(self):
        """Test that exception detail mentions required role."""
        dependency = require_role(UserRole.ADMIN)
        user = UserContext(
            id="1",
            email="user@example.com",
            role=UserRole.USER,
        )

        with pytest.raises(HTTPException) as exc_info:
            dependency(user)

        detail = exc_info.value.detail.lower()
        assert "insufficient" in detail or "required" in detail
        assert "admin" in detail

    def test_exception_for_different_required_roles(self):
        """Test exception detail for different required roles."""
        user = UserContext(
            id="1",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        # USER requirement
        user_dep = require_role(UserRole.USER)
        with pytest.raises(HTTPException) as exc_info:
            user_dep(user)
        assert "user" in exc_info.value.detail.lower()

        # ADMIN requirement
        admin_dep = require_role(UserRole.ADMIN)
        with pytest.raises(HTTPException) as exc_info:
            admin_dep(user)
        assert "admin" in exc_info.value.detail.lower()

        # SUPER_ADMIN requirement
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)
        with pytest.raises(HTTPException) as exc_info:
            super_admin_dep(user)
        assert "super_admin" in exc_info.value.detail.lower()


class TestRequireRoleHierarchicalAccess:
    """Test suite for hierarchical access scenarios."""

    def test_complete_hierarchy_for_super_admin(self):
        """Test that SUPER_ADMIN can access all role levels."""
        super_admin = UserContext(
            id="1",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )

        # Can access GUEST level
        guest_dep = require_role(UserRole.GUEST)
        assert guest_dep(super_admin) == super_admin

        # Can access USER level
        user_dep = require_role(UserRole.USER)
        assert user_dep(super_admin) == super_admin

        # Can access ADMIN level
        admin_dep = require_role(UserRole.ADMIN)
        assert admin_dep(super_admin) == super_admin

        # Can access SUPER_ADMIN level
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)
        assert super_admin_dep(super_admin) == super_admin

    def test_complete_hierarchy_for_admin(self):
        """Test that ADMIN can access appropriate role levels."""
        admin = UserContext(
            id="2",
            email="admin@example.com",
            role=UserRole.ADMIN,
        )

        # Can access GUEST level
        guest_dep = require_role(UserRole.GUEST)
        assert guest_dep(admin) == admin

        # Can access USER level
        user_dep = require_role(UserRole.USER)
        assert user_dep(admin) == admin

        # Can access ADMIN level
        admin_dep = require_role(UserRole.ADMIN)
        assert admin_dep(admin) == admin

        # CANNOT access SUPER_ADMIN level
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)
        with pytest.raises(HTTPException):
            super_admin_dep(admin)

    def test_complete_hierarchy_for_user(self):
        """Test that USER can access appropriate role levels."""
        user = UserContext(
            id="3",
            email="user@example.com",
            role=UserRole.USER,
        )

        # Can access GUEST level
        guest_dep = require_role(UserRole.GUEST)
        assert guest_dep(user) == user

        # Can access USER level
        user_dep = require_role(UserRole.USER)
        assert user_dep(user) == user

        # CANNOT access ADMIN level
        admin_dep = require_role(UserRole.ADMIN)
        with pytest.raises(HTTPException):
            admin_dep(user)

        # CANNOT access SUPER_ADMIN level
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)
        with pytest.raises(HTTPException):
            super_admin_dep(user)

    def test_complete_hierarchy_for_guest(self):
        """Test that GUEST can only access GUEST level."""
        guest = UserContext(
            id="4",
            email="guest@example.com",
            role=UserRole.GUEST,
        )

        # Can access GUEST level
        guest_dep = require_role(UserRole.GUEST)
        assert guest_dep(guest) == guest

        # CANNOT access USER level
        user_dep = require_role(UserRole.USER)
        with pytest.raises(HTTPException):
            user_dep(guest)

        # CANNOT access ADMIN level
        admin_dep = require_role(UserRole.ADMIN)
        with pytest.raises(HTTPException):
            admin_dep(guest)

        # CANNOT access SUPER_ADMIN level
        super_admin_dep = require_role(UserRole.SUPER_ADMIN)
        with pytest.raises(HTTPException):
            super_admin_dep(guest)


class TestRequireRoleRealWorldScenarios:
    """Test suite for real-world usage scenarios."""

    def test_dashboard_access_user_level(self):
        """Test dashboard requiring USER level."""
        dashboard_access = require_role(UserRole.USER)

        # Guest cannot access
        guest = UserContext(id="1", email="guest@example.com", role=UserRole.GUEST)
        with pytest.raises(HTTPException):
            dashboard_access(guest)

        # User can access
        user = UserContext(id="2", email="user@example.com", role=UserRole.USER)
        assert dashboard_access(user) == user

        # Admin can access
        admin = UserContext(id="3", email="admin@example.com", role=UserRole.ADMIN)
        assert dashboard_access(admin) == admin

    def test_admin_panel_access_admin_level(self):
        """Test admin panel requiring ADMIN level."""
        admin_panel_access = require_role(UserRole.ADMIN)

        # User cannot access
        user = UserContext(id="1", email="user@example.com", role=UserRole.USER)
        with pytest.raises(HTTPException):
            admin_panel_access(user)

        # Admin can access
        admin = UserContext(id="2", email="admin@example.com", role=UserRole.ADMIN)
        assert admin_panel_access(admin) == admin

        # Super admin can access
        super_admin = UserContext(
            id="3",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )
        assert admin_panel_access(super_admin) == super_admin

    def test_system_settings_super_admin_only(self):
        """Test system settings requiring SUPER_ADMIN."""
        system_settings_access = require_role(UserRole.SUPER_ADMIN)

        # Admin cannot access
        admin = UserContext(id="1", email="admin@example.com", role=UserRole.ADMIN)
        with pytest.raises(HTTPException):
            system_settings_access(admin)

        # Super admin can access
        super_admin = UserContext(
            id="2",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
        )
        assert system_settings_access(super_admin) == super_admin

    def test_public_content_guest_level(self):
        """Test public content requiring only GUEST level."""
        public_content_access = require_role(UserRole.GUEST)

        # Everyone can access
        for role, email in [
            (UserRole.GUEST, "guest@example.com"),
            (UserRole.USER, "user@example.com"),
            (UserRole.ADMIN, "admin@example.com"),
            (UserRole.SUPER_ADMIN, "superadmin@example.com"),
        ]:
            user = UserContext(id=f"user_{role.value}", email=email, role=role)
            assert public_content_access(user) == user
