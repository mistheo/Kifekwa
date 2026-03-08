"""
Tests for BaseFastForgeDocument ownership methods.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from beanie import PydanticObjectId

    from app.models.base import BaseFastForgeDocument


@pytest.mark.unit
@pytest.mark.asyncio
class TestOwnershipMethods:
    """Tests for ownership-related instance methods."""

    async def test_is_owned_by_true(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_user_id: PydanticObjectId,
    ) -> None:
        """
        Test is_owned_by returns True for owner.

        Given a document with an owner
        When checking if owned by that user
        Then True should be returned
        """
        await sample_doc.insert()

        assert sample_doc.is_owned_by(mock_user_id) is True

    async def test_is_owned_by_false(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_owner_id: PydanticObjectId,
    ) -> None:
        """
        Test is_owned_by returns False for non-owner.

        Given a document with an owner
        When checking if owned by different user
        Then False should be returned
        """
        await sample_doc.insert()

        assert sample_doc.is_owned_by(mock_owner_id) is False

    async def test_is_created_by_true(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_user_id: PydanticObjectId,
    ) -> None:
        """
        Test is_created_by returns True for creator.

        Given a document created by a user
        When checking if created by that user
        Then True should be returned
        """
        await sample_doc.insert()

        assert sample_doc.is_created_by(mock_user_id) is True

    async def test_is_created_by_false(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
        mock_owner_id: PydanticObjectId,
    ) -> None:
        """
        Test is_created_by returns False for non-creator.

        Given a document created by a user
        When checking if created by different user
        Then False should be returned
        """
        await sample_doc.insert()

        assert sample_doc.is_created_by(mock_owner_id) is False
