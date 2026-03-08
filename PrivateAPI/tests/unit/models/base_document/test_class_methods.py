"""
Tests for BaseFastForgeDocument class methods.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

import pytest

from app.core.exceptions.models import DocumentNotFoundException
from app.models.base import BaseFastForgeDocument

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.mark.unit
@pytest.mark.asyncio
class TestClassMethods:
    """Tests for class methods (queries)."""

    async def test_find_by_public_id_success(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test finding a document by public_id.

        Given an existing document
        When searching by its public_id
        Then the document should be found
        """
        await sample_doc.insert()

        found = await BaseFastForgeDocument.find_by_public_id(sample_doc.public_id)

        assert found is not None
        assert found.public_id == sample_doc.public_id
        assert found.id == sample_doc.id

    async def test_find_by_public_id_not_found(
        self,
        init_test_db: None,
    ) -> None:
        """
        Test finding a non-existent document by public_id.

        Given a non-existent public_id
        When searching for the document
        Then None should be returned
        """
        non_existent_uuid = uuid4()

        found = await BaseFastForgeDocument.find_by_public_id(non_existent_uuid)

        assert found is None

    async def test_find_by_public_id_excludes_deleted(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test that soft-deleted documents are excluded by default.

        Given a soft-deleted document
        When searching by public_id without include_deleted
        Then None should be returned
        """
        await sample_doc.insert()
        await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        found = await BaseFastForgeDocument.find_by_public_id(sample_doc.public_id)

        assert found is None

    async def test_find_by_public_id_includes_deleted(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test that soft-deleted documents can be included.

        Given a soft-deleted document
        When searching by public_id with include_deleted=True
        Then the document should be found
        """
        await sample_doc.insert()
        await sample_doc.soft_delete(deleted_by=mock_deleter_id)

        found = await BaseFastForgeDocument.find_by_public_id(
            sample_doc.public_id,
            include_deleted=True,
        )

        assert found is not None
        assert found.public_id == sample_doc.public_id
        assert found.is_deleted()

    async def test_get_by_public_id_success(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test getting a document by public_id.

        Given an existing document
        When getting by its public_id
        Then the document should be returned
        """
        await sample_doc.insert()

        found = await BaseFastForgeDocument.get_by_public_id(sample_doc.public_id)

        assert found.public_id == sample_doc.public_id
        assert found.id == sample_doc.id

    async def test_get_by_public_id_raises_not_found(
        self,
        init_test_db: None,
    ) -> None:
        """
        Test that get_by_public_id raises exception when not found.

        Given a non-existent public_id
        When getting the document
        Then DocumentNotFoundException should be raised
        """
        non_existent_uuid = uuid4()

        with pytest.raises(DocumentNotFoundException) as exc_info:
            await BaseFastForgeDocument.get_by_public_id(non_existent_uuid)

        assert exc_info.value.model_name == "BaseFastForgeDocument"
        assert exc_info.value.identifier == str(non_existent_uuid)

    async def test_find_active(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test finding only active documents.

        Given active and deleted documents
        When searching for active documents
        Then only active documents should be returned
        """
        # Create active documents
        doc1 = BaseFastForgeDocument(created_by=mock_user_id)
        doc2 = BaseFastForgeDocument(created_by=mock_user_id)
        await doc1.insert()
        await doc2.insert()

        # Create and delete a document
        doc3 = BaseFastForgeDocument(created_by=mock_user_id)
        await doc3.insert()
        await doc3.soft_delete(deleted_by=mock_deleter_id)

        active_docs = await BaseFastForgeDocument.find_active()

        assert len(active_docs) == 2
        assert all(doc.is_active for doc in active_docs)
        assert doc1.public_id in [doc.public_id for doc in active_docs]
        assert doc2.public_id in [doc.public_id for doc in active_docs]
        assert doc3.public_id not in [doc.public_id for doc in active_docs]

    async def test_find_by_owner(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_owner_id: PydanticObjectId,
    ) -> None:
        """
        Test finding documents by owner.

        Given documents with different owners
        When searching by owner_id
        Then only documents owned by that user should be returned
        """
        # Create documents for owner 1
        doc1 = BaseFastForgeDocument(created_by=mock_user_id)
        doc2 = BaseFastForgeDocument(created_by=mock_user_id)
        await doc1.insert()
        await doc2.insert()

        # Create document for owner 2
        doc3 = BaseFastForgeDocument(created_by=mock_owner_id)
        await doc3.insert()

        owner1_docs = await BaseFastForgeDocument.find_by_owner(mock_user_id)

        assert len(owner1_docs) == 2
        assert all(doc.owner_id == mock_user_id for doc in owner1_docs)
        assert doc1.public_id in [doc.public_id for doc in owner1_docs]
        assert doc2.public_id in [doc.public_id for doc in owner1_docs]
        assert doc3.public_id not in [doc.public_id for doc in owner1_docs]

    async def test_find_by_owner_excludes_deleted(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test that find_by_owner excludes deleted documents by default.

        Given active and deleted documents for an owner
        When searching by owner_id
        Then only active documents should be returned
        """
        doc1 = BaseFastForgeDocument(created_by=mock_user_id)
        doc2 = BaseFastForgeDocument(created_by=mock_user_id)
        await doc1.insert()
        await doc2.insert()
        await doc2.soft_delete(deleted_by=mock_deleter_id)

        owner_docs = await BaseFastForgeDocument.find_by_owner(mock_user_id)

        assert len(owner_docs) == 1
        assert owner_docs[0].public_id == doc1.public_id

    async def test_find_by_owner_includes_deleted(
        self,
        init_test_db: None,
        mock_user_id: PydanticObjectId,
        mock_deleter_id: PydanticObjectId,
    ) -> None:
        """
        Test that find_by_owner can include deleted documents.

        Given active and deleted documents for an owner
        When searching by owner_id with include_deleted=True
        Then all documents should be returned
        """
        doc1 = BaseFastForgeDocument(created_by=mock_user_id)
        doc2 = BaseFastForgeDocument(created_by=mock_user_id)
        await doc1.insert()
        await doc2.insert()
        await doc2.soft_delete(deleted_by=mock_deleter_id)

        owner_docs = await BaseFastForgeDocument.find_by_owner(
            mock_user_id,
            include_deleted=True,
        )

        assert len(owner_docs) == 2
