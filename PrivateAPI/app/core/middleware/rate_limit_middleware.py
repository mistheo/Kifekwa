"""
Rate limiting middleware using SlowAPI.

This middleware provides rate limiting capabilities for FastAPI endpoints
using the SlowAPI library (FastAPI wrapper for limits/slowapi).

Features:
- Per-endpoint rate limits
- Global default rate limits
- Custom rate limits for authentication endpoints
- Redis-backed storage for distributed rate limiting
- Automatic HTTP 429 responses when limits exceeded
- X-RateLimit-* headers in responses

Examples
--------
>>> from slowapi import Limiter
>>> from app.core.middleware.rate_limit_middleware import get_rate_limiter
>>>
>>> limiter = get_rate_limiter()
>>>
>>> @limiter.limit("5/minute")
>>> async def my_endpoint():
>>>     return {"message": "success"}
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config.settings import get_settings

if TYPE_CHECKING:
    from fastapi import Request


def get_rate_limit_key(request: Request) -> str:
    """
    Generate rate limit key based on remote address.

    For authenticated users, you can customize this to use user ID instead.

    Parameters
    ----------
    request : Request
        The incoming HTTP request.

    Returns
    -------
    str
        The key to use for rate limiting (IP address by default).

    Examples
    --------
    >>> def get_rate_limit_key(request: Request) -> str:
    ...     # Check if user is authenticated
    ...     user = getattr(request.state, "user", None)
    ...     if user:
    ...         return f"user:{user.id}"
    ...     return get_remote_address(request)
    """
    # Use remote IP address as key
    # Future enhancement: Use user ID for authenticated requests
    return get_remote_address(request)


def get_rate_limiter() -> Limiter:
    """
    Create and configure a SlowAPI Limiter instance.

    This function creates a singleton-like rate limiter that uses Redis
    for distributed rate limiting across multiple workers/instances.

    Returns
    -------
    Limiter
        Configured SlowAPI Limiter instance.

    Examples
    --------
    >>> limiter = get_rate_limiter()
    >>> @limiter.limit("10/minute")
    >>> async def my_endpoint():
    ...     return {"data": "limited"}
    """
    settings = get_settings()

    # Create limiter with Redis storage
    return Limiter(
        key_func=get_rate_limit_key,
        storage_uri=settings.redis_url_str,
        storage_options={"password": settings.REDIS_PASSWORD} if settings.REDIS_PASSWORD else {},
        default_limits=[settings.DEFAULT_RATE_LIMIT] if settings.ENABLE_RATE_LIMITING else [],
        enabled=settings.ENABLE_RATE_LIMITING,
        # Add headers to responses
        headers_enabled=True,
        # Swallow errors if Redis is unavailable (fail open)
        swallow_errors=True,
    )


# Global limiter instance
_limiter: Limiter | None = None


def get_limiter() -> Limiter:
    """
    Get or create the global rate limiter instance.

    This ensures we only create one limiter instance for the entire application.

    Returns
    -------
    Limiter
        The global rate limiter instance.
    """
    global _limiter  # noqa: PLW0603
    if _limiter is None:
        _limiter = get_rate_limiter()
    return _limiter
