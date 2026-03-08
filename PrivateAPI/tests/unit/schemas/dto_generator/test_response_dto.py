"""
Tests for Response DTO generation.

This module tests the generate_response_dto() method of DTOGenerator.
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
class TestGenerateResponseDTO:
    """Test the generate_response_dto() method."""

    def test_generate_basic_response_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic response DTO."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModel", config=config)

        assert ResponseDTO.__name__ == "TestModelResponseDTO"
        assert issubclass(ResponseDTO, BaseModel)

        # Should include public_id
        assert "public_id" in ResponseDTO.model_fields

        # Should exclude internal id
        assert "id" not in ResponseDTO.model_fields

        # Should exclude hashed_password (explicitly excluded)
        assert "hashed_password" not in ResponseDTO.model_fields

        # Should include other fields
        assert "email" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

    def test_response_dto_with_access_level_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with public access level."""
        config = DTOConfig(access_level="public", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Only public fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

        # Private fields excluded
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_response_dto_with_access_level_users(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with authenticated users access level."""
        config = DTOConfig(access_level="users", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Users level includes email
        assert "email" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_response_dto_with_access_level_admin(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with admin access level."""
        config = DTOConfig(access_level="admin", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Admin level includes timestamps
        assert "created_at" in ResponseDTO.model_fields
        assert "updated_at" in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields
