"""
Tests for edge cases and error handling.

This module tests edge cases, error handling, and integration scenarios.
"""

# ruff: noqa: PLC0415

from __future__ import annotations

import pytest
from pydantic import Field

from app.core.registry import ModelConfig, ModelRegistry
from app.schemas.generator import DTOConfig, DTOGenerator, ModelMetadata

from .conftest import TestModel


@pytest.mark.unit
class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_dto_config_defaults(self) -> None:
        """Test DTOConfig with default values."""
        config = DTOConfig()

        assert config.include_fields is None
        assert config.exclude_fields == []
        assert config.optional_fields == []
        assert config.read_only_fields == []
        assert config.access_level is None

    def test_model_metadata_defaults(self) -> None:
        """Test ModelMetadata with default values."""
        metadata = ModelMetadata(
            model_name="Test",
            model_class=TestModel,
            table_name="test",
            fields={},
        )

        assert metadata.field_visibility is None
        assert metadata.searchable_fields == []
        assert metadata.filterable_fields == []
        assert metadata.sortable_fields == []
        assert metadata.validators == {}
        assert metadata.soft_delete is True

    def test_extract_field_kwargs(self, generator: DTOGenerator) -> None:
        """Test extracting field kwargs from FieldInfo."""
        field_info = Field(
            description="Test field",
            examples=["example"],
            default="default_value",
        )

        kwargs = generator._extract_field_kwargs(field_info)

        assert "description" in kwargs
        assert kwargs["description"] == "Test field"
        assert "examples" in kwargs
        assert "default" in kwargs


@pytest.mark.unit
class TestIntegration:
    """Integration tests with real User model."""

    def test_user_model_scanning(self, clean_registry: ModelRegistry) -> None:
        """Test scanning the actual User model from the codebase."""
        from app.models.user import User

        # Register User model
        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={},
        )
        clean_registry.register_model("User", config)

        # Scan models
        generator = DTOGenerator()
        metadata_list = generator.scan_models(model_names=["User"])

        assert len(metadata_list) == 1
        metadata = metadata_list[0]

        # Check User-specific fields
        assert "email" in metadata.fields
        assert "username" in metadata.fields
        assert "hashed_password" in metadata.fields
        assert "role" in metadata.fields

    def test_user_create_dto_generation(
        self,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test generating create DTO for User model."""
        from app.models.user import User

        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={},
        )
        clean_registry.register_model("User", config)

        generator = DTOGenerator()
        CreateUserDTO = generator.generate_create_dto("User")  # noqa: N806

        # Verify it's usable
        assert CreateUserDTO.__name__ == "CreateUserDTO"

        # Should exclude auto-managed fields
        assert "id" not in CreateUserDTO.model_fields
        assert "created_at" not in CreateUserDTO.model_fields

        # Should include user fields
        assert "email" in CreateUserDTO.model_fields
        assert "username" in CreateUserDTO.model_fields
