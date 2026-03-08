"""
Database configuration and connection management for kifekwa.

This module handles MongoDB connection using Motor (async driver) and
Beanie ODM initialization. It provides connection management, health checks,
and graceful shutdown functionality.
"""

import logging
from typing import TYPE_CHECKING, cast

from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from app.config.settings import Settings, get_settings
from app.utils.singleton import Singleton

if TYPE_CHECKING:
    from beanie import Document
    from pymongo.asynchronous.database import AsyncDatabase

logger = logging.getLogger(__name__)


class DatabaseManager(Singleton):
    """
    Singleton manager for MongoDB connection and Beanie initialization.

    This class handles the lifecycle of the MongoDB connection including
    connection establishment, health checks, and graceful shutdown.

    Attributes
    ----------
    client : AsyncIOMotorClient | None
        The Motor async client instance.
    database : AsyncIOMotorDatabase | None
        The connected database instance.

    Examples
    --------
    >>> db_manager = DatabaseManager()
    >>> await db_manager.connect()
    >>> is_healthy = await db_manager.health_check()
    >>> await db_manager.disconnect()
    """

    def __init__(self) -> None:
        """Initialize instance attributes."""
        self.client: AsyncIOMotorClient | None = None
        self.database: AsyncIOMotorDatabase | None = None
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
        Check if database is connected.

        Returns
        -------
        bool
            True if client exists and is connected.
        """
        return self.client is not None

    @property
    def is_initialized(self) -> bool:
        """
        Check if Beanie ODM is initialized.

        Returns
        -------
        bool
            True if Beanie has been initialized with document models.
        """
        return self._initialized

    async def connect(
        self,
        document_models: list[type["Document"]] | None = None,
    ) -> None:
        """
        Establish connection to MongoDB and initialize Beanie.

        This method creates the Motor client, connects to the database,
        and initializes Beanie with the provided document models.

        Parameters
        ----------
        document_models : list[type[Document]] | None, optional
            List of Beanie Document classes to initialize.
            If None, will attempt to auto-discover models.

        Raises
        ------
        ConnectionFailure
            If unable to connect to MongoDB.
        ServerSelectionTimeoutError
            If MongoDB server is not reachable within timeout.

        Examples
        --------
        >>> from app.models.base import BaseFastForgeDocument
        >>> db_manager = DatabaseManager()
        >>> await db_manager.connect(document_models=[BaseFastForgeDocument])
        """
        if self.is_connected and self.is_initialized:
            logger.warning("Database already connected and initialized")
            return

        logger.info(
            "Connecting to MongoDB",
            extra={
                "database": self.settings.MONGODB_DB_NAME,
                "min_pool_size": self.settings.MONGODB_MIN_POOL_SIZE,
                "max_pool_size": self.settings.MONGODB_MAX_POOL_SIZE,
            },
        )

        try:
            # Create Motor client with connection pooling
            self.client = AsyncIOMotorClient(
                self.settings.mongodb_url_str,
                minPoolSize=self.settings.MONGODB_MIN_POOL_SIZE,
                maxPoolSize=self.settings.MONGODB_MAX_POOL_SIZE,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
            )

            # Get database reference
            self.database = self.client[self.settings.MONGODB_DB_NAME]

            # Verify connection with ping
            await self.client.admin.command("ping")
            logger.info("Successfully connected to MongoDB")

            # Initialize Beanie ODM
            await self._init_beanie(document_models)

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.exception(
                "Failed to connect to MongoDB",
                extra={"error": str(e)},
            )
            self.client = None
            self.database = None
            raise

    async def _init_beanie(
        self,
        document_models: list[type["Document"]] | None = None,
    ) -> None:
        """
        Initialize Beanie ODM with document models.

        Parameters
        ----------
        document_models : list[type[Document]] | None, optional
            List of Beanie Document classes to initialize.

        Raises
        ------
        RuntimeError
            If database is not connected.
        """
        if self.database is None:
            msg = "Database not connected. Call connect() first."
            raise RuntimeError(msg)

        # Get models to initialize
        models = document_models or self._discover_models()

        if not models:
            logger.warning("No document models provided for Beanie initialization")
            self._initialized = True
            return

        logger.info(
            "Initializing Beanie ODM",
            extra={"models_count": len(models), "models": [m.__name__ for m in models]},
        )

        database = cast("AsyncDatabase", self.database)  # Cast to AsyncDatabase for mypy
        await init_beanie(
            database=database,
            document_models=models,
        )

        self._initialized = True
        logger.info("Beanie ODM initialized successfully")

    def _discover_models(self) -> list[type["Document"]]:
        """
        Auto-discover document models from the app.models package.

        This method imports and collects all Document subclasses
        from the models package.

        Returns
        -------
        list[type[Document]]
            List of discovered Document classes.

        Notes
        -----
        This is a basic implementation. In production, you might want
        to use a more sophisticated model registry.
        """
        models: list[type[Document]] = []

        try:
            # Import models module to trigger registration
            from app.models.base import BaseFastForgeDocument  # noqa: F401

            # BaseFastForgeDocument itself should not be registered
            # Only its concrete subclasses should be
            # For now, we return an empty list and let the caller provide models
            logger.debug("Model discovery completed")

        except ImportError as e:
            logger.warning(
                "Could not import models for discovery",
                extra={"error": str(e)},
            )

        return models

    async def disconnect(self) -> None:
        """
        Gracefully disconnect from MongoDB.

        This method closes all connections in the connection pool
        and resets the manager state.

        Examples
        --------
        >>> db_manager = DatabaseManager()
        >>> await db_manager.disconnect()
        """
        if self.client is not None:
            logger.info("Disconnecting from MongoDB")
            self.client.close()
            self.client = None
            self.database = None
            self._initialized = False
            logger.info("Disconnected from MongoDB")
        else:
            logger.debug("No active MongoDB connection to close")

    async def health_check(self) -> dict[str, bool | str | None]:
        """
        Perform a health check on the MongoDB connection.

        This method pings the MongoDB server and returns the connection status.

        Returns
        -------
        dict[str, bool | str | None]
            Health check result with keys:
            - status: "healthy" or "unhealthy"
            - connected: bool indicating connection state
            - database: name of the connected database
            - error: error message if unhealthy

        Examples
        --------
        >>> db_manager = DatabaseManager()
        >>> health = await db_manager.health_check()
        >>> print(health)
        {'status': 'healthy', 'connected': True, 'database': 'kifekwa', 'error': None}
        """
        result: dict[str, bool | str | None] = {
            "status": "unhealthy",
            "connected": False,
            "database": None,
            "error": None,
        }

        if self.client is None:
            result["error"] = "No database connection"
            return result

        try:
            # Ping the server
            await self.client.admin.command("ping")
            result["status"] = "healthy"
            result["connected"] = True
            result["database"] = self.settings.MONGODB_DB_NAME

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            result["error"] = str(e)
            logger.warning(
                "MongoDB health check failed",
                extra={"error": str(e)},
            )

        return result


# Global instance for convenience
db_manager = DatabaseManager()


async def get_database() -> AsyncIOMotorDatabase:
    """
    Fastapi dependency to get the database instance.

    This function is used as a dependency in FastAPI routes
    to access the database.

    Returns
    -------
    AsyncIOMotorDatabase
        The connected database instance.

    Raises
    ------
    RuntimeError
        If database is not connected.

    Examples
    --------
    >>> from fastapi import Depends
    >>> @app.get("/items")
    >>> async def get_items(db: AsyncIOMotorDatabase = Depends(get_database)):
    ...     return await db.items.find().to_list(100)
    """
    if db_manager.database is None:
        msg = "Database not connected"
        raise RuntimeError(msg)
    return db_manager.database


async def connect_to_database(
    document_models: list[type["Document"]] | None = None,
) -> None:
    """
    Connect to the database.

    Convenience function to establish database connection.

    Parameters
    ----------
    document_models : list[type[Document]] | None, optional
        List of Beanie Document classes to initialize.

    Examples
    --------
    >>> await connect_to_database([User, Article])
    """
    await db_manager.connect(document_models)


async def disconnect_from_database() -> None:
    """
    Disconnect from the database.

    Convenience function to close database connection.

    Examples
    --------
    >>> await disconnect_from_database()
    """
    await db_manager.disconnect()


async def check_database_health() -> dict[str, bool | str | None]:
    """
    Check database health.

    Convenience function to perform health check.

    Returns
    -------
    dict[str, bool | str | None]
        Health check result.

    Examples
    --------
    >>> health = await check_database_health()
    >>> print(health["status"])
    healthy
    """
    return await db_manager.health_check()
