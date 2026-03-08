"""
Shared fixtures for User model tests.

This module contains fixtures used across multiple user model test modules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app.models.user import User

if TYPE_CHECKING:
    from beanie import PydanticObjectId


@pytest.fixture
async def sample_user(
    init_test_db: None,  # noqa: ARG001
    mock_user_id: PydanticObjectId,
    hashed_password: str,
) -> User:
    """
    Create a sample user for testing.

    Parameters
    ----------
    init_test_db : None
        Database initialization fixture.
    mock_user_id : PydanticObjectId
        Mock user ID for created_by.
    hashed_password : str
        Bcrypt hashed password fixture.

    Returns
    -------
    User
        Sample user instance.
    """
    return User(
        email="test@example.com",
        username="test_user",
        hashed_password=hashed_password,
        created_by=mock_user_id,
    )
