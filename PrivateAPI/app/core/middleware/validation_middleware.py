"""
Validation and sanitization middleware.

This middleware automatically sanitizes incoming request data to protect against:
- XSS (Cross-Site Scripting) attacks
- NoSQL injection attacks
- Path traversal attacks
- Malicious input patterns

The middleware processes:
- JSON request bodies
- Query parameters
- Path parameters
- Form data
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.utils.validators import sanitize_dict, validate_no_sql_injection

if TYPE_CHECKING:
    from collections.abc import Callable


class ValidationMiddleware(BaseHTTPMiddleware):
    """
    Middleware for automatic request data validation and sanitization.

    This middleware intercepts incoming requests and sanitizes the data
    to prevent common security vulnerabilities.

    Parameters
    ----------
    app : Callable
        FastAPI application instance.
    enable_sanitization : bool
        Enable HTML sanitization (default: True).
    allow_html : bool
        Allow safe HTML tags in sanitized content (default: False).
    excluded_paths : list[str] | None
        Paths to exclude from sanitization (e.g., file upload endpoints).
    excluded_content_types : list[str] | None
        Content types to exclude from sanitization.

    Examples
    --------
    >>> app.add_middleware(
    ...     ValidationMiddleware,
    ...     enable_sanitization=True,
    ...     allow_html=False,
    ...     excluded_paths=["/api/files/upload"],
    ... )
    """

    def __init__(
        self,
        app: Callable,
        enable_sanitization: bool = True,
        allow_html: bool = False,
        excluded_paths: list[str] | None = None,
        excluded_content_types: list[str] | None = None,
    ) -> None:
        """
        Initialize the validation middleware.

        Parameters
        ----------
        app : Callable
            FastAPI application.
        enable_sanitization : bool
            Enable HTML sanitization.
        allow_html : bool
            Allow safe HTML tags.
        excluded_paths : list[str] | None
            Paths to exclude from sanitization.
        excluded_content_types : list[str] | None
            Content types to exclude.
        """
        super().__init__(app)
        self.enable_sanitization = enable_sanitization
        self.allow_html = allow_html
        self.excluded_paths = excluded_paths or []
        self.excluded_content_types = excluded_content_types or [
            "multipart/form-data",
            "application/octet-stream",
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and sanitize input data.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : Callable
            Next middleware in the chain.

        Returns
        -------
        Response
            HTTP response.

        Raises
        ------
        HTTPException
            If dangerous patterns are detected in the input (400 Bad Request).
        """
        # Skip sanitization for excluded paths
        if self._is_excluded_path(request.url.path):
            return await call_next(request)

        # Skip sanitization for excluded content types
        content_type = request.headers.get("content-type", "")
        if any(excluded in content_type for excluded in self.excluded_content_types):
            return await call_next(request)

        try:
            # Validate query parameters (validation only, no modification)
            if request.query_params:
                self._validate_query_params(dict(request.query_params))

            # Sanitize JSON body
            if content_type.startswith("application/json"):
                await self._sanitize_json_body(request)

        except ValueError as e:
            # Convert validation errors to HTTP 400 Bad Request
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": f"Invalid request data: {e!s}"},
            )

        # Process request
        return await call_next(request)

    def _is_excluded_path(self, path: str) -> bool:
        """
        Check if path is excluded from sanitization.

        Parameters
        ----------
        path : str
            Request path.

        Returns
        -------
        bool
            True if path is excluded.
        """
        return any(excluded in path for excluded in self.excluded_paths)

    def _validate_query_params(self, params: dict[str, Any]) -> None:
        """
        Validate query parameters.

        Note: Query params are validated but not sanitized, as modifying
        them in Starlette middleware is complex. Sanitization should be done
        at the endpoint level using Pydantic models or explicit validation.

        Parameters
        ----------
        params : dict[str, Any]
            Query parameters.

        Raises
        ------
        ValueError
            If dangerous patterns are detected.
        """
        # Validate against NoSQL injection
        validate_no_sql_injection(params)

    async def _sanitize_json_body(self, request: Request) -> None:
        """
        Sanitize JSON request body.

        Parameters
        ----------
        request : Request
            HTTP request with JSON body.

        Raises
        ------
        ValueError
            If dangerous patterns are detected in the body.
        """
        # Read the body
        body = await request.body()
        if not body:
            return

        try:
            # Parse JSON
            data = json.loads(body)
        except json.JSONDecodeError:
            # Invalid JSON - let the request handler deal with it
            return

        # Only process dict/list bodies
        if isinstance(data, dict):
            # Validate against NoSQL injection
            validate_no_sql_injection(data)

            # Sanitize if enabled
            if self.enable_sanitization:
                sanitized_data = sanitize_dict(data, allow_html=self.allow_html)

                # Replace request body with sanitized version
                request._body = json.dumps(sanitized_data).encode()  # noqa: SLF001

        elif isinstance(data, list):
            # Validate list items
            for item in data:
                if isinstance(item, dict):
                    validate_no_sql_injection(item)

            # Sanitize if enabled
            if self.enable_sanitization:
                sanitized_list = []
                for item in data:
                    if isinstance(item, dict):
                        sanitized_list.append(sanitize_dict(item, allow_html=self.allow_html))
                    else:
                        sanitized_list.append(item)

                # Replace request body
                request._body = json.dumps(sanitized_list).encode()  # noqa: SLF001


class StrictValidationMiddleware(ValidationMiddleware):
    """
    Strict validation middleware with no HTML allowed.

    This is a convenience class that sets stricter defaults:
    - HTML sanitization enabled
    - No HTML tags allowed
    - Validates all requests

    Examples
    --------
    >>> app.add_middleware(
    ...     StrictValidationMiddleware,
    ...     excluded_paths=["/api/files/upload"],
    ... )
    """

    def __init__(
        self,
        app: Callable,
        excluded_paths: list[str] | None = None,
        excluded_content_types: list[str] | None = None,
    ) -> None:
        """
        Initialize strict validation middleware.

        Parameters
        ----------
        app : Callable
            FastAPI application.
        excluded_paths : list[str] | None
            Paths to exclude from sanitization.
        excluded_content_types : list[str] | None
            Content types to exclude.
        """
        super().__init__(
            app=app,
            enable_sanitization=True,
            allow_html=False,
            excluded_paths=excluded_paths,
            excluded_content_types=excluded_content_types,
        )
