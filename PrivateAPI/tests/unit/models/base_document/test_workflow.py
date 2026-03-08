"""
Tests for BaseFastForgeDocument full workflow.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestFullWorkflow:
    """Integration tests for complete document lifecycle."""

    async def test_full_document_lifecycle(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test complete document lifecycle from creation to deletion and restoration.

        This test covers:
        - Document creation with auto-generated fields
        - Finding by public_id
        - Ownership verification
        - Soft deletion
        - Restoration
        - Serialization
        """
        # 1. Create document
        doc = BaseFastForgeDocument(created_by=mock_user_id)
        await doc.insert()

        assert doc.id is not None
        assert doc.public_id is not None
        assert doc.created_at is not None
        assert doc.updated_at is not None
        assert doc.owner_id == mock_user_id
        assert doc.is_active is True

        # 2. Find by public_id
        found = await BaseFastForgeDocument.find_by_public_id(doc.public_id)
        assert found is not None
        assert found.id == doc.id

        # 3. Verify ownership
        assert doc.is_owned_by(mock_user_id) is True
        assert doc.is_created_by(mock_user_id) is True

        # 4. Soft delete
        await doc.soft_delete(deleted_by=mock_deleter_id)
        assert doc.is_deleted() is True
        assert doc.deleted_by == mock_deleter_id

        # 5. Verify not found when deleted
        found = await BaseFastForgeDocument.find_by_public_id(doc.public_id)
        assert found is None

        # 6. Restore
        await doc.restore()
        assert doc.is_active is True
        assert doc.deleted_at is None

        # 7. Verify found after restoration
        found = await BaseFastForgeDocument.find_by_public_id(doc.public_id)
        assert found is not None

        # 8. Serialize to public dict
        public_dict = doc.to_public_dict()
        assert "id" not in public_dict
        assert "public_id" in public_dict
