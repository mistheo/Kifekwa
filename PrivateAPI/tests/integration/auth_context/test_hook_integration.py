"""Integration tests for hooks using context."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from beanie import PydanticObjectId

from app.core.context.user_context import (
    clear_current_user,
    set_current_user,
)
from app.core.exceptions.models import InvalidDocumentAttributeException

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@pytest.mark.integration
class TestHookIntegration:
    """Integration tests for hooks using context."""

    async def test_hook_auto_sets_created_by_from_context(self, sample_user: UserContext):
        """Test that document hooks automatically set created_by from context."""
        from .conftest import SimpleTestDoc

        # Set user in context
        set_current_user(sample_user)

        # Create document without explicit created_by
        doc = SimpleTestDoc(title="Test", content="Content")

        # created_by should be None before insert
        assert doc.created_by is None
        assert doc.owner_id is None

        # Trigger the before_insert hook manually (simulating insert)
        await doc._set_owner_id_from_created_by_on_insert()

        # Hook should have auto-populated created_by from context
        assert doc.created_by is not None
        assert doc.created_by == PydanticObjectId(sample_user.id)
        assert doc.owner_id == doc.created_by

    async def test_hook_uses_explicit_created_by_when_provided(self):
        """Test that explicit created_by takes precedence over context."""
        from app.core.context.types import UserContext, UserRole

        from .conftest import SimpleTestDoc

        # Set user in context
        user1 = UserContext(
            id="507f1f77bcf86cd799439013",
            email="user1@example.com",
            role=UserRole.USER,
            username="user1",
        )
        set_current_user(user1)

        # Create document with explicit created_by (different user)
        explicit_creator_id = PydanticObjectId("507f1f77bcf86cd799439014")
        doc = SimpleTestDoc(
            title="Test",
            content="Content",
            created_by=explicit_creator_id,
        )

        # Trigger hook
        await doc._set_owner_id_from_created_by_on_insert()

        # Should use explicit created_by, not context
        assert doc.created_by == explicit_creator_id
        assert doc.owner_id == explicit_creator_id

    async def test_hook_raises_error_when_no_context_and_no_created_by(self):
        """Test that hook raises error when no user in context and no explicit created_by."""
        from .conftest import SimpleTestDoc

        # Clear context
        clear_current_user()

        # Create document without created_by
        doc = SimpleTestDoc(title="Test", content="Content")

        # Hook should raise error
        with pytest.raises(InvalidDocumentAttributeException) as exc_info:
            await doc._set_owner_id_from_created_by_on_insert()

        assert "created_by must be set before document insertion" in str(exc_info.value)

    async def test_hook_with_different_user_roles(
        self, sample_user: UserContext, admin_user: UserContext
    ):
        """Test hooks work correctly with different user roles."""
        from .conftest import SimpleTestDoc

        # Test with regular user
        set_current_user(sample_user)
        doc1 = SimpleTestDoc(title="User Doc", content="Content")
        await doc1._set_owner_id_from_created_by_on_insert()
        assert doc1.created_by == PydanticObjectId(sample_user.id)

        # Clear and test with admin
        clear_current_user()
        set_current_user(admin_user)
        doc2 = SimpleTestDoc(title="Admin Doc", content="Content")
        await doc2._set_owner_id_from_created_by_on_insert()
        assert doc2.created_by == PydanticObjectId(admin_user.id)
