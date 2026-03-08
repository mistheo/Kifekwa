"""
Tests for BaseFastForgeDocument update hooks.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.models.base import BaseFastForgeDocument


@pytest.mark.unit
@pytest.mark.asyncio
class TestUpdateHooks:
    """Tests for before_save/update/replace hooks."""

    async def test_update_timestamp_on_save(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test that updated_at is updated on save.

        Given an existing document
        When the document is saved
        Then updated_at should be updated to current UTC time
        """
        await sample_doc.insert()
        original_updated_at = sample_doc.updated_at

        # Small delay to ensure timestamp difference
        import asyncio

        await asyncio.sleep(0.01)

        # Modify the document to trigger save
        sample_doc.is_active = True
        await sample_doc.save()

        # Reload from database to get fresh timestamp
        reloaded = await BaseFastForgeDocument.get(sample_doc.id)

        # Mongomock may return naive datetimes, so make them comparable
        if reloaded.updated_at.tzinfo is None:
            reloaded_updated_at = reloaded.updated_at.replace(tzinfo=UTC)
        else:
            reloaded_updated_at = reloaded.updated_at

        assert reloaded_updated_at > original_updated_at

    async def test_update_timestamp_on_replace(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test that updated_at is updated on replace.

        Given an existing document
        When the document is replaced
        Then updated_at should be updated to current UTC time
        """
        await sample_doc.insert()
        original_updated_at = sample_doc.updated_at

        # Small delay to ensure timestamp difference
        import asyncio

        await asyncio.sleep(0.01)

        before_replace = datetime.now(UTC)
        await sample_doc.replace()
        after_replace = datetime.now(UTC)

        assert sample_doc.updated_at > original_updated_at
        assert before_replace <= sample_doc.updated_at <= after_replace
