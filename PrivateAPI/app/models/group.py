"""
Group model for kifekwa framework.

This module contains the Group model for managing user groups, teams,
and collaborative spaces with configurable access control and membership.
"""

from __future__ import annotations

from re import match
from typing import Annotated, ClassVar

from pydantic import Field, field_validator, model_validator
from pymongo import ASCENDING, TEXT, IndexModel

from app.models.base import BaseFastForgeDocument as BFFDocument

MAX_TAG_LENGTH = 50


class Group(BFFDocument):
    """
    Group model for managing collaborative spaces and teams.

    Groups provide a way to organize users into teams, projects, or communities.
    They support public/private visibility, member limits, invitation controls,
    and approval workflows.

    Parameters
    ----------
    name : str
        Group name. Must be unique across all groups. 3-100 characters.
    slug : str
        URL-friendly identifier. Auto-generated from name if not provided.
        Must be unique, lowercase, alphanumeric with hyphens.
    description : str, optional
        Group description or purpose. Maximum 500 characters.
    avatar_url : str, optional
        URL to group avatar/logo image.
    color : str, optional
        Group color in hex format (#RRGGBB) for UI theming.
        Default is #3B82F6 (blue).
    is_public : bool, optional
        Whether group is publicly visible. Default is False (private).
    max_members : int, optional
        Maximum number of members allowed. None means unlimited.
    allow_invitations : bool, optional
        Whether members can invite others. Default is True.
    require_approval : bool, optional
        Whether join requests require owner/admin approval. Default is False.
    member_count : int, optional
        Current number of members. Auto-updated. Default is 0.
    resource_count : int, optional
        Number of resources/items in group. Auto-updated. Default is 0.
    tags : list[str], optional
        Tags for categorization and search. Default is empty list.
    settings : dict, optional
        Custom group settings as JSON. Default is empty dict.

    Attributes
    ----------
    _soft_delete_enabled : ClassVar[bool]
        Soft delete is enabled for groups. Deleted groups are deactivated.

    Examples
    --------
    Create a public group:

    >>> group = Group(
    ...     name="Python Developers",
    ...     description="Community for Python enthusiasts",
    ...     is_public=True,
    ...     max_members=100,
    ...     tags=["python", "programming", "community"],
    ...     created_by=user.id,
    ...     owner_id=user.id,
    ... )
    >>> await group.insert()
    >>> print(group.slug)  # "python-developers"

    Create a private team:

    >>> team = Group(
    ...     name="Engineering Team",
    ...     description="Internal engineering team",
    ...     is_public=False,
    ...     require_approval=True,
    ...     allow_invitations=True,
    ...     color="#10B981",
    ...     created_by=admin.id,
    ...     owner_id=admin.id,
    ... )
    >>> await team.insert()

    Notes
    -----
    - Name and slug have unique indexes
    - Full-text search enabled on name, description, and tags
    - Slug is auto-generated from name if not provided
    - Color must be valid hex format (#RRGGBB)
    - Groups are soft-deleted by default (is_active=False)
    """

    # ==========================================================================
    # CLASS CONFIGURATION
    # ==========================================================================

    _soft_delete_enabled: ClassVar[bool] = True
    """Soft delete enabled - groups are deactivated, not permanently removed."""

    # ==========================================================================
    # BASIC FIELDS
    # ==========================================================================

    name: Annotated[
        str,
        Field(
            min_length=3,
            max_length=100,
            description="Group name (unique)",
            examples=["Python Developers", "Engineering Team"],
        ),
    ]
    """
    Group name.

    Must be unique across all groups, 3-100 characters.
    Used for display and slug generation.
    """

    slug: Annotated[
        str,
        Field(
            min_length=3,
            max_length=100,
            description="URL-friendly identifier (unique, auto-generated from name)",
            examples=["python-developers", "engineering-team"],
        ),
    ] = ""
    """
    URL-friendly identifier.

    Auto-generated from name if not provided. Must be unique,
    lowercase, alphanumeric with hyphens only.
    """

    description: Annotated[
        str | None,
        Field(
            default=None,
            max_length=500,
            description="Group description or purpose",
            examples=["A community for Python enthusiasts to share knowledge"],
        ),
    ] = None
    """
    Group description or purpose.

    Optional text describing the group's focus or goals.
    Maximum 500 characters.
    """

    avatar_url: Annotated[
        str | None,
        Field(
            default=None,
            description="URL to group avatar/logo",
            examples=["https://example.com/avatars/group-123.png"],
        ),
    ] = None
    """
    URL to group avatar/logo image.

    Optional image URL for group visual identity.
    """

    color: Annotated[
        str,
        Field(
            default="#3B82F6",
            pattern=r"^#[0-9A-Fa-f]{6}$",
            description="Group color in hex format for UI theming",
            examples=["#3B82F6", "#10B981", "#F59E0B"],
        ),
    ] = "#3B82F6"
    """
    Group color in hex format.

    Used for UI theming and visual identity. Must be valid
    hex color (#RRGGBB). Default is blue (#3B82F6).
    """

    # ==========================================================================
    # CONFIGURATION FIELDS
    # ==========================================================================

    is_public: Annotated[
        bool,
        Field(
            default=False,
            description="Whether group is publicly visible",
        ),
    ] = False
    """
    Public visibility flag.

    True = group visible to all users, anyone can request to join.
    False = group private, only members and invitees can see it.
    """

    max_members: Annotated[
        int | None,
        Field(
            default=None,
            ge=1,
            description="Maximum number of members (None = unlimited)",
            examples=[50, 100, 1000],
        ),
    ] = None
    """
    Maximum member limit.

    Optional limit on group size. None means unlimited members.
    Must be >= 1 if set.
    """

    allow_invitations: Annotated[
        bool,
        Field(
            default=True,
            description="Whether members can invite others",
        ),
    ] = True
    """
    Member invitation permission.

    True = members can invite others to join.
    False = only owner/admins can invite.
    """

    require_approval: Annotated[
        bool,
        Field(
            default=False,
            description="Whether join requests require owner/admin approval",
        ),
    ] = False
    """
    Join approval requirement.

    True = join requests must be approved by owner/admin.
    False = users can join directly (if public) or via invitation.
    """

    # ==========================================================================
    # STATISTICS FIELDS
    # ==========================================================================

    member_count: Annotated[
        int,
        Field(
            default=0,
            ge=0,
            description="Current number of members (auto-updated)",
        ),
    ] = 0
    """
    Current member count.

    Automatically updated when members join/leave.
    Read-only in most contexts.
    """

    resource_count: Annotated[
        int,
        Field(
            default=0,
            ge=0,
            description="Number of resources/items in group (auto-updated)",
        ),
    ] = 0
    """
    Resource/item count.

    Automatically updated when resources are added/removed.
    Can represent projects, documents, or any group-owned items.
    """

    # ==========================================================================
    # METADATA FIELDS
    # ==========================================================================

    tags: Annotated[
        list[str],
        Field(
            default_factory=list,
            max_length=20,
            description="Tags for categorization and search",
            examples=[["python", "programming"], ["engineering", "team"]],
        ),
    ]
    """
    Categorization tags.

    List of tags for search and filtering. Maximum 20 tags.
    Full-text indexed for search.
    """

    settings: Annotated[
        dict,
        Field(
            default_factory=dict,
            description="Custom group settings as JSON",
            examples=[{"theme": "dark", "notifications": {"email": True}}],
        ),
    ]
    """
    Custom group settings.

    Flexible JSON storage for group-specific configuration.
    Can store theme preferences, notification settings, etc.
    """

    # ==========================================================================
    # VALIDATORS
    # ==========================================================================

    @model_validator(mode="after")
    def generate_slug_from_name(self) -> Group:
        """
        Auto-generate slug from name if not provided.

        Converts name to lowercase, replaces spaces with hyphens,
        removes special characters.

        Returns
        -------
        Group
            The validated group instance with slug generated if needed

        Raises
        ------
        ValueError
            If custom slug format is invalid (not lowercase alphanumeric with hyphens)

        Examples
        --------
        >>> # Slug auto-generated from name
        >>> group = Group(name="Python Developers")
        >>> print(group.slug)  # "python-developers"

        >>> # Custom slug provided
        >>> group = Group(name="Team", slug="my-custom-slug")
        >>> print(group.slug)  # "my-custom-slug"
        """
        # If slug provided and not empty, validate it
        if self.slug and self.slug.strip():
            slug = self.slug.strip().lower()
            # Validate format: lowercase alphanumeric with hyphens
            if not match(r"^[a-z0-9-]+$", slug):
                msg = "Slug must be lowercase alphanumeric with hyphens only"
                raise ValueError(msg)
            self.slug = slug
            return self

        # Auto-generate from name
        if self.name:
            # Convert to lowercase, replace spaces with hyphens
            slug = self.name.lower().strip()
            # Replace spaces and underscores with hyphens
            slug = slug.replace(" ", "-").replace("_", "-")
            # Remove special characters except hyphens
            slug = "".join(c for c in slug if c.isalnum() or c == "-")
            # Remove consecutive hyphens
            while "--" in slug:
                slug = slug.replace("--", "-")
            # Remove leading/trailing hyphens
            self.slug = slug.strip("-")
            return self

        # If no name available, raise error as slug cannot be generated
        msg = "Slug cannot be empty and name is required to auto-generate"
        raise ValueError(msg)

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: str) -> str:
        """
        Validate color is valid hex format.

        Parameters
        ----------
        v : str
            Color value to validate

        Returns
        -------
        str
            Validated color in uppercase hex format

        Raises
        ------
        ValueError
            If color is not valid hex format (#RRGGBB)

        Examples
        --------
        >>> group = Group(name="Team", color="#3B82F6")  # Valid
        >>> group = Group(name="Team", color="#xyz")  # ValueError
        """
        if not match(r"^#[0-9A-Fa-f]{6}$", v):
            msg = f"Color must be valid hex format (#RRGGBB), got: {v}"
            raise ValueError(msg)
        # Normalize to uppercase
        return v.upper()

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str]) -> list[str]:
        """
        Validate and normalize tags.

        Ensures tags are lowercase, non-empty, and removes duplicates.

        Parameters
        ----------
        v : list[str]
            List of tags

        Returns
        -------
        list[str]
            Validated and normalized tags

        Raises
        ------
        ValueError
            If any tag is empty or exceeds 50 characters

        Examples
        --------
        >>> group = Group(name="Team", tags=["Python", "PROGRAMMING"])
        >>> print(group.tags)  # ["python", "programming"]
        """
        if not v:
            return []

        normalized = []
        seen = set()

        for tag in v:
            # Strip whitespace
            clear_tag = tag.strip().lower()

            # Skip empty tags
            if not clear_tag:
                continue

            # Validate length
            if len(clear_tag) > MAX_TAG_LENGTH:
                msg = f"Tag exceeds {MAX_TAG_LENGTH} characters: {clear_tag}"
                raise ValueError(msg)

            # Remove duplicates
            if clear_tag not in seen:
                normalized.append(clear_tag)
                seen.add(clear_tag)

        return normalized

    # ==========================================================================
    # MONGODB SETTINGS
    # ==========================================================================

    class Settings:
        """MongoDB collection settings and indexes."""

        name = "groups"
        """Collection name in MongoDB."""

        indexes: ClassVar[list[IndexModel]] = [
            # Unique index on name
            IndexModel(
                [("name", ASCENDING)],
                unique=True,
                name="unique_name",
            ),
            # Unique index on slug
            IndexModel(
                [("slug", ASCENDING)],
                unique=True,
                name="unique_slug",
            ),
            # Index on is_public for filtering public groups
            IndexModel(
                [("is_public", ASCENDING)],
                name="idx_is_public",
            ),
            # Index on created_by for user's groups
            IndexModel(
                [("created_by", ASCENDING)],
                name="idx_created_by",
            ),
            # Composite index for public groups sorted by creation date
            IndexModel(
                [("is_public", ASCENDING), ("created_at", ASCENDING)],
                name="idx_public_created",
            ),
            # Full-text index for search on name, description, and tags
            IndexModel(
                [("name", TEXT), ("description", TEXT), ("tags", TEXT)],
                name="idx_fulltext_search",
            ),
        ]
