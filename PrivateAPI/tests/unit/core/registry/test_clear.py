"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.registry import ModelConfig

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry

from .conftest import MockArticle, MockUser


@pytest.mark.unit
class TestModelRegistryClear:
    """Tests for ModelRegistry clear method."""

    def test_clear_empty_registry(self, registry: ModelRegistry) -> None:
        """Test clearing empty registry."""
        registry.clear()
        assert len(registry) == 0

    def test_clear_populated_registry(self, registry: ModelRegistry) -> None:
        """Test clearing populated registry."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        article_config = ModelConfig(model_class=MockArticle, table_name="articles")

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)

        assert len(registry) == 2

        registry.clear()
        assert len(registry) == 0
        assert registry.get_all_models() == []
        assert not registry.has_model("User")
        assert not registry.has_model_class(MockUser)
