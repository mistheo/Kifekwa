"""Admin access control middleware."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from fastapi import HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.context.user_context import get_current_user_from_context
from app.models.user import UserRole

if TYPE_CHECKING:
    from collections.abc import Callable

    from starlette.requests import Request
    from starlette.responses import Response

logger = logging.getLogger(__name__)


class AdminAccessMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce admin access control and log admin actions.

    This middleware:
    1. Checks if the user has admin privileges for /admin/* routes
    2. Logs all admin actions with timestamps and user info
    3. Returns 403 Forbidden if non-admin tries to access admin routes

    Attributes
    ----------
    admin_path_prefix : str
        URL prefix for admin routes (default: "/admin")
    excluded_paths : set[str]
        Paths that don't require admin access
    """

    def __init__(
        self,
        app,  # noqa: ANN001
        admin_path_prefix: str = "/admin",
        excluded_paths: set[str] | None = None,
    ):
        """
        Initialize admin access middleware.

        Parameters
        ----------
        app
            The ASGI application.
        admin_path_prefix : str, optional
            URL prefix for admin routes, by default "/admin"
        excluded_paths : set[str] | None, optional
            Paths that don't require admin access, by default None
        """
        super().__init__(app)
        self.admin_path_prefix = admin_path_prefix
        self.excluded_paths = excluded_paths or {
            "/docs",
            "/redoc",
            "/openapi.json",
            "/health",
            "/ready",
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and enforce admin access control.

        Parameters
        ----------
        request : Request
            The incoming request.
        call_next : Callable
            The next middleware or route handler.

        Returns
        -------
        Response
            The response from the next handler.

        Raises
        ------
        HTTPException
            403 if user is not admin and tries to access admin routes.
        """
        # Check if this is an admin route
        path = request.url.path

        # Skip excluded paths
        if path in self.excluded_paths or not path.startswith(self.admin_path_prefix):
            return await call_next(request)

        # Get current user from context
        try:
            current_user = get_current_user_from_context()
        except Exception:
            # No user in context - let it through to auth middleware
            return await call_next(request)

        # Check if user has admin privileges
        if current_user is None:
            logger.warning(
                "Unauthorized admin access attempt",
                extra={"path": path, "method": request.method},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required for admin access",
            )

        # Check user role
        if current_user.role not in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
            logger.warning(
                "Forbidden admin access attempt",
                extra={
                    "user_id": current_user.id,
                    "user_email": current_user.email,
                    "user_role": current_user.role,
                    "path": path,
                    "method": request.method,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required",
            )

        # Log admin action
        self._log_admin_action(request, current_user.email, current_user.role)

        # Continue with request
        response = await call_next(request)

        # Log response status for write operations
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            logger.info(
                "Admin action completed",
                extra={
                    "user_email": current_user.email,
                    "path": path,
                    "method": request.method,
                    "status_code": response.status_code,
                },
            )

        return response

    def _log_admin_action(self, request: Request, user_email: str, user_role: str) -> None:
        """
        Log admin action with details.

        Parameters
        ----------
        request : Request
            The incoming request.
        user_email : str
            Email of the user performing the action.
        user_role : str
            Role of the user.
        """
        action_data = {
            "timestamp": datetime.now(UTC).isoformat(),
            "user_email": user_email,
            "user_role": user_role,
            "method": request.method,
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "client_host": request.client.host if request.client else None,
        }

        # Log at different levels based on method
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            logger.warning("Admin write action", extra=action_data)
        else:
            logger.info("Admin read action", extra=action_data)
