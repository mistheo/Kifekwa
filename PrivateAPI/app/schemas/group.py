"""
Group schemas for kifekwa framework.

This module contains Pydantic schemas for group-related endpoints.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class GroupCreateRequest(BaseModel):
    """
    Request schema for creating a new group.

    Parameters
    ----------
    name : str
        Group name (3-100 characters, must be unique).
    slug : str, optional
        URL-friendly identifier (auto-generated from name if not provided).
    description : str, optional
        Group description (max 500 characters).
    avatar_url : str, optional
        URL to group avatar/logo.
    color : str, optional
        Group color in hex format (#RRGGBB).
    is_public : bool, optional
        Whether group is publicly visible (default: False).
    max_members : int, optional
        Maximum number of members (None = unlimited).
    allow_invitations : bool, optional
        Whether members can invite others (default: True).
    require_approval : bool, optional
        Whether join requests require approval (default: False).
    tags : list[str], optional
        Group tags for categorization.
    """

    name: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Group name (unique, 3-100 characters)",
        examples=["Developers Team", "Marketing Group"],
    )

    slug: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
        pattern=r"^[a-z0-9-]+$",
        description="URL-friendly identifier (auto-generated if not provided)",
        examples=["developers-team", "marketing-group"],
    )

    description: str | None = Field(
        default=None,
        max_length=500,
        description="Group description",
        examples=["A group for all developers in the company"],
    )

    avatar_url: str | None = Field(
        default=None,
        description="URL to group avatar/logo",
        examples=["https://example.com/avatars/group.png"],
    )

    color: str | None = Field(
        default=None,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Group color in hex format",
        examples=["#3B82F6", "#EF4444"],
    )

    is_public: bool = Field(
        default=False,
        description="Whether group is publicly visible",
    )

    max_members: int | None = Field(
        default=None,
        ge=2,
        description="Maximum number of members (None = unlimited)",
        examples=[50, 100],
    )

    allow_invitations: bool = Field(
        default=True,
        description="Whether members can invite others",
    )

    require_approval: bool = Field(
        default=False,
        description="Whether join requests require approval",
    )

    tags: list[str] | None = Field(
        default=None,
        description="Group tags for categorization",
        examples=[["engineering", "backend"], ["marketing", "social-media"]],
    )

    @field_validator("tags", mode="before")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        """Validate tags length and format."""
        if value is None:
            return value

        # Check each tag length
        for tag in value:
            if len(tag) > 50:  # noqa: PLR2004
                msg = f"Tag '{tag}' exceeds maximum length of 50 characters"
                raise ValueError(msg)

        return value


class GroupUpdateRequest(BaseModel):
    """
    Request schema for updating a group.

    All fields are optional - only provided fields will be updated.
    """

    name: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
        description="Group name",
    )

    slug: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
        pattern=r"^[a-z0-9-]+$",
        description="URL-friendly identifier",
    )

    description: str | None = Field(
        default=None,
        max_length=500,
        description="Group description",
    )

    avatar_url: str | None = Field(
        default=None,
        description="URL to group avatar/logo",
    )

    color: str | None = Field(
        default=None,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Group color in hex format",
    )

    is_public: bool | None = Field(
        default=None,
        description="Whether group is publicly visible",
    )

    max_members: int | None = Field(
        default=None,
        ge=2,
        description="Maximum number of members",
    )

    allow_invitations: bool | None = Field(
        default=None,
        description="Whether members can invite others",
    )

    require_approval: bool | None = Field(
        default=None,
        description="Whether join requests require approval",
    )

    tags: list[str] | None = Field(
        default=None,
        description="Group tags",
    )


class GroupResponse(BaseModel):
    """
    Response schema for group data.

    Parameters
    ----------
    id : str
        Group's public UUID.
    name : str
        Group name.
    slug : str
        URL-friendly identifier.
    description : str, optional
        Group description.
    avatar_url : str, optional
        Group avatar URL.
    color : str
        Group color.
    is_public : bool
        Public visibility.
    max_members : int, optional
        Maximum members.
    member_count : int
        Current member count.
    allow_invitations : bool
        Invitation permissions.
    require_approval : bool
        Approval requirement.
    tags : list[str]
        Group tags.
    created_at : datetime
        Creation timestamp.
    updated_at : datetime
        Last update timestamp.
    """

    id: str = Field(
        ...,
        description="Group's unique identifier (UUID)",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )

    name: str = Field(
        ...,
        description="Group name",
        examples=["Developers Team"],
    )

    slug: str = Field(
        ...,
        description="URL-friendly identifier",
        examples=["developers-team"],
    )

    description: str | None = Field(
        default=None,
        description="Group description",
    )

    avatar_url: str | None = Field(
        default=None,
        description="Group avatar URL",
    )

    color: str = Field(
        default="#3B82F6",
        description="Group color",
    )

    is_public: bool = Field(
        default=False,
        description="Public visibility",
    )

    max_members: int | None = Field(
        default=None,
        description="Maximum members",
    )

    member_count: int = Field(
        default=0,
        description="Current member count",
    )

    allow_invitations: bool = Field(
        default=True,
        description="Invitation permissions",
    )

    require_approval: bool = Field(
        default=False,
        description="Approval requirement",
    )

    tags: list[str] = Field(
        default_factory=list,
        description="Group tags",
    )

    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
    )

    updated_at: datetime = Field(
        ...,
        description="Last update timestamp",
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Developers Team",
                "slug": "developers-team",
                "description": "A group for all developers",
                "avatar_url": "https://example.com/avatar.png",
                "color": "#3B82F6",
                "is_public": False,
                "max_members": 50,
                "member_count": 12,
                "allow_invitations": True,
                "require_approval": False,
                "tags": ["engineering", "backend"],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            }
        },
    }


class GroupListResponse(BaseModel):
    """
    Response schema for paginated group list.

    Parameters
    ----------
    items : list[GroupResponse]
        List of groups.
    metadata : dict[str, Any]
        Pagination metadata (total, page, limit, pages).
    """

    items: list[GroupResponse] = Field(
        ...,
        description="List of groups",
    )

    metadata: dict[str, Any] = Field(
        ...,
        description="Pagination metadata",
        examples=[
            {
                "total": 100,
                "page": 1,
                "limit": 20,
                "pages": 5,
            }
        ],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Developers Team",
                        "slug": "developers-team",
                        "description": "A group for all developers",
                        "color": "#3B82F6",
                        "is_public": False,
                        "member_count": 12,
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                    }
                ],
                "metadata": {
                    "total": 100,
                    "page": 1,
                    "limit": 20,
                    "pages": 5,
                },
            }
        }
    }


class TransferOwnershipRequest(BaseModel):
    """
    Request schema for transferring group ownership.

    Parameters
    ----------
    new_owner_user_id : str
        MongoDB ObjectId of the user who will become the new owner.
        This user must be an active member of the group.
    new_role_for_previous_owner : str, optional
        Role to assign to the previous owner after transfer.
        Default is 'member'. Can be 'admin' or 'member'.
    """

    new_owner_user_id: str = Field(
        ...,
        description="MongoDB ObjectId of the new owner (must be an active member)",
        examples=["507f1f77bcf86cd799439011"],
    )

    new_role_for_previous_owner: str = Field(
        default="member",
        pattern=r"^(admin|member)$",
        description="Role for previous owner after transfer (admin or member)",
        examples=["admin", "member"],
    )


class TransferOwnershipResponse(BaseModel):
    """
    Response schema for ownership transfer.

    Parameters
    ----------
    group_id : str
        Group's public UUID.
    previous_owner_id : str
        MongoDB ObjectId of the previous owner.
    new_owner_id : str
        MongoDB ObjectId of the new owner.
    previous_owner_new_role : str
        New role assigned to previous owner.
    message : str
        Success message.
    """

    group_id: str = Field(
        ...,
        description="Group's public UUID",
    )

    previous_owner_id: str = Field(
        ...,
        description="Previous owner's user ID",
    )

    new_owner_id: str = Field(
        ...,
        description="New owner's user ID",
    )

    previous_owner_new_role: str = Field(
        ...,
        description="Role assigned to previous owner",
    )

    message: str = Field(
        default="Ownership transferred successfully",
        description="Success message",
    )
