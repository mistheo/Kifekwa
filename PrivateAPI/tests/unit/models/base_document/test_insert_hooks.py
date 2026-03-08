"""
Tests for BaseFastForgeDocument insert hooks.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest

from app.core.exceptions.models import InvalidDocumentAttributeException
from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestInsertHooks:
    """Tests for before_insert hooks."""

    async def test_set_timestamps_on_insert(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test that created_at and updated_at are set on insert.

        Given a new document
        When the document is inserted
        Then created_at and updated_at should be set to current UTC time
        """
        before_insert = datetime.now(UTC)
        await sample_doc.insert()
        after_insert = datetime.now(UTC)

        assert sample_doc.created_at is not None
        assert sample_doc.updated_at is not None
        assert before_insert <= sample_doc.created_at <= after_insert
        assert before_insert <= sample_doc.updated_at <= after_insert
        assert sample_doc.created_at == sample_doc.updated_at

    async def test_set_public_uuid_on_insert(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test that public_id is generated on insert if not provided.

        Given a new document without public_id
        When the document is inserted
        Then public_id should be auto-generated as UUID v4
        """
        # Reset public_id to None to test auto-generation
        sample_doc.public_id = None  # type: ignore[assignment]
        await sample_doc.insert()

        assert sample_doc.public_id is not None
        assert isinstance(sample_doc.public_id, type(uuid4()))

    async def test_public_uuid_preserved_if_provided(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test that provided public_id is preserved on insert.

        Given a new document with explicit public_id
        When the document is inserted
        Then the provided public_id should be preserved
        """
        custom_uuid = uuid4()
        sample_doc.public_id = custom_uuid
        await sample_doc.insert()

        assert sample_doc.public_id == custom_uuid

    async def test_set_owner_id_with_created_by_on_insert(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
    ) -> None:
        """
        Test that owner_id is set to created_by on insert.

        Given a new document with created_by set
        When the document is inserted
        Then owner_id should be set to the same value as created_by
        """
        doc = BaseFastForgeDocument(created_by=mock_user_id)
        await doc.insert()

        assert doc.owner_id == mock_user_id
        assert doc.owner_id == doc.created_by

    async def test_insert_fails_without_created_by(
        self,
        init_test_db: None,
    ) -> None:
        """
        Test that insert fails if created_by is not set.

        Given a new document without created_by
        When attempting to insert the document
        Then InvalidDocumentAttributeException should be raised
        """
        doc = BaseFastForgeDocument()

        with pytest.raises(InvalidDocumentAttributeException) as exc_info:
            await doc.insert()

        assert exc_info.value.model_name == "BaseFastForgeDocument"
        assert exc_info.value.attribute_name == "created_by"
        assert "must be set" in exc_info.value.reason
