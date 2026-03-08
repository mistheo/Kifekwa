"""
Tests for List Response Schema generation.

This module tests the generate_list_response_schema() method of DTOGenerator.
"""

# ruff: noqa: N806

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from pydantic import BaseModel

from app.schemas.generator import DTOConfig, DTOGenerator, PaginationMetadata

if TYPE_CHECKING:
    from app.core.registry import ModelConfig


@pytest.mark.unit
class TestGenerateListResponseSchema:
    """Test the generate_list_response_schema() method."""

    def test_generate_basic_list_response_schema(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic list response schema."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        # Check it's a Pydantic model
        assert issubclass(ListResponseSchema, BaseModel)

        # Check it has the right fields
        assert "items" in ListResponseSchema.model_fields
        assert "metadata" in ListResponseSchema.model_fields

        # Test instantiation
        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=0, page=1, limit=10, pages=0),
        )
        assert response.items == []
        assert response.metadata.total == 0

    def test_list_response_schema_with_items(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test list response schema with actual items."""
        config = DTOConfig(
            include_fields=["public_id", "username"],
            exclude_fields=["hashed_password"],
        )
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        # Create mock item data
        item_data = {"public_id": str(uuid4()), "username": "testuser"}

        response = ListResponseSchema(
            items=[item_data],
            metadata=PaginationMetadata(total=1, page=1, limit=10, pages=1),
        )

        assert len(response.items) == 1
        assert response.metadata.total == 1
        assert response.metadata.page == 1
        assert response.metadata.limit == 10
        assert response.metadata.pages == 1

    def test_list_response_schema_serialization(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that list response schema serializes properly."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=100, page=2, limit=20, pages=5),
        )

        # Serialize to dict
        data = response.model_dump()

        assert "items" in data
        assert "metadata" in data
        assert data["metadata"]["total"] == 100
        assert data["metadata"]["page"] == 2
        assert data["metadata"]["limit"] == 20
        assert data["metadata"]["pages"] == 5

    def test_list_response_schema_with_visibility(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test list response schema respecting field visibility."""
        config = DTOConfig(
            access_level="public",
            exclude_fields=["hashed_password"],
        )
        ListResponseSchema = generator.generate_list_response_schema("TestModelVis", config=config)

        # Should be able to create instance
        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=0, page=1, limit=10, pages=0),
        )

        assert response.items == []
        assert isinstance(response.metadata, PaginationMetadata)

    def test_list_response_schema_name(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that list response schema has correct naming."""
        ListResponseSchema = generator.generate_list_response_schema("TestModel")

        # Check the generated class name
        assert ListResponseSchema.__name__ == "TestModelListResponse"
