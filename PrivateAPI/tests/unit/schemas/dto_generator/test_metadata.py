"""
Tests for model metadata retrieval.

This module tests the get_model_metadata() method of DTOGenerator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.core.registry import ModelConfig
    from app.schemas.generator import DTOGenerator


@pytest.mark.unit
class TestGetModelMetadata:
    """Test the get_model_metadata() method."""

    def test_get_existing_metadata(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test retrieving metadata for an existing model."""
        metadata = generator.get_model_metadata("TestModel")

        assert metadata is not None
        assert metadata.model_name == "TestModel"
        assert metadata.table_name == "test_models"

    def test_get_nonexistent_metadata(self, generator: DTOGenerator) -> None:
        """Test retrieving metadata for a non-existent model."""
        metadata = generator.get_model_metadata("NonExistent")
        assert metadata is None
