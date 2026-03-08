"""User context management using Python's contextvars.

This module provides thread-safe, request-scoped user context management
for kifekwa framework. It uses Python's contextvars to store the current
user information throughout the request lifecycle.
"""

from contextvars import ContextVar

from app.core.context.types import UserContext

# Thread-safe context variable for storing current user
_current_user: ContextVar[UserContext | None] = ContextVar("current_user", default=None)


def set_current_user(user: UserContext | None) -> None:
    """Set the current user in the request context.

    This function should be called by the authentication middleware to store
    the authenticated user for the current request. The user context will be
    automatically isolated per request/asyncio task.

    Parameters
    ----------
    user : Optional[UserContext]
        The authenticated user context, or None if no user is authenticated

    Examples
    --------
    >>> from kifekwa.core.context.types import UserContext, UserRole
    >>> user = UserContext(
    ...     id="507f1f77bcf86cd799439011",
    ...     email="user@example.com",
    ...     role=UserRole.USER,
    ...     username="john_doe",
    ... )
    >>> set_current_user(user)
    >>> current = get_current_user_from_context()
    >>> current.email
    'user@example.com'

    Notes
    -----
    This function uses Python's ContextVar which provides automatic isolation
    per asyncio task. Each request will have its own independent user context.

    Calling this function with None explicitly clears the current user context,
    which is useful for testing or cleanup operations.
    """
    _current_user.set(user)


def get_current_user_from_context() -> UserContext | None:
    """Retrieve the current user from the request context.

    This function returns the user that was previously set by the authentication
    middleware for the current request. If no user is authenticated or the
    middleware hasn't run yet, returns None.

    Returns
    -------
    Optional[UserContext]
        The current user context, or None if no user is authenticated

    Examples
    --------
    >>> # After authentication middleware has set the user
    >>> user = get_current_user_from_context()
    >>> if user:
    ...     print(f"Current user: {user.email}")
    ... else:
    ...     print("No authenticated user")
    Current user: user@example.com

    >>> # In a hook that needs to set owner_id
    >>> def before_insert_hook():
    ...     user = get_current_user_from_context()
    ...     if user:
    ...         return user.id  # Set as owner_id
    ...     return None

    Notes
    -----
    This function is safe to call from anywhere in the request lifecycle,
    including:
    - FastAPI route handlers
    - Beanie document hooks (before_event, after_event)
    - Service layer functions
    - Dependency injection functions

    The context is automatically cleaned up after each request completes.
    """
    return _current_user.get()


def clear_current_user() -> None:
    """Clear the current user from the request context.

    This is primarily useful for testing scenarios where you need to reset
    the user context between test cases.

    Examples
    --------
    >>> # In a test cleanup
    >>> def teardown():
    ...     clear_current_user()

    Notes
    -----
    In production, this is typically not needed as each request gets a fresh
    context automatically. The middleware will set or clear the user as needed.
    """
    _current_user.set(None)
