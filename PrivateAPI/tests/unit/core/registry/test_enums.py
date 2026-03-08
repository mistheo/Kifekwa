"""Unit tests for ModelRegistry.

Tests for registry functionality.
"""

from __future__ import annotations

import pytest

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation


@pytest.mark.unit
class TestAuthLevel:
    """Tests for AuthLevel enum."""

    def test_auth_level_values(self) -> None:
        """Test that AuthLevel has expected values."""
        assert AuthLevel.PUBLIC.value == "public"
        assert AuthLevel.AUTHENTICATED.value == "authenticated"
        assert AuthLevel.OWNER.value == "owner"
        assert AuthLevel.ADMIN.value == "admin"
        assert AuthLevel.CUSTOM.value == "custom"

    def test_auth_level_comparison(self) -> None:
        """Test AuthLevel enum comparison."""
        assert AuthLevel.PUBLIC == AuthLevel.PUBLIC
        assert AuthLevel.PUBLIC != AuthLevel.AUTHENTICATED


@pytest.mark.unit
class TestCRUDOperation:
    """Tests for CRUDOperation enum."""

    def test_crud_operation_values(self) -> None:
        """Test that CRUDOperation has expected values."""
        assert CRUDOperation.CREATE.value == "create"
        assert CRUDOperation.READ.value == "read"
        assert CRUDOperation.UPDATE.value == "update"
        assert CRUDOperation.DELETE.value == "delete"
        assert CRUDOperation.LIST.value == "list"
