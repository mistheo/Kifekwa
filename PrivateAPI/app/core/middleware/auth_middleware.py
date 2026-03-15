"""Authentication middleware for kifekwa framework.

This middleware extracts JWT tokens from requests, validates them, and
sets the current user context for the request lifecycle.
"""

import logging
from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.context.types import UserContext, UserRole
from app.core.context.user_context import set_current_user
from app.services.jwt import JWTService

logger = logging.getLogger(__name__)

AUTH_HEADER_PART_EXPECTED = 2


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Middleware to extract and validate JWT tokens and set user context.

    This middleware implements a global, non-blocking authentication approach:
    - Attempts to extract JWT token from Authorization header
    - If token is present and valid: sets current_user context
    - If token is absent or invalid: sets current_user to None
    - Protected endpoints should use get_current_user dependency to enforce auth

    Parameters
    ----------
    app : FastAPI
        The FastAPI application instance
    redis_manager : Optional[RedisManager], default=None
        Redis manager singleton for token blacklist checking. The manager's
        client will be accessed at request time (after lifespan startup).

    Examples
    --------
    >>> from fastapi import FastAPI
    >>> from app.config.redis import redis_manager
    >>> app = FastAPI()
    >>> app.add_middleware(AuthenticationMiddleware, redis_manager=redis_manager)

    Notes
    -----
    This middleware always sets the user context (even to None), ensuring
    consistent behavior. Route-level dependencies should enforce whether
    authentication is required.

    The middleware runs for ALL requests, but only enforces authentication
    when explicitly required by route dependencies.
    """

    def __init__(self, app: ASGIApp, redis_manager: Any = None):
        """Initialize the authentication middleware.

        Parameters
        ----------
        app : FastAPI
            FastAPI application instance
        redis_manager : Optional[RedisManager], default=None
            Redis manager singleton for token blacklist checking
        """
        super().__init__(app)
        self.redis_manager = redis_manager

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process each request to extract and validate authentication.

        Parameters
        ----------
        request : Request
            The incoming HTTP request
        call_next : Callable
            The next middleware or route handler in the chain

        Returns
        -------
        Response
            The HTTP response from downstream handlers

        Notes
        -----
        This method:
        1. Extracts the Authorization header
        2. Validates the JWT token if present
        3. Sets the user context (UserContext or None)
        4. Calls the next handler
        5. Ensures context is always set (never left uninitialized)
        """
        # Always clear context at start of request
        set_current_user(None)

        # Extract token from Authorization header
        token = self._extract_token(request)

        if token:
            # Validate token and set user context
            user_context = await self._validate_and_create_context(token)
            set_current_user(user_context)

            # Store in request.state for backward compatibility
            if user_context:
                request.state.user = user_context

        # Call next middleware/handler
        return await call_next(request)

    def _extract_token(self, request: Request) -> str | None:
        """Extract JWT token from Authorization header.

        Parameters
        ----------
        request : Request
            The HTTP request

        Returns
        -------
        Optional[str]
            The JWT token string, or None if not present or invalid format

        Examples
        --------
        >>> # Header: "Authorization: Bearer eyJhbGc..."
        >>> token = self._extract_token(request)
        >>> token
        'eyJhbGc...'

        Notes
        -----
        Expected header format: "Bearer <token>"
        Invalid formats or missing headers return None without raising errors.
        """
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != AUTH_HEADER_PART_EXPECTED or parts[0].lower() != "bearer":
            logger.warning("Invalid Authorization header format", extra={"header": auth_header})
            return None

        return parts[1]

    async def _validate_and_create_context(self, token: str) -> UserContext | None:
        """Validate JWT token and create UserContext.

        Parameters
        ----------
        token : str
            The JWT token to validate

        Returns
        -------
        Optional[UserContext]
            UserContext if token is valid, None otherwise

        Raises
        ------
        No exceptions are raised - invalid tokens result in None

        Notes
        -----
        This method swallows all token validation errors to maintain
        the non-blocking middleware behavior. Protected endpoints
        will fail later when they check for required authentication.

        JWTService is created per-request to get the current Redis client
        state (which is set after lifespan startup).
        """
        try:
            # Get Redis client from manager (will be set after lifespan startup)
            redis_client = self.redis_manager.client if self.redis_manager else None
            jwt_service = JWTService(redis_client=redis_client)

            # Validate token using JWT service
            claims = await jwt_service.verify_token(token)

            # Check if token is blacklisted
            if await jwt_service.is_blacklisted(token):
                logger.info("Blacklisted token attempted", extra={"user_id": claims.get("user_id")})
                return None

            # Create UserContext from token claims
            user_context = UserContext(
                id=claims["user_id"],
                email=claims.get("email", ""),
                role=UserRole(claims.get("role", "user")),
                username=claims.get("username"),
            )

            logger.debug(
                "User authenticated successfully",
                extra={
                    "user_id": user_context.id,
                    "email": user_context.email,
                    "role": user_context.role,
                },
            )

            return user_context

        except Exception as e:
            # Log but don't raise - let protected endpoints handle it
            logger.warning(
                "Token validation failed", extra={"error": str(e), "error_type": type(e).__name__}
            )
            return None
