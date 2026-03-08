"""Fastapi dependencies for authentication and authorization.

This module provides FastAPI dependency functions for accessing the current
authenticated user and enforcing authentication requirements.
"""

from collections.abc import Callable
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, HTTPException, status

from app.core.context.types import UserContext, UserRole
from app.core.context.user_context import get_current_user_from_context
from app.core.decorators.permission import PermissionCheckerRegistry
from app.core.enums.auth import AuthLevel
from app.core.enums.auth import UserRole as AuthUserRole
from app.core.enums.group_auth import GroupAuthLevel


def get_current_user() -> UserContext | None:
    """Fastapi dependency to get the current authenticated user.

    This dependency retrieves the user context that was set by the
    AuthenticationMiddleware. It returns None if no user is authenticated,
    allowing endpoints to optionally use authentication.

    Returns
    -------
    Optional[UserContext]
        The current authenticated user, or None if not authenticated

    Examples
    --------
    >>> from fastapi import APIRouter, Depends
    >>> router = APIRouter()
    >>>
    >>> @router.get("/profile")
    >>> async def get_profile(user: UserContext | None = Depends(get_current_user)):
    ...     if user:
    ...         return {"email": user.email}
    ...     return {"message": "Not authenticated"}

    Notes
    -----
    This dependency does NOT enforce authentication. Use `get_required_user`
    if you want to require authentication and automatically return 401 for
    unauthenticated requests.

    The dependency extracts the user from the context variable that was set
    by the AuthenticationMiddleware during request processing.
    """
    return get_current_user_from_context()


def get_required_user(
    user: Annotated[UserContext | None, Depends(get_current_user)],
) -> UserContext:
    """Fastapi dependency to require an authenticated user.

    This dependency ensures that a user is authenticated. If no user is
    authenticated, it raises an HTTP 401 Unauthorized exception.

    Parameters
    ----------
    user : Optional[UserContext]
        The user from get_current_user dependency

    Returns
    -------
    UserContext
        The authenticated user (guaranteed to be non-None)

    Raises
    ------
    HTTPException
        401 Unauthorized if no user is authenticated

    Examples
    --------
    >>> from fastapi import APIRouter, Depends
    >>> router = APIRouter()
    >>>
    >>> @router.get("/protected")
    >>> async def protected_route(user: UserContext = Depends(get_required_user)):
    ...     return {"email": user.email, "role": user.role}

    Notes
    -----
    This is the recommended dependency for protected endpoints. It provides
    a clean way to enforce authentication at the route level while keeping
    the middleware non-blocking.

    The 401 response includes a standard authentication error message that
    can be customized by the client's error handling.
    """
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# Type alias for cleaner dependency injection
CurrentUser = Annotated[UserContext | None, Depends(get_current_user)]
RequiredUser = Annotated[UserContext, Depends(get_required_user)]


def get_required_admin(
    user: Annotated[UserContext, Depends(get_required_user)],
) -> UserContext:
    """Require an admin user via dependency injection.

    This dependency ensures that the authenticated user has admin privileges.
    If the user is not an admin, it raises an HTTP 403 Forbidden exception.

    Parameters
    ----------
    user : UserContext
        The authenticated user from get_required_user dependency

    Returns
    -------
    UserContext
        The authenticated admin user

    Raises
    ------
    HTTPException
        403 Forbidden if user is not an admin

    Examples
    --------
    >>> from fastapi import APIRouter, Depends
    >>> router = APIRouter()
    >>>
    >>> @router.post("/admin/users")
    >>> async def create_user(user: UserContext = Depends(get_required_admin)):
    ...     return {"message": "Admin action performed"}

    Notes
    -----
    Checks if user role is either ADMIN or SUPER_ADMIN from the auth enums.
    """
    # Check against both UserRole enums (context and auth)
    is_admin = user.role in {
        UserRole.ADMIN,
        UserRole.ADMIN.value,
        AuthUserRole.ADMIN.value,
        AuthUserRole.SUPER_ADMIN.value,
    }

    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user


def require_role(minimum_role: UserRole) -> Callable[[UserContext], UserContext]:
    """Create a dependency that requires a minimum role level.

    This factory function creates a FastAPI dependency that verifies if the
    authenticated user has at least the specified role level using hierarchical
    comparison.

    Parameters
    ----------
    minimum_role : UserRole
        The minimum role required to access the endpoint

    Returns
    -------
    Callable[[UserContext], UserContext]
        A FastAPI dependency function that verifies role requirements

    Raises
    ------
    HTTPException
        403 Forbidden if user's role is insufficient

    Examples
    --------
    >>> from fastapi import APIRouter, Depends
    >>> from app.core.context.types import UserRole
    >>> router = APIRouter()
    >>>
    >>> # Require at least USER role (authenticated)
    >>> @router.get("/dashboard")
    >>> async def dashboard(user: UserContext = Depends(require_role(UserRole.USER))):
    ...     return {"message": "Welcome to dashboard"}
    >>>
    >>> # Require at least ADMIN role
    >>> @router.post("/admin/settings")
    >>> async def update_settings(
    ...     user: UserContext = Depends(require_role(UserRole.ADMIN)),
    ... ):
    ...     return {"message": "Settings updated"}
    >>>
    >>> # Require SUPER_ADMIN role
    >>> @router.delete("/admin/system")
    >>> async def system_action(
    ...     user: UserContext = Depends(require_role(UserRole.SUPER_ADMIN)),
    ... ):
    ...     return {"message": "System action performed"}

    Notes
    -----
    The dependency uses hierarchical role comparison, so:
    - SUPER_ADMIN can access ADMIN, USER, and GUEST endpoints
    - ADMIN can access USER and GUEST endpoints
    - USER can access GUEST endpoints
    - GUEST can only access GUEST endpoints

    This is more flexible than `get_required_admin` which only checks for admin roles.
    """

    def role_dependency(
        user: Annotated[UserContext, Depends(get_required_user)],
    ) -> UserContext:
        """Verify user has required role level.

        Parameters
        ----------
        user : UserContext
            The authenticated user from get_required_user dependency

        Returns
        -------
        UserContext
            The authenticated user with sufficient role

        Raises
        ------
        HTTPException
            403 Forbidden if user's role is insufficient
        """
        # Use hierarchical comparison
        if not user.role.has_permission(minimum_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {minimum_role.value} or higher",
            )
        return user

    return role_dependency


def create_ownership_verifier(model_class: type) -> Callable[[str, UserContext], Any]:
    """Create an ownership verification dependency for a specific model.

    This factory function creates a FastAPI dependency that verifies if the
    current user owns the requested resource. It's used for endpoints that
    require OWNER auth level.

    Parameters
    ----------
    model_class : type
        The model class to verify ownership for

    Returns
    -------
    Callable
        A FastAPI dependency function that verifies ownership

    Examples
    --------
    >>> from app.models.user import User
    >>> verify_user_ownership = create_ownership_verifier(User)
    >>>
    >>> @router.put("/users/{user_id}")
    >>> async def update_user(
    ...     item: User = Depends(verify_user_ownership),
    ...     user: UserContext = Depends(get_required_user),
    ... ):
    ...     # item is guaranteed to be owned by user or user is admin
    ...     return item

    Notes
    -----
    The dependency will:
    1. Fetch the item by public_id
    2. Verify the current user is the owner OR an admin
    3. Raise 404 if item not found
    4. Raise 403 if user doesn't own the item and is not admin
    """

    async def verify_ownership(
        item_id: str,
        user: Annotated[UserContext, Depends(get_required_user)],
    ) -> Any:
        """Verify that the current user owns the requested resource.

        Parameters
        ----------
        item_id : str
            The public UUID of the item to verify
        user : UserContext
            The authenticated user

        Returns
        -------
        Any
            The requested item if ownership is verified

        Raises
        ------
        HTTPException
            404 if item not found, 403 if user doesn't own it
        """
        # Validate and convert to UUID
        try:
            public_id = UUID(item_id)
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            ) from None

        # Find item by public_id
        item = await model_class.find_by_public_id(public_id)  # type: ignore[attr-defined]

        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            )

        # Check if user is owner or admin
        is_owner = item.owner_id is not None and str(item.owner_id) == user.id
        is_admin = user.role in (
            AuthUserRole.ADMIN.value,
            AuthUserRole.SUPER_ADMIN.value,
        )

        if not (is_owner or is_admin):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You don't have permission to access this {model_class.__name__}",
            )

        return item

    return verify_ownership


def create_auth_dependency(
    auth_level: AuthLevel,
) -> Callable[..., UserContext | None]:
    """Create a FastAPI dependency based on the auth level.

    This factory function creates the appropriate dependency for different
    authentication levels. It's used by the route generator to inject the
    correct authentication requirement.

    Parameters
    ----------
    auth_level : AuthLevel
        The authentication level required

    Returns
    -------
    Callable
        A FastAPI dependency function

    Examples
    --------
    >>> from app.core.enums.auth import AuthLevel
    >>> public_dep = create_auth_dependency(AuthLevel.PUBLIC)
    >>> authenticated_dep = create_auth_dependency(AuthLevel.AUTHENTICATED)
    >>> admin_dep = create_auth_dependency(AuthLevel.ADMIN)

    Notes
    -----
    - PUBLIC: Returns get_current_user (optional)
    - AUTHENTICATED: Returns get_required_user
    - OWNER: Returns get_required_user (ownership checked separately)
    - ADMIN: Returns get_required_admin
    - CUSTOM: Returns get_required_user (custom logic checked separately)
    """
    if auth_level == AuthLevel.PUBLIC:
        return get_current_user
    if auth_level == AuthLevel.AUTHENTICATED:
        return get_required_user
    if auth_level == AuthLevel.OWNER:
        # Ownership verification is done separately in the endpoint
        return get_required_user
    if auth_level == AuthLevel.ADMIN:
        return get_required_admin
    if auth_level == AuthLevel.CUSTOM:
        # Custom permission logic is done separately in the endpoint
        return get_required_user
    # Default to authenticated
    return get_required_user


# Type aliases for admin
RequiredAdmin = Annotated[UserContext, Depends(get_required_admin)]


def create_custom_permission_verifier(
    model_class: type,
    permission_name: str,
) -> Callable[[str, UserContext], Any]:
    """Create a custom permission verification dependency.

    This factory function creates a FastAPI dependency that verifies custom
    permissions using registered permission checker functions. It's used for
    endpoints with AuthLevel.CUSTOM.

    Parameters
    ----------
    model_class : type
        The model class to verify permissions for
    permission_name : str
        Name of the registered permission checker function

    Returns
    -------
    Callable
        A FastAPI dependency function that verifies custom permissions

    Raises
    ------
    ValueError
        If the permission checker is not registered
    HTTPException
        403 if permission check fails
        404 if item not found

    Examples
    --------
    >>> from app.models.project import Project
    >>> verify_team_access = create_custom_permission_verifier(Project, "team_member")
    >>>
    >>> @router.put("/projects/{project_id}")
    >>> async def update_project(
    ...     item: Project = Depends(verify_team_access),
    ...     user: UserContext = Depends(get_required_user),
    ... ):
    ...     # item is guaranteed to pass the team_member permission check
    ...     return item

    Notes
    -----
    The dependency will:
    1. Fetch the item by public_id
    2. Retrieve the permission checker from registry
    3. Execute the checker with (user, resource)
    4. Raise 404 if item not found
    5. Raise 403 if permission check fails
    6. Return the item if permission granted
    """
    # Get the permission checker at factory time to fail fast if not registered
    registry = PermissionCheckerRegistry()
    checker = registry.get_checker(permission_name)

    if checker is None:
        msg = (
            f"Permission checker '{permission_name}' is not registered. "
            f"Use @permission_checker('{permission_name}') to register it."
        )
        raise ValueError(msg)

    async def verify_custom_permission(
        item_id: str,
        user: Annotated[UserContext, Depends(get_required_user)],
    ) -> Any:
        """Verify custom permission for the requested resource.

        Parameters
        ----------
        item_id : str
            The public UUID of the item to verify
        user : UserContext
            The authenticated user

        Returns
        -------
        Any
            The requested item if permission is granted

        Raises
        ------
        HTTPException
            404 if item not found
            403 if permission check fails
        """
        # Validate and convert to UUID
        try:
            public_id = UUID(item_id)
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            ) from None

        # Find item by public_id
        item = await model_class.find_by_public_id(public_id)  # type: ignore[attr-defined]

        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            )

        # Execute the custom permission checker
        try:
            has_permission = checker(user, item)
        except Exception as e:
            # Log the error but don't expose internals to user
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error checking permissions for {model_class.__name__}",
            ) from e

        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You don't have permission to access this {model_class.__name__}",
            )

        return item

    return verify_custom_permission


def create_group_access_verifier(
    model_class: type,
    auth_level: GroupAuthLevel,
) -> Callable[[str, UserContext], Any]:
    """Create a group access verification dependency.

    This factory function creates a FastAPI dependency that verifies group-based
    permissions. It checks if the user has the required role in the resource's group.

    Parameters
    ----------
    model_class : type
        The model class to verify group access for
    auth_level : GroupAuthLevel
        Required group authentication level (GROUP_MEMBER, GROUP_ADMIN, GROUP_OWNER)

    Returns
    -------
    Callable
        A FastAPI dependency function that verifies group access

    Raises
    ------
    HTTPException
        403 if user doesn't have required group access
        404 if item not found

    Examples
    --------
    >>> from app.models.project import Project
    >>> from app.core.enums.group_auth import GroupAuthLevel
    >>> verify_group_member = create_group_access_verifier(
    ...     Project, GroupAuthLevel.GROUP_MEMBER
    ... )
    >>>
    >>> @router.get("/projects/{project_id}")
    >>> async def get_project(
    ...     item: Project = Depends(verify_group_member),
    ...     user: UserContext = Depends(get_required_user),
    ... ):
    ...     # item is guaranteed to be accessible by group member
    ...     return item

    Notes
    -----
    The dependency will:
    1. Fetch the item by public_id
    2. Extract group_id from the resource
    3. Verify user's membership and role in the group
    4. Raise 404 if item not found
    5. Raise 403 if user doesn't have required group access
    6. Return the item if access granted

    The resource must have a group_id attribute.
    """
    # Import here to avoid circular dependency
    from app.services.group_auth import GroupAuthService

    async def verify_group_access(
        item_id: str,
        user: Annotated[UserContext, Depends(get_required_user)],
    ) -> Any:
        """Verify group access for the requested resource.

        Parameters
        ----------
        item_id : str
            The public UUID of the item to verify
        user : UserContext
            The authenticated user

        Returns
        -------
        Any
            The requested item if group access is granted

        Raises
        ------
        HTTPException
            404 if item not found
            403 if user doesn't have required group access
        """
        # Validate and convert to UUID
        try:
            public_id = UUID(item_id)
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            ) from None

        # Find item by public_id
        item = await model_class.find_by_public_id(public_id)  # type: ignore[attr-defined]

        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{model_class.__name__} with ID '{item_id}' not found",
            )

        # Verify the resource has a group_id attribute
        if not hasattr(item, "group_id"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"{model_class.__name__} does not support group-based access",
            )

        # Get group_id from resource
        group_id = item.group_id

        if group_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This {model_class.__name__} is not associated with a group",
            )

        # Verify group access using GroupAuthService
        try:
            has_access = await GroupAuthService.verify_resource_group_access(user, item, auth_level)
        except Exception as e:
            # Log the error but don't expose internals to user
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error checking group access for {model_class.__name__}",
            ) from e

        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You don't have the required group access to this {model_class.__name__}",
            )

        return item

    return verify_group_access
