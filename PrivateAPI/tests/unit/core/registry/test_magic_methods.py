"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.registry import ModelConfig

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry

from .conftest import MockArticle, MockComment, MockUser


@pytest.mark.unit
class TestModelRegistryMagicMethods:
    """Tests for ModelRegistry magic methods."""

    def test_len_empty(self, registry: ModelRegistry) -> None:
        """Test __len__ with empty registry."""
        assert len(registry) == 0

    def test_len_populated(self, registry: ModelRegistry) -> None:
        """Test __len__ with populated registry."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        article_config = ModelConfig(model_class=MockArticle, table_name="articles")
        comment_config = ModelConfig(model_class=MockComment, table_name="comments")

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)
        registry.register_model("Comment", comment_config)

        assert len(registry) == 3

    def test_repr(self, registry: ModelRegistry) -> None:
        """Test __repr__ method."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        registry.register_model("User", user_config)

        repr_str = repr(registry)
        assert "ModelRegistry" in repr_str
        assert "models=1" in repr_str
