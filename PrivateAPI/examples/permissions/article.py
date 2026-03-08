"""Article-specific permission checkers for publication workflow."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.core.decorators import permission_checker

if TYPE_CHECKING:
    from app.core.context.types import UserContext


@permission_checker("published_or_owner")
def is_published_or_owner(user: UserContext, resource: Any) -> bool:
    """
    Check if article is published (public) or user is the owner.

    Access rules:
    - Published articles are accessible to everyone
    - Owners can access their own articles regardless of publish status
    - Editors can access articles they can edit
    - Admins can access all articles

    Args:
        user: The authenticated user context (can be None for public access)
        resource: The article resource

    Returns:
        bool: True if article is published or user is owner/editor/admin

    Examples:
        >>> @crud_model(
        ...     endpoints={
        ...         CRUDOperation.READ: EndpointConfig(
        ...             auth_level=AuthLevel.CUSTOM,
        ...             custom_permission="published_or_owner",
        ...         ),
        ...     }
        ... )
        >>> class Article(BaseFastForgeDocument):
        ...     title: str
        ...     content: str
        ...     is_published: bool = False
        ...     status: str = "draft"  # draft, review, published
        ...     editor_ids: list[str] = []

    Notes:
        - Published articles (is_published=True) are public
        - Unpublished articles require ownership, editor, or admin access
        - This allows draft preview for owners and editors
        - Useful for blog/CMS systems with publish workflow
    """
    from app.core.context.types import UserRole

    # Admins can view all articles
    if hasattr(user, "role") and user.role == UserRole.ADMIN:
        return True

    # Public access if article is published
    if hasattr(resource, "is_published") and resource.is_published:
        return True

    # For unpublished articles, check if user is owner
    if hasattr(user, "id") and hasattr(resource, "owner_id"):
        if str(resource.owner_id) == user.id:
            return True

    # Check if user is an editor
    if hasattr(user, "id") and hasattr(resource, "editor_ids"):
        if user.id in resource.editor_ids:
            return True

    # Deny access by default (unpublished article, not owner/editor)
    return False


@permission_checker("can_publish")
def can_publish_article(user: UserContext, resource: Any) -> bool:
    """
    Check if user can publish/unpublish an article.

    Publishing permissions:
    - Admins can publish any article
    - Owners can publish their own articles
    - Editors (in editor_ids) can publish articles
    - Regular users cannot publish

    Args:
        user: The authenticated user context
        resource: The article resource

    Returns:
        bool: True if user can publish the article

    Examples:
        >>> # Custom endpoint for publishing
        >>> @router.post("/articles/{article_id}/publish")
        >>> async def publish_article(
        ...     article: Article = Depends(verify_can_publish),
        ...     user: UserContext = Depends(get_required_user),
        ... ):
        ...     article.is_published = True
        ...     article.published_at = datetime.now(timezone.utc)
        ...     await article.save()
        ...     return article

    Notes:
        - This is typically used for custom publish/unpublish endpoints
        - Separates publish permission from general edit permission
        - Allows editorial workflow with designated publishers
    """
    from app.core.context.types import UserRole

    # Admins can publish any article
    if user.role == UserRole.ADMIN:
        return True

    # Owners can publish their own articles
    if hasattr(resource, "owner_id") and str(resource.owner_id) == user.id:
        return True

    # Editors can publish articles
    if hasattr(resource, "editor_ids") and user.id in resource.editor_ids:
        return True

    # Deny access by default
    return False
