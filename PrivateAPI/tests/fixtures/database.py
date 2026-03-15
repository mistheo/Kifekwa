"""
Database fixtures for testing.

This module provides database-related fixtures including mock MongoDB
client and Beanie initialization.
"""

from collections.abc import AsyncGenerator

import pytest_asyncio
from beanie import init_beanie
from mongomock_motor import AsyncMongoMockClient

from app.models.event import Event
from app.models.file import File
from app.models.group import Group
from app.models.group_membership import GroupMembership
from app.models.user import User


@pytest_asyncio.fixture
async def mock_db() -> AsyncGenerator[AsyncMongoMockClient]:
    """
    Create a mock MongoDB database for testing.

    Yields
    ------
    AsyncMongoMockClient
        Mock MongoDB client for testing.
    """
    client = AsyncMongoMockClient()
    yield client
    client.close()


@pytest_asyncio.fixture
async def init_test_db(mock_db: AsyncMongoMockClient) -> None:
    """
    Initialize Beanie with test database.

    Parameters
    ----------
    mock_db : AsyncMongoMockClient
        Mock MongoDB client.
    """
    await init_beanie(
        database=mock_db.test_db,
        document_models=[User, Group, GroupMembership, File, Event],
    )
