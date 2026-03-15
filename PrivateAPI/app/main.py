"""
kifekwa API - Main application entry point.

This module initializes the FastAPI application with:
- Lifespan management (startup/shutdown events)
- Database connection handling
- Health check endpoints
- CORS middleware configuration
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import (
    check_database_health,
    check_redis_health,
    connect_to_database,
    connect_to_redis,
    disconnect_from_database,
    disconnect_from_redis,
    get_settings,
)
from app.config.redis import redis_manager
from app.core.middleware.auth_middleware import AuthenticationMiddleware
from app.core.middleware.rate_limit_middleware import get_limiter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_document_models() -> list:
    """
    Get all document models to register with Beanie.

    This function imports and returns all Document subclasses
    that should be initialized with Beanie.

    Returns
    -------
    list
        List of Document classes to register.

    Notes
    -----
    Add new models to this list as they are created.
    BaseFastForgeDocument is included as it's a concrete Document class
    with its own collection settings.
    """
    from app.models.base import BaseFastForgeDocument
    from app.models.event import Event
    from app.models.file import File
    from app.models.group import Group
    from app.models.group_membership import GroupMembership
    from app.models.period import Period
    from app.models.user import User

    # List all document models here
    # BaseFastForgeDocument is abstract-like but still a valid Document
    # Add concrete models as they are created:

    models: list = [
        BaseFastForgeDocument,
        User,
        Group,
        GroupMembership,
        File,
        Event,
        Period,
    ]

    return models


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    Manage application lifespan events.

    This context manager handles startup and shutdown logic:
    - Startup: Connect to MongoDB and initialize Beanie
    - Shutdown: Gracefully disconnect from MongoDB

    Parameters
    ----------
    app : FastAPI
        The FastAPI application instance.

    Yields
    ------
    None
        Control is yielded to the application.

    Examples
    --------
    >>> app = FastAPI(lifespan=lifespan)
    """
    # === STARTUP ===
    settings = get_settings()
    logger.info(
        "Starting kifekwa API",
        extra={
            "app_name": settings.APP_NAME,
            "app_title": app.title,
            "version": settings.API_VERSION,
            "environment": settings.ENVIRONMENT,
        },
    )

    # Connect to database
    try:
        document_models = get_document_models()
        await connect_to_database(document_models)
        logger.info("Database connection established")
    except Exception:
        logger.exception("Failed to connect to database during startup")
        raise

    # Connect to Redis
    try:
        await connect_to_redis()
        logger.info("Redis connection established")
    except Exception:
        logger.exception("Failed to connect to Redis during startup")
        # Redis is optional - log warning but don't fail startup
        logger.warning("Application starting without Redis (token blacklisting disabled)")

    # Application is now ready to serve requests
    yield

    # === SHUTDOWN ===
    logger.info("Shutting down kifekwa API")

    # Disconnect from Redis
    await disconnect_from_redis()
    logger.info("Redis connection closed")

    # Disconnect from database
    await disconnect_from_database()
    logger.info("Database connection closed")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.

    This factory function creates the FastAPI app with all
    necessary configurations, middleware, and routes.

    Returns
    -------
    FastAPI
        Configured FastAPI application instance.

    Examples
    --------
    >>> app = create_application()
    >>> # Run with: uvicorn app.main:app --reload
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.API_VERSION,
        description="Modular API framework with automatic CRUD generation via decorators",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.cors_methods_list,
        allow_headers=settings.cors_headers_list,
        expose_headers=settings.cors_expose_headers_list,
        max_age=settings.CORS_MAX_AGE,
    )

    # Configure JWT authentication middleware
    app.add_middleware(AuthenticationMiddleware, redis_manager=redis_manager)

    # Configure rate limiting
    if settings.ENABLE_RATE_LIMITING:
        limiter = get_limiter()
        app.state.limiter = limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

    # Mount static files BEFORE routes to avoid conflicts
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    # Register exception handlers
    _register_exception_handlers(app)

    # Register admin-specific exception handlers
    from app.api.routes.admin import register_admin_exception_handlers

    register_admin_exception_handlers(app)

    # Register routes
    _register_routes(app)

    return app


def _register_exception_handlers(app: FastAPI) -> None:
    """
    Register global exception handlers.

    Parameters
    ----------
    app : FastAPI
        The FastAPI application instance.
    """
    from fastapi import Request
    from fastapi.responses import JSONResponse

    from app.core.exceptions.auth import InvalidCredentialsException
    from app.core.exceptions.validation import ValidationException

    @app.exception_handler(ValidationException)
    async def validation_exception_handler(
        request: Request, exc: ValidationException
    ) -> JSONResponse:
        """
        Handle ValidationException by returning 400 Bad Request.

        Parameters
        ----------
        request : Request
            The incoming request.
        exc : ValidationException
            The validation exception raised.

        Returns
        -------
        JSONResponse
            400 response with error details.
        """
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": {
                    "field_name": exc.field_name,
                    "reason": exc.reason,
                    "details": exc.details if exc.details else {},
                    "path": str(request.url.path),
                }
            },
        )

    @app.exception_handler(InvalidCredentialsException)
    async def invalid_credentials_exception_handler(
        request: Request, exc: InvalidCredentialsException
    ) -> JSONResponse:
        """
        Handle InvalidCredentialsException by returning 401 Unauthorized.

        Parameters
        ----------
        request : Request
            The incoming request.
        exc : InvalidCredentialsException
            The invalid credentials exception raised.

        Returns
        -------
        JSONResponse
            401 response with error message.
        """
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.message, "path": str(request.url.path)},
        )


def _register_routes(app: FastAPI) -> None:
    """
    Register all application routes.

    Parameters
    ----------
    app : FastAPI
        The FastAPI application instance.
    """
    # Import the main API router
    from app.api.routes import api_router

    # Register all API routes under /api prefix
    app.include_router(api_router, prefix="/api")

    # Health check endpoints are registered directly

    @app.get(
        "/health",
        tags=["Health"],
        summary="Health check endpoint",
        response_model=dict,
    )
    async def health_check() -> JSONResponse:
        """
        Check the health status of the API and its dependencies.

        Returns
        -------
        JSONResponse
            Health status with database and Redis connection info.

        Examples
        --------
        >>> # GET /health
        >>> # Response: {"status": "healthy", "database": {...}, "redis": {...}}
        """
        db_health = await check_database_health()
        redis_health = await check_redis_health()

        # Determine overall health (MongoDB is critical, Redis is optional)
        is_healthy = db_health.get("status") == "healthy"

        response_data = {
            "status": "healthy" if is_healthy else "unhealthy",
            "service": get_settings().APP_NAME,
            "version": get_settings().API_VERSION,
            "environment": get_settings().ENVIRONMENT,
            "dependencies": {
                "mongodb": db_health,
                "redis": redis_health,
            },
        }

        status_code = status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE

        return JSONResponse(content=response_data, status_code=status_code)

    @app.get(
        "/ready",
        tags=["Health"],
        summary="Readiness check endpoint",
        response_model=dict,
    )
    async def readiness_check() -> JSONResponse:
        """
        Check if the API is ready to serve requests.

        This endpoint verifies all critical dependencies are available.
        MongoDB is required, Redis is optional.

        Returns
        -------
        JSONResponse
            Readiness status.
        """
        db_health = await check_database_health()
        redis_health = await check_redis_health()

        is_db_ready = db_health.get("connected", False)
        is_redis_ready = redis_health.get("connected", False)

        # Only MongoDB is critical for readiness
        is_ready = is_db_ready

        response_data = {
            "ready": is_ready,
            "checks": {
                "database": is_db_ready,
                "redis": is_redis_ready,
            },
        }

        status_code = status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE

        return JSONResponse(content=response_data, status_code=status_code)

    @app.get(
        "/",
        tags=["Root"],
        summary="API root endpoint",
    )
    async def root() -> dict[str, str]:
        """
        Root endpoint with API information.

        Returns
        -------
        dict[str, str]
            Basic API information.
        """
        settings = get_settings()
        return {
            "message": f"Welcome to {settings.APP_NAME}",
            "version": settings.API_VERSION,
            "docs": "/docs" if settings.DEBUG else "Disabled in production",
        }

# Create the application instance
app = create_application()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower(),
    )
