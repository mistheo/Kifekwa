"""CSRF protection for admin forms."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from fastapi import HTTPException, status

if TYPE_CHECKING:
    from starlette.requests import Request

# In-memory token storage (use Redis in production)
_csrf_tokens: dict[str, tuple[str, datetime]] = {}

# Token expiration time (1 hour)
TOKEN_EXPIRATION = timedelta(hours=1)


def generate_csrf_token(session_id: str) -> str:
    """
    Generate a new CSRF token for a session.

    Parameters
    ----------
    session_id : str
        Session identifier (could be user ID or session token).

    Returns
    -------
    str
        Generated CSRF token.

    Examples
    --------
    >>> token = generate_csrf_token("user_123")
    >>> len(token) == 64
    True
    """
    # Generate secure random token
    token = secrets.token_urlsafe(48)

    # Store with expiration
    _csrf_tokens[session_id] = (token, datetime.now(UTC) + TOKEN_EXPIRATION)

    # Clean up expired tokens
    _cleanup_expired_tokens()

    return token


def validate_csrf_token(session_id: str, token: str) -> bool:
    """
    Validate a CSRF token for a session.

    Parameters
    ----------
    session_id : str
        Session identifier.
    token : str
        CSRF token to validate.

    Returns
    -------
    bool
        True if token is valid, False otherwise.

    Examples
    --------
    >>> session = "user_123"
    >>> token = generate_csrf_token(session)
    >>> validate_csrf_token(session, token)
    True
    >>> validate_csrf_token(session, "invalid")
    False
    """
    if session_id not in _csrf_tokens:
        return False

    stored_token, expiration = _csrf_tokens[session_id]

    # Check if token is expired
    if datetime.now(UTC) > expiration:
        del _csrf_tokens[session_id]
        return False

    # Validate token (constant-time comparison)
    return secrets.compare_digest(stored_token, token)


def require_csrf_token(request: Request, token: str | None = None) -> None:
    """
    Require and validate CSRF token for a request.

    Parameters
    ----------
    request : Request
        The incoming request.
    token : str | None, optional
        CSRF token from form or header, by default None.

    Raises
    ------
    HTTPException
        403 if CSRF token is missing or invalid.

    Examples
    --------
    >>> # In a route handler
    >>> @router.post("/admin/users")
    >>> async def create_user(request: Request, csrf_token: str = Form(...)):
    ...     require_csrf_token(request, csrf_token)
    ...     # Process form
    """
    # Get session ID from request (could use session cookie or user ID)
    session_id = _get_session_id(request)

    if not token:
        # Try to get from form data or header
        token = request.headers.get("X-CSRF-Token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing",
        )

    if not validate_csrf_token(session_id, token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token invalid or expired",
        )


def get_csrf_token(request: Request) -> str:
    """
    Get or generate CSRF token for a request.

    Parameters
    ----------
    request : Request
        The incoming request.

    Returns
    -------
    str
        CSRF token for the session.

    Examples
    --------
    >>> # In a template rendering route
    >>> @router.get("/admin/users/create")
    >>> async def show_create_form(request: Request):
    ...     csrf_token = get_csrf_token(request)
    ...     return templates.TemplateResponse(
    ...         "form.html", {"csrf_token": csrf_token}
    ...     )
    """
    session_id = _get_session_id(request)

    # Check if token exists and is valid
    if session_id in _csrf_tokens:
        stored_token, expiration = _csrf_tokens[session_id]
        if datetime.now(UTC) <= expiration:
            return stored_token

    # Generate new token
    return generate_csrf_token(session_id)


def _get_session_id(request: Request) -> str:
    """
    Get session ID from request.

    Parameters
    ----------
    request : Request
        The incoming request.

    Returns
    -------
    str
        Session identifier.
    """
    # Try to get from request state (set by auth middleware)
    if hasattr(request.state, "user_id"):
        return str(request.state.user_id)

    # Fallback to client IP + user agent (less secure)
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    return f"{client_ip}:{user_agent}"


def _cleanup_expired_tokens() -> None:
    """Remove expired CSRF tokens from storage."""
    now = datetime.now(UTC)
    expired_sessions = [
        session_id
        for session_id, (_, expiration) in _csrf_tokens.items()
        if now > expiration
    ]

    for session_id in expired_sessions:
        del _csrf_tokens[session_id]
