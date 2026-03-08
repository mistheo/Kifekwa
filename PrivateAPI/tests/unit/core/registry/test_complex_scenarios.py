"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig

if TYPE_CHECKING:
    from app.core.registry import ModelRegistry

from .conftest import MockArticle, MockUser


@pytest.mark.unit
class TestModelRegistryComplexScenarios:
    """Tests for complex ModelRegistry scenarios."""

    def test_register_update_unregister_cycle(
        self, registry: ModelRegistry, sample_config: ModelConfig
    ) -> None:
        """Test full lifecycle: register, update, unregister."""
        # Register
        registry.register_model("User", sample_config)
        assert registry.has_model("User")

        # Update
        updated_config = ModelConfig(model_class=MockUser, table_name="updated_users")
        registry.update_model("User", updated_config)
        retrieved = registry.get_model_config("User")
        assert retrieved is not None
        assert retrieved.table_name == "updated_users"

        # Unregister
        registry.unregister_model("User")
        assert not registry.has_model("User")

    def test_multiple_models_different_configs(self, registry: ModelRegistry) -> None:
        """Test multiple models with different configurations."""
        # User with all endpoints
        user_config = ModelConfig(
            model_class=MockUser,
            table_name="users",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
                CRUDOperation.READ: EndpointConfig(
                    enabled=True, auth_level=AuthLevel.AUTHENTICATED
                ),
            },
            admin_ui=True,
        )

        # Article with limited endpoints
        article_config = ModelConfig(
            model_class=MockArticle,
            table_name="articles",
            endpoints={
                CRUDOperation.READ: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
            },
            admin_ui=False,
        )

        registry.register_model("User", user_config)
        registry.register_model("Article", article_config)

        # Verify configs are independent
        user = registry.get_model_config("User")
        article = registry.get_model_config("Article")

        assert user is not None
        assert article is not None
        assert user.admin_ui is True
        assert article.admin_ui is False
        assert len(user.endpoints) == 2
        assert len(article.endpoints) == 1

    def test_registry_isolation_after_clear(self, registry: ModelRegistry) -> None:
        """Test that registry is properly isolated after clear."""
        user_config = ModelConfig(model_class=MockUser, table_name="users")
        registry.register_model("User", user_config)

        registry.clear()

        # Should be able to register again after clear
        registry.register_model("User", user_config)
        assert registry.has_model("User")
