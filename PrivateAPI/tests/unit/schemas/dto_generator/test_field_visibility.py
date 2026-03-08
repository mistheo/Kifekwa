"""
Tests for field visibility handling.

This module tests the field visibility methods of DTOGenerator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.context.types import UserContext, UserRole
from app.core.context.user_context import clear_current_user, set_current_user

if TYPE_CHECKING:
    from app.core.registry import ModelConfig
    from app.schemas.generator import DTOGenerator


@pytest.mark.unit
class TestFieldVisibility:
    """Test field visibility handling."""

    def test_get_visible_fields_no_config(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test field visibility when no config is set."""
        metadata = generator.get_model_metadata("TestModel")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "public")
        # No visibility config means None (all fields visible)
        assert visible is None

    def test_get_visible_fields_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test getting public visible fields."""
        metadata = generator.get_model_metadata("TestModelVis")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "public")
        assert visible is not None
        assert "username" in visible
        assert "public_id" in visible
        assert "email" not in visible

    def test_get_visible_fields_users(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test getting users-level visible fields."""
        metadata = generator.get_model_metadata("TestModelVis")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "users")
        assert visible is not None
        assert "username" in visible
        assert "email" in visible
        assert "bio" in visible


@pytest.mark.unit
class TestPermissionFiltering:
    """Test permission-based filtering methods."""

    def test_get_access_level_for_user_no_user(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection when no user is provided."""
        access_level = generator.get_access_level_for_user(user=None)

        assert access_level == "public"

    def test_get_access_level_for_user_authenticated_regular_user(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for authenticated regular user."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        access_level = generator.get_access_level_for_user(user=user)

        assert access_level == "users"

    def test_get_access_level_for_user_admin(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for admin user."""
        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        access_level = generator.get_access_level_for_user(user=admin_user)

        assert access_level == "admin"

    def test_get_access_level_for_user_owner(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for resource owner."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        # User is the owner of this resource
        access_level = generator.get_access_level_for_user(
            user=user,
            resource_owner_id="507f1f77bcf86cd799439011",
        )

        assert access_level == "owner"

    def test_get_access_level_for_user_not_owner(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection when user is not the owner."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        # Different owner
        access_level = generator.get_access_level_for_user(
            user=user,
            resource_owner_id="507f1f77bcf86cd799439099",
        )

        assert access_level == "users"

    def test_get_access_level_for_user_admin_always_admin(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test that admin always gets admin access even when not owner."""
        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        # Admin but not owner - still gets admin access
        access_level = generator.get_access_level_for_user(
            user=admin_user,
            resource_owner_id="507f1f77bcf86cd799439099",
        )

        assert access_level == "admin"

    def test_generate_response_dto_for_user_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for unauthenticated user."""
        ResponseDTO = generator.generate_response_dto_for_user(  # noqa: N806
            "TestModelVis",
            user=None,
        )

        # Should only include public fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

        # Private fields excluded
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_authenticated(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for authenticated user."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(  # noqa: N806
            "TestModelVis",
            user=user,
        )

        # Should include users-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields

        # Sensitive fields excluded
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_owner(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for resource owner."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(  # noqa: N806
            "TestModelVis",
            user=user,
            resource_owner_id="507f1f77bcf86cd799439011",
        )

        # Should include owner-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "created_at" in ResponseDTO.model_fields

        # Sensitive fields still excluded
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_admin(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for admin user."""
        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        ResponseDTO = generator.generate_response_dto_for_user(  # noqa: N806
            "TestModelVis",
            user=admin_user,
        )

        # Should include admin-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "created_at" in ResponseDTO.model_fields
        assert "updated_at" in ResponseDTO.model_fields

        # Sensitive fields still excluded by default
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_with_additional_excludes(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO with additional field exclusions."""
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(  # noqa: N806
            "TestModelVis",
            user=user,
            additional_excludes=["email"],
        )

        # Should include users-level fields except email
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields

        # Excluded fields
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_with_context(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test that method uses context when no user is provided."""
        # Set user in context
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )
        set_current_user(user)

        try:
            # Don't pass user - should use context
            ResponseDTO = generator.generate_response_dto_for_user("TestModelVis")  # noqa: N806

            # Should include users-level fields from context
            assert "public_id" in ResponseDTO.model_fields
            assert "username" in ResponseDTO.model_fields
            assert "email" in ResponseDTO.model_fields
            assert "bio" in ResponseDTO.model_fields

        finally:
            # Cleanup
            clear_current_user()
