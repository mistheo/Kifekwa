"""
Shared fixtures for BaseFastForgeDocument tests.
"""

import pytest
from beanie import PydanticObjectId

from app.models.base import BaseFastForgeDocument


@pytest.fixture
def sample_doc(mock_user_id: PydanticObjectId) -> BaseFastForgeDocument:
    """
    Create a sample document for testing.

    Parameters
    ----------
    mock_user_id : PydanticObjectId
        Mock user ID.

    Returns
    -------
    BaseFastForgeDocument
        Sample document instance.
    """
    return BaseFastForgeDocument(
        created_by=mock_user_id,
    )
