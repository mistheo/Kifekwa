"""
Redis configuration and connection management for kifekwa.

This module handles Redis connection using redis-py (async) for caching,
rate limiting, and JWT token blacklisting. It provides connection management,
health checks, and graceful shutdown functionality.
"""

from __future__ import annotations

import logging

from redis.asyncio import Redis
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
)
from redis.exceptions import RedisError
from redis.exceptions import TimeoutError as RedisTimeoutError

from app.config.settings import Settings, get_settings
from app.utils.singleton import Singleton

logger = logging.getLogger(__name__)


class RedisManager(Singleton):
    """
    Singleton manager for Redis connection and lifecycle management.

    This class handles the lifecycle of the Redis connection including
    connection establishment, health checks, and graceful shutdown.

    Attributes
    ----------
    client : Redis | None
        The async Redis client instance.

    Examples
    --------
    >>> redis_manager = RedisManager()
    >>> await redis_manager.connect()
    >>> is_healthy = await redis_manager.health_check()
    >>> await redis_manager.disconnect()
    """

    def __init__(self) -> None:
        """Initialize instance attributes."""
        self.client: Redis | None = None
        self._settings: Settings | None = None

    @property
    def settings(self) -> Settings:
        """
        Get application settings.

        Returns
        -------
        Settings
            Application settings instance.
        """
        if self._settings is None:
            self._settings = get_settings()
        return self._settings

    @property
    def is_connected(self) -> bool:
        """
        Check if Redis is connected.

        Returns
        -------
        bool
            True if client exists and is connected.
        """
        return self.client is not None

    async def connect(self) -> None:
        """
        Establish connection to Redis.

        This method creates the Redis client and verifies connectivity.

        Raises
        ------
        RedisConnectionError
            If unable to connect to Redis.
        RedisTimeoutError
            If Redis server is not reachable within timeout.

        Examples
        --------
        >>> redis_manager = RedisManager()
        >>> await redis_manager.connect()
        """
        if self.is_connected:
            logger.warning("Redis already connected")
            return

        logger.info(
            "Connecting to Redis",
            extra={
                "url": self.settings.redis_url_str,
            },
        )

        try:
            # Create Redis client
            self.client = Redis.from_url(
                self.settings.redis_url_str,
                password=self.settings.REDIS_PASSWORD,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )

            # Verify connection with ping
            await self.client.ping()
            logger.info("Successfully connected to Redis")

        except (RedisConnectionError, RedisTimeoutError, RedisError) as e:
            logger.exception(
                "Failed to connect to Redis",
                extra={"error": str(e)},
            )
            self.client = None
            raise

    async def disconnect(self) -> None:
        """
        Gracefully disconnect from Redis.

        This method closes the Redis connection and resets the manager state.

        Examples
        --------
        >>> redis_manager = RedisManager()
        >>> await redis_manager.disconnect()
        """
        if self.client is not None:
            logger.info("Disconnecting from Redis")
            await self.client.close()
            self.client = None
            logger.info("Disconnected from Redis")
        else:
            logger.debug("No active Redis connection to close")

    async def health_check(self) -> dict[str, bool | str | None]:
        """
        Perform a health check on the Redis connection.

        This method pings the Redis server and returns the connection status.

        Returns
        -------
        dict[str, bool | str | None]
            Health check result with keys:
            - status: "healthy" or "unhealthy"
            - connected: bool indicating connection state
            - error: error message if unhealthy

        Examples
        --------
        >>> redis_manager = RedisManager()
        >>> health = await redis_manager.health_check()
        >>> print(health)
        {'status': 'healthy', 'connected': True, 'error': None}
        """
        result: dict[str, bool | str | None] = {
            "status": "unhealthy",
            "connected": False,
            "error": None,
        }

        if self.client is None:
            result["error"] = "No Redis connection"
            return result

        try:
            # Ping the server
            await self.client.ping()
            result["status"] = "healthy"
            result["connected"] = True

        except (RedisConnectionError, RedisTimeoutError, RedisError) as e:
            result["error"] = str(e)
            logger.warning(
                "Redis health check failed",
                extra={"error": str(e)},
            )

        return result


# Global instance for convenience
redis_manager = RedisManager()


async def get_redis() -> Redis:
    """
    Fastapi dependency to get the Redis instance.

    This function is used as a dependency in FastAPI routes
    to access Redis.

    Returns
    -------
    Redis
        The connected Redis client instance.

    Raises
    ------
    RuntimeError
        If Redis is not connected.

    Examples
    --------
    >>> from fastapi import Depends
    >>> @app.get("/cache")
    >>> async def get_cached(redis: Redis = Depends(get_redis)):
    ...     return await redis.get("my_key")
    """
    if redis_manager.client is None:
        msg = "Redis not connected"
        raise RuntimeError(msg)
    return redis_manager.client


async def connect_to_redis() -> None:
    """
    Connect to Redis.

    Convenience function to establish Redis connection.

    Examples
    --------
    >>> await connect_to_redis()
    """
    await redis_manager.connect()


async def disconnect_from_redis() -> None:
    """
    Disconnect from Redis.

    Convenience function to close Redis connection.

    Examples
    --------
    >>> await disconnect_from_redis()
    """
    await redis_manager.disconnect()


async def check_redis_health() -> dict[str, bool | str | None]:
    """
    Check Redis health.

    Convenience function to perform health check.

    Returns
    -------
    dict[str, bool | str | None]
        Health check result.

    Examples
    --------
    >>> health = await check_redis_health()
    >>> print(health["status"])
    healthy
    """
    return await redis_manager.health_check()
