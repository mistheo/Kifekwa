"""
Unit tests for validation behavior in @crud_model decorator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry

from .conftest import MockDocument

if TYPE_CHECKING:
    from typing import Any


@pytest.mark.unit
class TestCrudModelValidation:
    """Tests for validation behavior in @crud_model."""

    def test_custom_permission_validator(self, registry: ModelRegistry) -> None:
        """Test using custom permission validator in EndpointConfig."""

        def custom_check(_user: Any, _resource: Any) -> bool:
            """Custom permission check."""
            return True

        @crud_model(
            table_name="protected",
            endpoints={
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.CUSTOM,
                    custom_permission=custom_check,
                ),
            },
        )
        class Protected(MockDocument):
            """Protected model."""

        config = registry.get_model_config("Protected")
        assert config is not None

        delete_ep = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_ep is not None
        assert delete_ep.auth_level == AuthLevel.CUSTOM
        assert delete_ep.custom_permission is custom_check
        assert delete_ep.custom_permission(None, None) is True

    def test_multiple_validators_per_field(self, registry: ModelRegistry) -> None:
        """Test that multiple validators can be assigned to a field."""

        def validator1(value: str) -> str:
            """First validator."""
            return value.strip()

        def validator2(value: str) -> str:
            """Second validator."""
            return value.lower()

        def validator3(value: str) -> str:
            """Third validator."""
            return value[:100]

        @crud_model(
            table_name="items",
            validators={
                "name": [validator1, validator2, validator3],
            },
        )
        class Item(MockDocument):
            """Item model."""

        config = registry.get_model_config("Item")
        assert config is not None
        assert len(config.validators["name"]) == 3
        assert config.validators["name"][0] is validator1
        assert config.validators["name"][1] is validator2
        assert config.validators["name"][2] is validator3

    def test_validators_empty_by_default(self, registry: ModelRegistry) -> None:
        """Test that validators dict is empty by default."""

        @crud_model(table_name="simple")
        class Simple(MockDocument):
            """Simple model."""

        config = registry.get_model_config("Simple")
        assert config is not None
        assert config.validators == {}

    def test_field_visibility_complex(self, registry: ModelRegistry) -> None:
        """Test complex field visibility configurations."""
        visibility = {
            "password": {"read": False, "list": False, "create": True, "update": True},
            "email": {"list": False, "create": True, "read": True, "update": True},
            "internal_id": {"read": False, "list": False, "create": False, "update": False},
            "public_name": {"read": True, "list": True, "create": True, "update": True},
        }

        @crud_model(table_name="users", field_visibility=visibility)
        class User(MockDocument):
            """User model."""

        config = registry.get_model_config("User")
        assert config is not None
        assert config.field_visibility == visibility
        assert config.field_visibility["password"]["read"] is False
        assert config.field_visibility["email"]["list"] is False
        assert config.field_visibility["internal_id"]["create"] is False
