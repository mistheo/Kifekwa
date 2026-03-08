"""End-to-end tests for the complete authentication flow."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from beanie import PydanticObjectId

from app.core.context.user_context import (
    clear_current_user,
    get_current_user_from_context,
    set_current_user,
)
from app.core.exceptions.models import InvalidDocumentAttributeException

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@pytest.mark.integration
class TestEndToEndAuthFlow:
    """End-to-end tests for the complete authentication flow."""

    async def test_complete_flow_with_authenticated_user(self, sample_user: UserContext):
        """Test complete flow: middleware sets context -> hook uses context."""
        from .conftest import SimpleTestDoc

        # Step 1: Middleware authenticates user and sets context
        set_current_user(sample_user)

        # Verify middleware set context correctly
        current = get_current_user_from_context()
        assert current is not None
        assert current.id == sample_user.id

        # Step 2: Create document (hook should use context)
        doc = SimpleTestDoc(title="Authenticated Doc", content="Content")
        await doc._set_owner_id_from_created_by_on_insert()

        # Step 3: Verify hook used context correctly
        assert doc.created_by is not None
        assert doc.created_by == PydanticObjectId(sample_user.id)
        assert doc.owner_id == doc.created_by

    async def test_complete_flow_without_authentication(self):
        """Test that document creation fails without authentication."""
        from .conftest import SimpleTestDoc

        # Step 1: No middleware auth (context is None)
        clear_current_user()
        assert get_current_user_from_context() is None

        # Step 2: Try to create document
        doc = SimpleTestDoc(title="Unauthenticated Doc", content="Content")

        # Step 3: Hook should fail due to no authenticated user
        with pytest.raises(InvalidDocumentAttributeException) as exc_info:
            await doc._set_owner_id_from_created_by_on_insert()

        assert "created_by must be set before document insertion" in str(exc_info.value)

    async def test_multiple_documents_same_user_context(self, sample_user: UserContext):
        """Test creating multiple documents with the same authenticated user."""
        from .conftest import SimpleTestDoc

        # Set user context once
        set_current_user(sample_user)

        # Create multiple documents
        docs = []
        for i in range(3):
            doc = SimpleTestDoc(title=f"Doc {i}", content=f"Content {i}")
            await doc._set_owner_id_from_created_by_on_insert()
            docs.append(doc)

        # All should have the same creator
        expected_id = PydanticObjectId(sample_user.id)
        for doc in docs:
            assert doc.created_by == expected_id
            assert doc.owner_id == expected_id

    async def test_context_switching_between_users(
        self, sample_user: UserContext, admin_user: UserContext
    ):
        """Test switching between different user contexts."""
        from .conftest import SimpleTestDoc

        # Create doc as user 1
        set_current_user(sample_user)
        doc1 = SimpleTestDoc(title="User Doc", content="Content")
        await doc1._set_owner_id_from_created_by_on_insert()
        assert doc1.created_by == PydanticObjectId(sample_user.id)

        # Switch to user 2
        clear_current_user()
        set_current_user(admin_user)
        doc2 = SimpleTestDoc(title="Admin Doc", content="Content")
        await doc2._set_owner_id_from_created_by_on_insert()
        assert doc2.created_by == PydanticObjectId(admin_user.id)

        # Verify they have different creators
        assert doc1.created_by != doc2.created_by
