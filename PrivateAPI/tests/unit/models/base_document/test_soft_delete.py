"""
Tests for BaseFastForgeDocument soft delete methods.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest

from app.core.exceptions.models import (
    DocumentAlreadyDeletedException,
    DocumentNotDeletedException,
    SoftDeleteNotActivatedException,
)
from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestSoftDeleteMethods:
    """Tests for soft delete-related instance methods."""

    async def test_is_deleted_false_for_active(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test is_deleted returns False for active document.

        Given an active document
        When checking if deleted
        Then False should be returned
        """
        await sample_doc.insert()

        assert sample_doc.is_deleted() is False
        assert sample_doc.is_active is True

    async def test_is_deleted_true_for_deleted(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test is_deleted returns True for soft-deleted document.

        Given a soft-deleted document
        When checking if deleted
        Then True should be returned
        """
        await sample_doc.insert()
        await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        assert sample_doc.is_deleted() is True
        assert sample_doc.is_active is False

    async def test_soft_delete_success(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test soft delete marks document as deleted.

        Given an active document
        When soft deleting
        Then is_active should be False and metadata should be set
        """
        await sample_doc.insert()
        before_delete = datetime.now(UTC)

        await sample_doc.soft_delete(deleted_by=mock_deleter_id)
        after_delete = datetime.now(UTC)

        # Reload from database to verify persistence
        reloaded = await BaseFastForgeDocument.get(sample_doc.id)

        assert reloaded.is_active is False
        assert reloaded.deleted_by == mock_deleter_id
        assert reloaded.deleted_at is not None

        # Mongomock may return naive datetimes and truncate microseconds
        if reloaded.deleted_at.tzinfo is None:
            deleted_at_aware = reloaded.deleted_at.replace(tzinfo=UTC)
        else:
            deleted_at_aware = reloaded.deleted_at

        # Allow 1 second tolerance due to mongomock's precision limitations
        assert (deleted_at_aware - before_delete).total_seconds() <= 1
        assert (after_delete - deleted_at_aware).total_seconds() <= 1

    async def test_soft_delete_raises_if_already_deleted(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test soft delete raises exception if already deleted.

        Given a soft-deleted document
        When attempting to soft delete again
        Then DocumentAlreadyDeletedException should be raised
        """
        await sample_doc.insert()
        await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        with pytest.raises(DocumentAlreadyDeletedException) as exc_info:
            await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        assert exc_info.value.model_name == "BaseFastForgeDocument"
        assert exc_info.value.identifier == str(sample_doc.public_id)

    async def test_soft_delete_raises_if_not_enabled(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test soft delete raises exception if not enabled.

        Given a document with soft delete disabled
        When attempting to soft delete
        Then SoftDeleteNotActivatedException should be raised
        """
        # Temporarily disable soft delete on the instance
        doc = BaseFastForgeDocument(created_by=mock_user_id)
        await doc.insert()

        # Monkey patch the class variable
        original_value = BaseFastForgeDocument._soft_delete_enabled
        BaseFastForgeDocument._soft_delete_enabled = False

        try:
            with pytest.raises(SoftDeleteNotActivatedException) as exc_info:
                await doc.soft_delete(deleted_by=mock_deleter_id)

            assert exc_info.value.model_name == "BaseFastForgeDocument"
        finally:
            # Restore original value
            BaseFastForgeDocument._soft_delete_enabled = original_value

    async def test_restore_success(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test restore makes document active again.

        Given a soft-deleted document
        When restoring
        Then is_active should be True and delete metadata should be cleared
        """
        await sample_doc.insert()
        await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        await sample_doc.restore()

        assert sample_doc.is_active is True
        assert sample_doc.deleted_at is None
        assert sample_doc.deleted_by is None

    async def test_restore_raises_if_not_deleted(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test restore raises exception if not deleted.

        Given an active document
        When attempting to restore
        Then DocumentNotDeletedException should be raised
        """
        await sample_doc.insert()

        with pytest.raises(DocumentNotDeletedException) as exc_info:
            await sample_doc.restore()

        assert exc_info.value.model_name == "BaseFastForgeDocument"
        assert exc_info.value.identifier == str(sample_doc.public_id)
