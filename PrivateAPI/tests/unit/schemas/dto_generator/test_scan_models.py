"""
Tests for model scanning functionality.

This module tests the scan_models() method of DTOGenerator.
"""

from __future__ import annotations

import pytest

from app.core.registry import FieldVisibilityConfig, ModelConfig
from app.schemas.generator import DTOGenerator, ModelMetadata

from .conftest import TestModel


@pytest.mark.unit
class TestScanModels:
    """Test the scan_models() method."""

    def test_scan_models_empty_registry(self, generator: DTOGenerator) -> None:
        """Test scanning when no models are registered."""
        result = generator.scan_models()
        assert result == []

    def test_scan_models_single_model(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test scanning a single registered model."""
        result = generator.scan_models()

        assert len(result) == 1
        metadata = result[0]

        assert isinstance(metadata, ModelMetadata)
        assert metadata.model_name == "TestModel"
        assert metadata.model_class == TestModel
        assert metadata.table_name == "test_models"
        assert metadata.soft_delete is True

        # Check fields
        assert "email" in metadata.fields
        assert "username" in metadata.fields
        assert "bio" in metadata.fields
        assert "hashed_password" in metadata.fields

        # Check searchable/filterable fields
        assert "username" in metadata.searchable_fields
        assert "email" in metadata.searchable_fields
        assert "email" in metadata.filterable_fields

    def test_scan_models_specific_model(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test scanning a specific model by name."""
        result = generator.scan_models(model_names=["TestModel"])

        assert len(result) == 1
        assert result[0].model_name == "TestModel"

    def test_scan_models_nonexistent_model(self, generator: DTOGenerator) -> None:
        """Test scanning a model that doesn't exist."""
        with pytest.raises(ValueError, match="not registered"):
            generator.scan_models(model_names=["NonExistentModel"])

    def test_scan_models_with_visibility(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test scanning a model with field visibility configuration."""
        result = generator.scan_models(model_names=["TestModelVis"])

        assert len(result) == 1
        metadata = result[0]

        assert metadata.field_visibility is not None
        assert isinstance(metadata.field_visibility, FieldVisibilityConfig)
        assert "username" in metadata.field_visibility.public
        assert "email" in metadata.field_visibility.users
