"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

import pytest

from app.core.registry import ModelConfig, ModelRegistry

from .conftest import MockUser


@pytest.mark.unit
class TestModelRegistrySingleton:
    """Tests for ModelRegistry singleton behavior."""

    def test_singleton_same_instance(self) -> None:
        """Test that ModelRegistry returns the same instance."""
        registry1 = ModelRegistry()
        registry2 = ModelRegistry()
        assert registry1 is registry2

    def test_singleton_persists_data(self, registry: ModelRegistry) -> None:
        """Test that singleton persists data between calls."""
        config = ModelConfig(model_class=MockUser, table_name="users")
        registry.register_model("User", config)

        # Get a new reference (should be same instance)
        registry2 = ModelRegistry()
        assert registry2.has_model("User")
