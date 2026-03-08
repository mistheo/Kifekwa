"""
Shared fixtures for DTOGenerator tests.

This module contains common test fixtures used across multiple test modules.
"""

from __future__ import annotations

from typing import Annotated

import pytest
from pydantic import EmailStr, Field

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import (
    EndpointConfig,
    FieldVisibilityConfig,
    ModelConfig,
    ModelRegistry,
)
from app.models.base import BaseFastForgeDocument
from app.schemas.generator import DTOGenerator


class TestModel(BaseFastForgeDocument):
    """Test model for DTOGenerator testing."""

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
    hashed_password: Annotated[
        str,
        Field(description="Hashed password (never exposed)"),
    ]

    class Settings:
        """Beanie settings."""

        name = "test_models"


@pytest.fixture
def clean_registry() -> ModelRegistry:
    """Provide a clean ModelRegistry for each test."""
    registry = ModelRegistry()
    registry.clear()
    return registry


@pytest.fixture
def test_model_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create a test model configuration."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
            CRUDOperation.READ: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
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
def test_model_with_visibility(clean_registry: ModelRegistry) -> ModelConfig:
    """Create a test model with field visibility configuration."""
    visibility = FieldVisibilityConfig(
        public=["public_id", "username"],
        users=["public_id", "username", "email", "bio"],
        owner=["public_id", "username", "email", "bio", "created_at"],
        admin=["public_id", "username", "email", "bio", "created_at", "updated_at"],
    )

    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(enabled=True),
        },
        field_visibility=visibility,
        searchable_fields=["username", "email"],
        filterable_fields=["email"],
    )
    clean_registry.register_model("TestModelVis", config)
    return config


@pytest.fixture
def generator(clean_registry: ModelRegistry) -> DTOGenerator:  # noqa: ARG001
    """Provide a DTOGenerator instance."""
    return DTOGenerator()
