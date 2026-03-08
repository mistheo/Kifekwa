"""Shared fixtures for authentication context integration tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from beanie import PydanticObjectId

from app.core.context.user_context import clear_current_user

if TYPE_CHECKING:
    from app.core.context.types import UserContext


class SimpleTestDoc:
    """Simple test document that mimics BaseFastForgeDocument for testing."""

    def __init__(self, title: str, content: str, created_by: PydanticObjectId | None = None):
        self.title = title
        self.content = content
        self.created_by = created_by
        self.owner_id: PydanticObjectId | None = None

    # Copy the hook method from BaseFastForgeDocument for testing
    async def _set_owner_id_from_created_by_on_insert(self) -> None:
        """Hook to test created_by auto-population from context."""
        from app.core.context.user_context import get_current_user_from_context
        from app.core.exceptions.models import InvalidDocumentAttributeException

        # Auto-populate created_by from current user context if not set
        if self.created_by is None:
            current_user = get_current_user_from_context()
            if current_user is not None:
                # Convert string ID to PydanticObjectId
                self.created_by = PydanticObjectId(current_user.id)
            else:
                hint = "Either set created_by explicitly or ensure the user is authenticated."
                # No user in context - this is an error
                raise InvalidDocumentAttributeException(
                    model_name=self.__class__.__name__,
                    attribute_name="created_by",
                    reason="created_by must be set before document insertion",
                    details={
                        "message": "Attribute is required to set 'owner_id' during insert.",
                        "hint": hint,
                    },
                )

        # Set owner_id to match created_by initially
        self.owner_id = self.created_by


@pytest.fixture(autouse=True)
async def clear_context():
    """Clear user context before and after each test."""
    clear_current_user()
    yield
    clear_current_user()


@pytest.fixture
def sample_user() -> UserContext:
    """Create a sample user context for testing."""
    from app.core.context.types import UserContext, UserRole

    return UserContext(
        id="507f1f77bcf86cd799439011",
        email="test@example.com",
        role=UserRole.USER,
        username="testuser",
    )


@pytest.fixture
def admin_user() -> UserContext:
    """Create an admin user context for testing."""
    from app.core.context.types import UserContext, UserRole

    return UserContext(
        id="507f1f77bcf86cd799439012",
        email="admin@example.com",
        role=UserRole.ADMIN,
        username="adminuser",
    )
