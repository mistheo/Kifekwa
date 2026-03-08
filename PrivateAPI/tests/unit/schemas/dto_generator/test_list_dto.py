"""
Tests for List DTO generation.

This module tests the generate_list_dto() method of DTOGenerator.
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
class TestGenerateListDTO:
    """Test the generate_list_dto() method."""

    def test_generate_basic_list_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a list DTO."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListDTO = generator.generate_list_dto("TestModel", config=config)

        assert issubclass(ListDTO, BaseModel)

        # Should include public_id (always)
        assert "public_id" in ListDTO.model_fields

        # Should include searchable fields
        assert "username" in ListDTO.model_fields
        assert "email" in ListDTO.model_fields

        # Should exclude hashed_password
        assert "hashed_password" not in ListDTO.model_fields

    def test_list_dto_with_custom_fields(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test list DTO with custom field selection."""
        config = DTOConfig(
            include_fields=["public_id", "username"],
            exclude_fields=["hashed_password"],
        )
        ListDTO = generator.generate_list_dto("TestModel", config=config)

        # Only specified fields
        assert "public_id" in ListDTO.model_fields
        assert "username" in ListDTO.model_fields

        # Other fields excluded
        assert "email" not in ListDTO.model_fields
        assert "hashed_password" not in ListDTO.model_fields
