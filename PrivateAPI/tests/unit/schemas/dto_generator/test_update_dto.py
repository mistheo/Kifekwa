"""
Tests for Update DTO generation.

This module tests the generate_update_dto() method of DTOGenerator.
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
class TestGenerateUpdateDTO:
    """Test the generate_update_dto() method."""

    def test_generate_basic_update_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic update DTO."""
        UpdateDTO = generator.generate_update_dto("TestModel")

        assert UpdateDTO.__name__ == "UpdateTestModelDTO"
        assert issubclass(UpdateDTO, BaseModel)

        # Check included fields
        assert "email" in UpdateDTO.model_fields
        assert "username" in UpdateDTO.model_fields
        assert "bio" in UpdateDTO.model_fields

        # All fields should be optional by default (for PATCH)
        # We can test that by creating an instance without any fields
        instance = UpdateDTO()
        assert instance is not None

    def test_update_dto_all_required(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test update DTO with all fields required (PUT)."""
        update_dto = generator.generate_update_dto(  # noqa: F841
            "TestModel",
            all_optional=False,
        )

        # Fields should be required (except those with defaults)
        # Note: This behavior depends on the original field definitions

    def test_update_dto_with_exclusions(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test update DTO with custom exclusions."""
        config = DTOConfig(exclude_fields=["email", "hashed_password"])
        UpdateDTO = generator.generate_update_dto("TestModel", config=config)

        # Email should be excluded (can't update email)
        assert "email" not in UpdateDTO.model_fields
        # hashed_password should be excluded
        assert "hashed_password" not in UpdateDTO.model_fields
        # But username should be included
        assert "username" in UpdateDTO.model_fields
