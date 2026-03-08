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
class TestModelRegistryRegister:
    """Tests for ModelRegistry register_model method."""

    def test_register_model_success(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test successful model registration."""
        registry.register_model("User", sample_config)
        assert registry.has_model("User")
        assert registry.has_model_class(MockUser)

    def test_register_multiple_models(self, registry: ModelRegistry) -> None:
        """Test registering multiple models."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        article_config = ModelConfig(model_class=MockArticle, table_name="articles")
        comment_config = ModelConfig(model_class=MockComment, table_name="comments")

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)
        registry.register_model("Comment", comment_config)

        assert len(registry) == 3
        assert registry.has_model("User")
        assert registry.has_model("Article")
        assert registry.has_model("Comment")

    def test_register_model_empty_name(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test that registering with empty name raises ValueError."""
        with pytest.raises(ValueError, match="Model name cannot be empty"):
            registry.register_model("", sample_config)

    def test_register_model_duplicate(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test that registering duplicate model raises ValueError."""
        registry.register_model("User", sample_config)

        with pytest.raises(ValueError, match="already registered"):
            registry.register_model("User", sample_config)
