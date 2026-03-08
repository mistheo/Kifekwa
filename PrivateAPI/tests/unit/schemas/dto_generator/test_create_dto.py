"""
Tests for Create DTO generation.

This module tests the generate_create_dto() method of DTOGenerator.
"""

# ruff: noqa: N806

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import BaseModel

from app.schemas.generator import DTOConfig, DTOGenerator

if TYPE_CHECKING:
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestGenerateCreateDTO:
    """Test the generate_create_dto() method."""

    def test_generate_basic_create_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic create DTO."""
        CreateDTO = generator.generate_create_dto("TestModel")

        # Check model name
        assert CreateDTO.__name__ == "CreateTestModelDTO"

        # Check that it's a Pydantic model
        assert issubclass(CreateDTO, BaseModel)

        # Check included fields
        assert "email" in CreateDTO.model_fields
        assert "username" in CreateDTO.model_fields
        assert "bio" in CreateDTO.model_fields
        assert "hashed_password" in CreateDTO.model_fields

        # Check excluded fields (auto-managed)
        assert "id" not in CreateDTO.model_fields
        assert "created_at" not in CreateDTO.model_fields
        assert "updated_at" not in CreateDTO.model_fields
        assert "owner_id" not in CreateDTO.model_fields
        assert "created_by" not in CreateDTO.model_fields

    def test_create_dto_with_custom_exclusions(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test create DTO with custom field exclusions."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        CreateDTO = generator.generate_create_dto("TestModel", config=config)

        # Should exclude hashed_password
        assert "hashed_password" not in CreateDTO.model_fields

        # Should still include other fields
        assert "email" in CreateDTO.model_fields
        assert "username" in CreateDTO.model_fields

    def test_create_dto_with_optional_fields(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test create DTO with fields made optional."""
        config = DTOConfig(optional_fields=["bio"])
        CreateDTO = generator.generate_create_dto("TestModel", config=config)

        # Bio should be optional
        field_info = CreateDTO.model_fields["bio"]
        # Check if the field allows None
        assert field_info.default is None or field_info.is_required() is False

    def test_create_dto_with_access_level(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test create DTO respecting field visibility."""
        config = DTOConfig(access_level="public")
        CreateDTO = generator.generate_create_dto("TestModelVis", config=config)

        # Only public fields should be included
        assert "username" in CreateDTO.model_fields
        # Email is not public, so should be excluded
        assert "email" not in CreateDTO.model_fields

    def test_create_dto_nonexistent_model(self, generator: DTOGenerator) -> None:
        """Test generating create DTO for non-existent model."""
        with pytest.raises(ValueError, match=r"not registered|not found"):
            generator.generate_create_dto("NonExistent")
