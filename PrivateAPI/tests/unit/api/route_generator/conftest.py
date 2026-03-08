"""Shared fixtures for RouteGenerator tests."""

from __future__ import annotations

from typing import Annotated

import pytest
from pydantic import EmailStr, Field

from app.api.generator import RouteGenerator
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.base import BaseFastForgeDocument


class SampleTestModel(BaseFastForgeDocument):
    """Sample test model for RouteGenerator testing."""

    email: Annotated[
        EmailStr,
        Field(
            description="User email address",
            examples=["test@example.com"],
        ),
    ]
    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=50,
            description="Username",
            examples=["testuser"],
        ),
    ]
    bio: Annotated[
        str | None,
        Field(
            default=None,
            max_length=250,
            description="User biography",
        ),
    ]

    class Settings:
        """Beanie settings."""

        name = "sample_test_models"


@pytest.fixture
def clean_registry() -> ModelRegistry:
    """Provide a clean ModelRegistry for each test."""
    registry = ModelRegistry()
    registry.clear()
    return registry


@pytest.fixture
def test_model_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create a test model configuration with all CRUD operations."""
    config = ModelConfig(
        model_class=SampleTestModel,
        table_name="sample_test_models",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
            CRUDOperation.READ: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
            CRUDOperation.UPDATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
            CRUDOperation.DELETE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.ADMIN,
            ),
            CRUDOperation.LIST: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
        },
        soft_delete=True,
        searchable_fields=["username", "email"],
        filterable_fields=["email"],
        sortable_fields=["username", "created_at"],
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def generator(clean_registry: ModelRegistry) -> RouteGenerator:  # noqa: ARG001
    """Provide a RouteGenerator instance."""
    return RouteGenerator()
