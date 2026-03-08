"""
User-related fixtures for testing.

This module provides fixtures for creating mock user IDs and user instances.
"""

import bcrypt
import pytest
from beanie import PydanticObjectId


@pytest.fixture
def hashed_password() -> str:
    """
    Create a properly hashed password for testing.

    Uses bcrypt to hash the password "TestPassword123!" with rounds=4
    for faster test execution while maintaining valid hash format.

    Returns
    -------
    str
        Bcrypt hashed password string.

    Examples
    --------
    >>> user = User(
    ...     email="test@example.com",
    ...     username="testuser",
    ...     hashed_password=hashed_password,
    ...     created_by=mock_user_id,
    ... )
    """
    # Use low rounds (4) for testing speed while maintaining valid hash format
    return bcrypt.hashpw(b"TestPassword123!", bcrypt.gensalt(rounds=4)).decode()


@pytest.fixture
def mock_user_id() -> PydanticObjectId:
    """
    Create a mock user ID for testing.

    Returns
    -------
    PydanticObjectId
        Test user ID.
    """
    return PydanticObjectId()


@pytest.fixture
def mock_owner_id() -> PydanticObjectId:
    """
    Create a mock owner ID for testing.

    Returns
    -------
    PydanticObjectId
        Test owner ID.
    """
    return PydanticObjectId()


@pytest.fixture
def mock_deleter_id() -> PydanticObjectId:
    """
    Create a mock deleter ID for testing.

    Returns
    -------
    PydanticObjectId
        Test deleter ID.
    """
    return PydanticObjectId()
