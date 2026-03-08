"""
Tests for PaginationMetadata.

This module tests the PaginationMetadata model.
"""

from __future__ import annotations

import pytest

from app.schemas.generator import PaginationMetadata


@pytest.mark.unit
class TestPaginationMetadata:
    """Test PaginationMetadata model."""

    def test_pagination_metadata_creation(self) -> None:
        """Test creating pagination metadata."""
        metadata = PaginationMetadata(total=100, page=1, limit=10, pages=10)

        assert metadata.total == 100
        assert metadata.page == 1
        assert metadata.limit == 10
        assert metadata.pages == 10

    def test_pagination_metadata_validation(self) -> None:
        """Test pagination metadata is a valid Pydantic model."""
        metadata = PaginationMetadata(total=50, page=2, limit=25, pages=2)

        # Should serialize properly
        data = metadata.model_dump()
        assert data["total"] == 50
        assert data["page"] == 2
