"""
Unit tests for metadata configuration in @crud_model decorator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.decorators.model import crud_model

from .conftest import MockDocument

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry


@pytest.mark.unit
class TestCrudModelMetadata:
    """Tests for metadata configuration in @crud_model."""

    def test_custom_metadata(self, registry: ModelRegistry) -> None:
        """Test custom metadata storage."""
        metadata = {
            "version": "1.0",
            "description": "User management model",
            "tags": ["auth", "core"],
        }

        @crud_model(table_name="users", metadata=metadata)
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert config.metadata == metadata
        assert config.metadata["version"] == "1.0"

    def test_empty_metadata_by_default(self, registry: ModelRegistry) -> None:
        """Test that metadata is empty dict by default."""

        @crud_model(table_name="items")
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert config.metadata == {}
