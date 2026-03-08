"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.core.registry import ModelConfig, ModelRegistry

from .conftest import MockUser


@pytest.mark.unit
class TestModelRegistryUnregister:
    """Tests for ModelRegistry unregister_model method."""

    def test_unregister_model_success(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test successful model unregistration."""
        registry.register_model("User", sample_config)
        assert registry.has_model("User") is True

        registry.unregister_model("User")
        assert registry.has_model("User") is False
        assert registry.has_model_class(MockUser) is False

    def test_unregister_model_not_exists(self, registry: ModelRegistry) -> None:
        """Test unregistering non-existent model raises KeyError."""
        with pytest.raises(KeyError, match="not registered"):
            registry.unregister_model("NonExistent")
