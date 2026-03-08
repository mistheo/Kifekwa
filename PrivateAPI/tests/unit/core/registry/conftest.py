"""Shared fixtures for ModelRegistry tests."""

from __future__ import annotations

import pytest

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry


# Mock model classes for testing
class MockUser:
    """Mock User model for testing."""


class MockArticle:
    """Mock Article model for testing."""


class MockComment:
    """Mock Comment model for testing."""


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    # Clear singleton instance before each test
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()


@pytest.fixture
def sample_config() -> ModelConfig:
    """Create a sample ModelConfig for testing."""
    return ModelConfig(
        model_class=MockUser,
        table_name="users",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(enabled=True, auth_level=AuthLevel.PUBLIC),
            CRUDOperation.READ: EndpointConfig(enabled=True, auth_level=AuthLevel.AUTHENTICATED),
            CRUDOperation.UPDATE: EndpointConfig(enabled=True, auth_level=AuthLevel.OWNER),
            CRUDOperation.DELETE: EndpointConfig(enabled=True, auth_level=AuthLevel.ADMIN),
            CRUDOperation.LIST: EndpointConfig(enabled=True, auth_level=AuthLevel.AUTHENTICATED),
        },
        soft_delete=True,
        admin_ui=True,
        searchable_fields=["username", "email"],
        filterable_fields=["role", "is_active"],
        sortable_fields=["created_at", "username"],
    )
