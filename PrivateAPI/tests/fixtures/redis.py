"""
Redis fixtures for testing.

This module provides Redis-related fixtures using fakeredis
for mocking Redis in integration tests.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest_asyncio
from fakeredis import FakeAsyncRedis

from app.config.redis import redis_manager


@pytest_asyncio.fixture
async def mock_redis() -> AsyncGenerator[FakeAsyncRedis]:
    """
    Create a mock Redis client for testing.

    This fixture replaces the redis_manager.client with a fakeredis
    instance, allowing tests to use Redis functionality without
    requiring a real Redis server.

    Yields
    ------
    FakeAsyncRedis
        Mock async Redis client for testing.

    Notes
    -----
    The redis_manager.client is restored to None after the test
    to ensure clean state between tests.
    """
    # Create fake Redis client with same options as real client
    fake_redis: FakeAsyncRedis = FakeAsyncRedis(decode_responses=True)

    # Replace the real client with our fake
    redis_manager.client = fake_redis  # type: ignore[assignment]

    yield fake_redis

    # Cleanup: close fake redis and reset manager
    await fake_redis.aclose()
    redis_manager.client = None
