"""
Tests for BaseFastForgeDocument serialization methods.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from app.models.base import BaseFastForgeDocument


@pytest.mark.unit
@pytest.mark.asyncio
class TestSerializationMethods:
    """Tests for serialization-related instance methods."""

    async def test_to_public_dict_excludes_id(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test to_public_dict excludes internal MongoDB ID.

        Given a document
        When converting to public dict
        Then internal id should be excluded but public_id included
        """
        await sample_doc.insert()

        public_dict = sample_doc.to_public_dict()

        assert "id" not in public_dict
        assert "public_id" in public_dict
        assert public_dict["public_id"] == str(sample_doc.public_id)

    async def test_to_public_dict_includes_standard_fields(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test to_public_dict includes standard fields.

        Given a document
        When converting to public dict
        Then all standard fields should be included
        """
        await sample_doc.insert()

        public_dict = sample_doc.to_public_dict()

        assert "public_id" in public_dict
        assert "created_at" in public_dict
        assert "updated_at" in public_dict
        assert "created_by" in public_dict
        assert "owner_id" in public_dict
        assert "is_active" in public_dict

    async def test_to_public_dict_with_exclude_fields(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test to_public_dict can exclude additional fields.

        Given a document
        When converting to public dict with exclude_fields
        Then specified fields should be excluded
        """
        await sample_doc.insert()

        public_dict = sample_doc.to_public_dict(exclude_fields={"created_at", "updated_at"})

        assert "id" not in public_dict
        assert "created_at" not in public_dict
        assert "updated_at" not in public_dict
        assert "public_id" in public_dict

    async def test_to_public_dict_json_serializable(
        self,
        init_test_db: None,
        sample_doc: BaseFastForgeDocument,
    ) -> None:
        """
        Test to_public_dict returns JSON-serializable data.

        Given a document
        When converting to public dict
        Then all values should be JSON-serializable (no objects)
        """
        import json

        await sample_doc.insert()

        public_dict = sample_doc.to_public_dict()

        # Should not raise exception
        json_str = json.dumps(public_dict)
        assert json_str is not None
