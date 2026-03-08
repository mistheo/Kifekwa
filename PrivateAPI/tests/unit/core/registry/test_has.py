"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.core.registry import ModelConfig, ModelRegistry

from .conftest import MockArticle, MockUser


@pytest.mark.unit
class TestModelRegistryHas:
    """Tests for ModelRegistry has methods."""

    def test_has_model_true(self, registry: ModelRegistry, sample_config: ModelConfig) -> None:
        """Test has_model returns True for registered model."""
        registry.register_model("User", sample_config)
        assert registry.has_model("User") is True

    def test_has_model_false(self, registry: ModelRegistry) -> None:
        """Test has_model returns False for unregistered model."""
        assert registry.has_model("NonExistent") is False

    def test_has_model_class_true(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test has_model_class returns True for registered class."""
        registry.register_model("User", sample_config)
        assert registry.has_model_class(MockUser) is True

    def test_has_model_class_false(self, registry: ModelRegistry) -> None:
        """Test has_model_class returns False for unregistered class."""
        assert registry.has_model_class(MockArticle) is False

    def test_contains_operator(self, registry: ModelRegistry, sample_config: ModelConfig) -> None:
        """Test 'in' operator for registry."""
        registry.register_model("User", sample_config)
        assert "User" in registry
        assert "NonExistent" not in registry
