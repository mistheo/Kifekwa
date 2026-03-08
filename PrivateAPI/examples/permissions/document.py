"""Document-specific permission checkers with state and time-based logic."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("can_edit_document")
def can_edit_document(user: UserContext, resource: Any) -> bool:
    """
    Check if user can edit a document based on its state.

    Rules:
    - Admins can edit any document (except archived for safety)
    - No one can edit archived documents (except super admins)
    - No one can edit locked documents (except admins)
    - Owners can edit if document is not locked or archived
    - Collaborators can edit if document is in draft status and not locked

    Args:
        user: The authenticated user context
        resource: The document resource

    Returns:
        bool: True if user can edit the document

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.UPDATE: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="can_edit_document",
        ...         ),
        ...     }
        ... )
        >>> class Document(BaseFastForgeDocument):
        ...     title: str
        ...     content: str
        ...     status: str = "draft"  # draft, published, archived
        ...     is_locked: bool = False
        ...     collaborator_ids: list[str] = []

    Notes:
        - Archived documents are protected (only super admins can edit)
        - Locked documents require admin privileges
        - Collaborators can only edit drafts
        - Owner always has access unless document is locked/archived
    """
    from app.core.context.types import UserRole

    # Admins can edit non-archived documents (even if locked)
    # Note: Archived documents are protected for data integrity
    if user.role == UserRole.ADMIN:
        # Even admins shouldn't edit archived documents
        return not (hasattr(resource, "status") and resource.status == "archived")

    # No one (except admins) can edit archived documents
    if hasattr(resource, "status") and resource.status == "archived":
        return False

    # No one (except admins) can edit locked documents
    if hasattr(resource, "is_locked") and resource.is_locked:
        return False

    # Owner can edit if not locked or archived
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Collaborators can edit drafts (if not locked)
    if hasattr(resource, "status") and resource.status == "draft":
        if hasattr(resource, "collaborator_ids") and user.id in resource.collaborator_ids:
            return True

    # Deny access by default
    return False


@permission_checker("active_member")
def is_active_member(user: UserContext, resource: Any) -> bool:
    """
    Check if user is an active member with valid access period.

    Checks performed:
    1. Resource must be active (is_active = True)
    2. User must be in member_ids list
    3. Current time must be within access period (if defined)

    Args:
        user: The authenticated user context
        resource: The resource with membership information

    Returns:
        bool: True if user has active membership

    Examples:
        >>> from datetime import datetime, timezone, timedelta
        >>>
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.READ: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="active_member",
        ...         ),
        ...     }
        ... )
        >>> class Document(BaseFastForgeDocument):
        ...     title: str
        ...     is_active: bool = True
        ...     member_ids: list[str] = []
        ...     access_start: datetime | None = None
        ...     access_end: datetime | None = None

    Notes:
        - Inactive resources deny all access
        - Access period is optional (None means no time restriction)
        - Times are compared in UTC timezone
        - Past or future access periods are enforced strictly
    """
    from app.core.context.types import UserRole

    # Admins bypass all restrictions
    if user.role == UserRole.ADMIN:
        return True

    # Check if resource is active
    if hasattr(resource, "is_active") and not resource.is_active:
        return False

    # Check if user is a member
    if not (hasattr(resource, "member_ids") and user.id in resource.member_ids):
        return False

    # Check access period if defined
    if hasattr(resource, "access_start") and hasattr(resource, "access_end"):
        now = datetime.now(UTC)

        # Check if access hasn't started yet
        if resource.access_start:
            # Ensure access_start is timezone-aware
            access_start = resource.access_start
            if access_start.tzinfo is None:
                access_start = access_start.replace(tzinfo=UTC)

            if now < access_start:
                return False

        # Check if access has expired
        if resource.access_end:
            # Ensure access_end is timezone-aware
            access_end = resource.access_end
            if access_end.tzinfo is None:
                access_end = access_end.replace(tzinfo=UTC)

            if now > access_end:
                return False

    # Grant access if all checks pass
    return True
