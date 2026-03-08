"""
Groups API routes with custom business logic.

This module contains API endpoints for group management operations
including creating groups, listing groups, updating groups, and managing members.
"""

from __future__ import annotations

from uuid import UUID

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException, Query, status

from app.config.redis import get_redis
from app.core.context.user_context import get_current_user_from_context
from app.models.group import Group
from app.models.group_membership import GroupMembership, GroupRole, MembershipStatus
from app.schemas.group import (
    GroupCreateRequest,
    GroupListResponse,
    GroupResponse,
    GroupUpdateRequest,
    TransferOwnershipRequest,
    TransferOwnershipResponse,
)
from app.services.jwt import JWTService

# Create router with groups prefix
router = APIRouter(
    prefix="/api/groups",
    tags=["Groups"],
)


@router.post(
    "/",
    response_model=GroupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new group",
    description="Create a new group with the authenticated user as owner",
)
async def create_group(request: GroupCreateRequest) -> GroupResponse:
    """
    Create a new group.

    The authenticated user becomes the owner of the group automatically.
    Sets created_by and owner_id from current user context.

    Parameters
    ----------
    request : GroupCreateRequest
        Group creation request with name, description, etc.

    Returns
    -------
    GroupResponse
        The created group information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (400)
        If group name or slug already exists.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to create a group",
        )

    # Convert request to dict
    data = request.model_dump(exclude_unset=True)

    # Set ownership fields
    data["created_by"] = current_user.id
    data["owner_id"] = current_user.id

    # Create group document
    group = Group(**data)

    # Save to database
    await group.insert()

    return GroupResponse.model_validate(group)


@router.get(
    "/",
    response_model=GroupListResponse,
    summary="List groups",
    description="Get a paginated list of groups with optional filters",
)
async def list_groups(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    is_public: bool | None = Query(None, description="Filter by public/private status"),
) -> GroupListResponse:
    """
    List groups with pagination and optional filters.

    Parameters
    ----------
    page : int
        Page number (1-indexed).
    limit : int
        Number of items per page (max 100).
    is_public : bool | None
        Filter by public visibility (None = all groups).

    Returns
    -------
    GroupListResponse
        Paginated list of groups with metadata.
    """
    # Build query
    query = Group.find(Group.is_active == True)  # noqa: E712

    # Apply filters
    if is_public is not None:
        query = query.find(Group.is_public == is_public)

    # Calculate skip
    skip = (page - 1) * limit

    # Execute query with pagination
    groups = await query.skip(skip).limit(limit).to_list()

    # Count total
    total = await query.count()

    # Calculate total pages
    pages = (total + limit - 1) // limit

    return GroupListResponse(
        items=[GroupResponse.model_validate(g) for g in groups],
        metadata={
            "total": total,
            "page": page,
            "limit": limit,
            "pages": pages,
        },
    )


@router.get(
    "/{group_id}",
    response_model=GroupResponse,
    summary="Get group by ID",
    description="Retrieve a single group by its public ID",
)
async def get_group(group_id: str) -> GroupResponse:
    """
    Get a group by its public ID.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.

    Returns
    -------
    GroupResponse
        The group information.

    Raises
    ------
    HTTPException (404)
        If group not found or invalid UUID.
    """
    # Validate UUID
    try:
        public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group by public_id
    group = await Group.find_by_public_id(public_id)

    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    return GroupResponse.model_validate(group)


@router.put(
    "/{group_id}",
    response_model=GroupResponse,
    summary="Update group",
    description="Update a group by ID (owner or admin only)",
)
async def update_group(group_id: str, request: GroupUpdateRequest) -> GroupResponse:
    """
    Update a group.

    Only the group owner or admins can update the group.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    request : GroupUpdateRequest
        Update data.

    Returns
    -------
    GroupResponse
        The updated group information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user is not the owner or admin.
    HTTPException (404)
        If group not found.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUID
    try:
        public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group
    group = await Group.find_by_public_id(public_id)

    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Check permissions (owner or admin)
    is_owner = group.owner_id is not None and str(group.owner_id) == current_user.id
    is_admin = current_user.role in ("admin", "super_admin")

    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this group",
        )

    # Apply updates
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(group, field, value)

    # Save
    await group.save()

    return GroupResponse.model_validate(group)


@router.delete(
    "/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete group",
    description="Delete a group by ID (owner or admin only, uses soft delete)",
)
async def delete_group(group_id: str) -> None:
    """
    Delete a group (soft delete).

    Only the group owner or admins can delete the group.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user is not the owner or admin.
    HTTPException (404)
        If group not found.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUID
    try:
        public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group
    group = await Group.find_by_public_id(public_id)

    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Check permissions
    is_owner = group.owner_id is not None and str(group.owner_id) == current_user.id
    is_admin = current_user.role in ("admin", "super_admin")

    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this group",
        )

    # Soft delete
    deleted_by_id = PydanticObjectId(current_user.id)
    await group.soft_delete(deleted_by=deleted_by_id)


# ============================================================================
# MEMBER MANAGEMENT ENDPOINTS
# ============================================================================


@router.get(
    "/{group_id}/members",
    summary="List group members",
    description="Get all members of a group with their roles and status",
)
async def list_group_members(
    group_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    membership_status: MembershipStatus | None = Query(
        None, description="Filter by membership status", alias="status"
    ),
) -> dict:
    """
    List all members of a group.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    page : int
        Page number.
    limit : int
        Items per page.
    membership_status : MembershipStatus | None
        Filter by membership status.

    Returns
    -------
    dict
        Paginated list of members with metadata.

    Raises
    ------
    HTTPException (404)
        If group not found.
    """
    # Validate UUID
    try:
        public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group
    group = await Group.find_by_public_id(public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Build query
    query = GroupMembership.find(
        GroupMembership.group_id == group.id,
        GroupMembership.is_active == True,  # noqa: E712
    )

    # Apply status filter
    if membership_status is not None:
        query = query.find(GroupMembership.status == membership_status)

    # Calculate skip
    skip = (page - 1) * limit

    # Execute query
    memberships = await query.skip(skip).limit(limit).to_list()

    # Count total
    total = await query.count()
    pages = (total + limit - 1) // limit

    # Format response
    members = [
        {
            "id": str(m.public_id),
            "user_id": str(m.user_id),
            "role": m.role,
            "status": m.status,
            "joined_at": m.joined_at,
            "invited_by": str(m.invited_by) if m.invited_by else None,
            "can_invite": m.can_invite,
            "can_edit_resources": m.can_edit_resources,
            "can_manage_members": m.can_manage_members,
        }
        for m in memberships
    ]

    return {
        "items": members,
        "metadata": {
            "total": total,
            "page": page,
            "limit": limit,
            "pages": pages,
        },
    }


@router.post(
    "/{group_id}/members",
    status_code=status.HTTP_201_CREATED,
    summary="Invite member to group",
    description="Invite a user to join the group (requires admin or owner role)",
)
async def invite_member(
    group_id: str,
    user_id: str = Query(..., description="ID of user to invite"),
    role: GroupRole = Query(GroupRole.MEMBER, description="Role to assign"),
) -> dict:
    """
    Invite a user to join the group.

    Only group owners and admins can invite members.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    user_id : str
        MongoDB ObjectId of the user to invite.
    role : GroupRole
        Role to assign to the new member.

    Returns
    -------
    dict
        The created membership information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user doesn't have permission to invite.
    HTTPException (404)
        If group not found.
    HTTPException (400)
        If user is already a member.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate group UUID
    try:
        group_public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Check if current user has permission to invite
    current_user_id = PydanticObjectId(current_user.id)

    # Check if current user is member
    current_membership = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == current_user_id,
        GroupMembership.is_active == True,  # noqa: E712
        GroupMembership.status == MembershipStatus.ACTIVE,
    )

    # Verify permissions
    is_owner = group.owner_id is not None and str(group.owner_id) == current_user.id
    is_admin_role = current_membership and current_membership.role in (
        GroupRole.OWNER,
        GroupRole.ADMIN,
    )
    can_invite = current_membership and current_membership.can_invite is True

    if not (is_owner or is_admin_role or can_invite):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to invite members to this group",
        )

    # Check if user already exists
    invited_user_id = PydanticObjectId(user_id)
    existing = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == invited_user_id,
        GroupMembership.is_active == True,  # noqa: E712
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this group",
        )

    # Create membership
    membership = GroupMembership(
        user_id=invited_user_id,
        group_id=group.id,
        role=role,
        status=MembershipStatus.PENDING if group.require_approval else MembershipStatus.ACTIVE,
        invited_by=current_user_id,
        created_by=current_user_id,
        owner_id=current_user_id,
    )

    await membership.insert()

    # Generate invitation token for PENDING invitations
    invitation_token: str | None = None
    invitation_expires_at: int | None = None
    if membership.status == MembershipStatus.PENDING:
        redis_client = await get_redis()
        jwt_service = JWTService(redis_client=redis_client)

        invitation_token, invitation_expires_at = await jwt_service.create_invitation_token(
            membership_id=str(membership.public_id),
            group_id=str(group.id),
            invited_user_id=str(invited_user_id),
            inviter_id=str(current_user_id),
            expire_hours=72,  # 3 days
        )

        # Store token in membership
        membership.invitation_token = invitation_token
        await membership.save()

    # Update group member count if active
    if membership.status == MembershipStatus.ACTIVE:
        group.member_count += 1
        await group.save()

    response: dict[str, str | int | None] = {
        "id": str(membership.public_id),
        "user_id": str(membership.user_id),
        "group_id": str(membership.group_id),
        "role": membership.role,
        "status": membership.status,
        "joined_at": str(membership.joined_at) if membership.joined_at else None,
        "invited_by": str(membership.invited_by),
        "message": "Member invited successfully",
    }

    # Include invitation token in response for PENDING invitations
    if invitation_token:
        response["invitation_token"] = invitation_token
        response["invitation_expires_at"] = invitation_expires_at

    return response


@router.put(
    "/{group_id}/members/{member_id}",
    summary="Update member role",
    description="Update a member's role or permissions (requires admin or owner)",
)
async def update_member(
    group_id: str,
    member_id: str,
    role: GroupRole | None = Query(None, description="New role"),
    status_update: MembershipStatus | None = Query(None, description="New status", alias="status"),
) -> dict:
    """
    Update a member's role or status.

    Only group owners and admins can update members.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    member_id : str
        The public UUID of the membership.
    role : GroupRole | None
        New role to assign.
    status_update : MembershipStatus | None
        New status to assign.

    Returns
    -------
    dict
        Updated membership information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user doesn't have permission.
    HTTPException (404)
        If group or member not found.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUIDs
    try:
        group_public_id = UUID(group_id)
        member_public_id = UUID(member_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid ID format",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Find membership
    membership = await GroupMembership.find_by_public_id(member_public_id)
    if membership is None or membership.group_id != group.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found in this group",
        )

    # Check permissions
    current_user_id = PydanticObjectId(current_user.id)
    is_owner = group.owner_id is not None and str(group.owner_id) == current_user.id

    current_membership = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == current_user_id,
        GroupMembership.is_active == True,  # noqa: E712
        GroupMembership.status == MembershipStatus.ACTIVE,
    )

    is_admin = current_membership and current_membership.role in (
        GroupRole.OWNER,
        GroupRole.ADMIN,
    )

    if not (is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update members",
        )

    # Apply updates
    if role is not None:
        membership.role = role

    if status_update is not None:
        old_status = membership.status
        membership.status = status_update

        # Update group member count
        if old_status != MembershipStatus.ACTIVE and status_update == MembershipStatus.ACTIVE:
            group.member_count += 1
        elif old_status == MembershipStatus.ACTIVE and status_update != MembershipStatus.ACTIVE:
            group.member_count = max(0, group.member_count - 1)

    await membership.save()
    await group.save()

    return {
        "id": str(membership.public_id),
        "user_id": str(membership.user_id),
        "role": membership.role,
        "status": membership.status,
        "message": "Member updated successfully",
    }


@router.delete(
    "/{group_id}/members/{member_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove member from group",
    description="Remove a member from the group (requires admin or owner)",
)
async def remove_member(group_id: str, member_id: str) -> None:
    """
    Remove a member from the group.

    Only group owners and admins can remove members.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    member_id : str
        The public UUID of the membership.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user doesn't have permission.
    HTTPException (404)
        If group or member not found.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUIDs
    try:
        group_public_id = UUID(group_id)
        member_public_id = UUID(member_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid ID format",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Find membership
    membership = await GroupMembership.find_by_public_id(member_public_id)
    if membership is None or membership.group_id != group.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found in this group",
        )

    # Check permissions
    current_user_id = PydanticObjectId(current_user.id)
    is_owner = group.owner_id is not None and str(group.owner_id) == current_user.id
    is_self = str(membership.user_id) == current_user.id

    current_membership = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == current_user_id,
        GroupMembership.is_active == True,  # noqa: E712
        GroupMembership.status == MembershipStatus.ACTIVE,
    )

    is_admin = current_membership and current_membership.role in (
        GroupRole.OWNER,
        GroupRole.ADMIN,
    )

    # Allow self-removal or admin/owner removal
    if not (is_owner or is_admin or is_self):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to remove this member",
        )

    # Soft delete membership
    deleted_by_id = PydanticObjectId(current_user.id)
    await membership.soft_delete(deleted_by=deleted_by_id)

    # Update group member count
    if membership.status == MembershipStatus.ACTIVE:
        group.member_count = max(0, group.member_count - 1)
        await group.save()


# ============================================================================
# INVITATION WORKFLOW ENDPOINTS
# ============================================================================


@router.post(
    "/{group_id}/members/{member_id}/accept",
    summary="Accept group invitation",
    description="Accept a pending invitation to join a group with invitation token",
)
async def accept_invitation(
    group_id: str,
    member_id: str,
    token: str = Query(..., description="Invitation token from invitation email/notification"),
) -> dict:
    """
    Accept a pending group invitation.

    The user must be the invited user to accept their own invitation.
    A valid invitation token is required for security.
    This changes the membership status from PENDING to ACTIVE.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    member_id : str
        The public UUID of the membership/invitation.
    token : str
        JWT invitation token received when invitation was created.
        Token must be valid, not expired, and match the invitation.

    Returns
    -------
    dict
        Updated membership information.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated or token is invalid/expired.
    HTTPException (403)
        If user is not the invited member.
    HTTPException (404)
        If group or membership not found.
    HTTPException (400)
        If invitation is not in PENDING status or token is missing.

    Notes
    -----
    Security features:
    - Requires valid JWT token (cannot be forged)
    - Token must not be expired (default: 72 hours)
    - Token claims must match invitation (membership_id, group_id, user_id)
    - Only invited user can accept their invitation
    - Prevents replay attacks from other invitations
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUIDs
    try:
        group_public_id = UUID(group_id)
        member_public_id = UUID(member_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid ID format",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Find membership
    membership = await GroupMembership.find_by_public_id(member_public_id)
    if membership is None or membership.group_id != group.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found",
        )

    # Verify that current user is the invited user
    current_user_id = PydanticObjectId(current_user.id)
    if membership.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only accept your own invitations",
        )

    # Check if invitation is pending
    if membership.status != MembershipStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot accept invitation with status: {membership.status}",
        )

    # Verify invitation token
    try:
        redis_client = await get_redis()
        jwt_service = JWTService(redis_client=redis_client)

        await jwt_service.verify_invitation_token(
            token=token,
            membership_id=str(membership.public_id),
            group_id=str(group.id),
            invited_user_id=str(current_user_id),
        )
    except Exception as e:
        # Token verification failed (expired, invalid signature, mismatched claims, etc.)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired invitation token: {e!s}",
        ) from e

    # Check if group has reached max members
    if group.max_members is not None and group.member_count >= group.max_members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group has reached maximum member capacity",
        )

    # Accept invitation
    membership.status = MembershipStatus.ACTIVE
    membership.joined_at = None  # Will be set by hook
    membership.invitation_token = None  # Clear token after use
    await membership.save()

    # Update group member count
    group.member_count += 1
    await group.save()

    return {
        "id": str(membership.public_id),
        "user_id": str(membership.user_id),
        "group_id": str(membership.group_id),
        "role": membership.role,
        "status": membership.status,
        "joined_at": membership.joined_at,
        "message": "Invitation accepted successfully",
    }


@router.post(
    "/{group_id}/members/{member_id}/reject",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reject group invitation",
    description="Reject a pending invitation to join a group",
)
async def reject_invitation(group_id: str, member_id: str) -> None:
    """
    Reject a pending group invitation.

    The user must be the invited user to reject their own invitation.
    This soft-deletes the membership record.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    member_id : str
        The public UUID of the membership/invitation.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user is not the invited member.
    HTTPException (404)
        If group or membership not found.
    HTTPException (400)
        If invitation is not in PENDING status.
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Validate UUIDs
    try:
        group_public_id = UUID(group_id)
        member_public_id = UUID(member_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid ID format",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Find membership
    membership = await GroupMembership.find_by_public_id(member_public_id)
    if membership is None or membership.group_id != group.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invitation not found",
        )

    # Verify that current user is the invited user
    current_user_id = PydanticObjectId(current_user.id)
    if membership.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only reject your own invitations",
        )

    # Check if invitation is pending
    if membership.status != MembershipStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject invitation with status: {membership.status}",
        )

    # Reject invitation (soft delete)
    deleted_by_id = PydanticObjectId(current_user.id)
    await membership.soft_delete(deleted_by=deleted_by_id)


# ============================================================================
# JOIN WORKFLOW ENDPOINTS
# ============================================================================


@router.post(
    "/{group_id}/join",
    status_code=status.HTTP_201_CREATED,
    summary="Join a group",
    description=(
        "Request to join a group (immediate join " "or pending approval based on group settings)"
    ),
)
async def join_group(group_id: str) -> dict:
    """
    Request to join a group.

    The behavior depends on the group's settings:
    - If require_approval=False: User joins immediately with ACTIVE status
    - If require_approval=True: Join request created with PENDING status awaiting admin approval

    Only authenticated users can join groups.
    User cannot join if already a member or if group is at max capacity.

    Parameters
    ----------
    group_id : str
        The public UUID of the group to join.

    Returns
    -------
    dict
        Membership information including:
        - id: Membership public UUID
        - user_id: User's MongoDB ObjectId
        - group_id: Group's MongoDB ObjectId
        - role: Assigned role (default: MEMBER)
        - status: ACTIVE (immediate) or PENDING (requires approval)
        - joined_at: Timestamp if ACTIVE, None if PENDING
        - message: Status message

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (404)
        If group not found.
    HTTPException (400)
        If user is already a member or group is at max capacity.
    HTTPException (403)
        If group is private (not public).

    Examples
    --------
    Immediate join (require_approval=False):
    >>> POST /api/groups/550e8400-e29b-41d4-a716-446655440000/join
    {
        "id": "660e8400-e29b-41d4-a716-446655440001",
        "user_id": "507f1f77bcf86cd799439011",
        "group_id": "507f1f77bcf86cd799439012",
        "role": "member",
        "status": "active",
        "joined_at": "2024-01-15T10:30:00Z",
        "message": "Successfully joined the group"
    }

    Approval required (require_approval=True):
    >>> POST /api/groups/550e8400-e29b-41d4-a716-446655440000/join
    {
        "id": "660e8400-e29b-41d4-a716-446655440001",
        "user_id": "507f1f77bcf86cd799439011",
        "group_id": "507f1f77bcf86cd799439012",
        "role": "member",
        "status": "pending",
        "joined_at": null,
        "message": "Join request submitted and awaiting approval"
    }
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to join a group",
        )

    # Validate group UUID
    try:
        group_public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Check if group is public (only public groups allow self-join)
    if not group.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot join a private group. You must be invited by a member.",
        )

    # Check if user is already a member
    current_user_id = PydanticObjectId(current_user.id)
    existing = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == current_user_id,
        GroupMembership.is_active == True,  # noqa: E712
    )

    if existing:
        # Provide helpful message based on status
        if existing.status == MembershipStatus.ACTIVE:
            detail = "You are already a member of this group"
        elif existing.status == MembershipStatus.PENDING:
            detail = "You already have a pending join request for this group"
        else:
            detail = f"You already have a membership with status: {existing.status}"

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )

    # Check if group has reached max members
    if group.max_members is not None and group.member_count >= group.max_members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group has reached maximum member capacity",
        )

    # Determine membership status based on require_approval setting
    membership_status = (
        MembershipStatus.PENDING if group.require_approval else MembershipStatus.ACTIVE
    )

    # Create membership
    membership = GroupMembership(
        user_id=current_user_id,
        group_id=group.id,
        role=GroupRole.MEMBER,  # Default role for self-join
        status=membership_status,
        invited_by=None,  # Self-join, no inviter
        created_by=current_user_id,
        owner_id=current_user_id,
    )

    await membership.insert()

    # Update group member count only if immediately active
    if membership_status == MembershipStatus.ACTIVE:
        group.member_count += 1
        await group.save()

    # Prepare response
    response: dict[str, str | int | None] = {
        "id": str(membership.public_id),
        "user_id": str(membership.user_id),
        "group_id": str(membership.group_id),
        "role": membership.role,
        "status": membership.status,
        "joined_at": str(membership.joined_at) if membership.joined_at else None,
    }

    # Add appropriate message based on status
    if membership_status == MembershipStatus.ACTIVE:
        response["message"] = "Successfully joined the group"
    else:
        response["message"] = "Join request submitted and awaiting approval"

    return response


# ============================================================================
# OWNERSHIP TRANSFER ENDPOINTS
# ============================================================================


@router.post(
    "/{group_id}/transfer",
    status_code=status.HTTP_200_OK,
    summary="Transfer group ownership",
    description="Transfer ownership of a group to another member",
    response_model=TransferOwnershipResponse,
)
async def transfer_ownership(
    group_id: str, request: TransferOwnershipRequest
) -> TransferOwnershipResponse:
    """
    Transfer ownership of a group to another member.

    Only the current owner can transfer ownership. The new owner must be
    an existing member of the group. The current owner will be demoted to
    ADMIN role after the transfer.

    Parameters
    ----------
    group_id : str
        The public UUID of the group.
    request : TransferOwnershipRequest
        Transfer request with new_owner_user_id (MongoDB ObjectId).

    Returns
    -------
    TransferOwnershipResponse
        Transfer confirmation including group_id, previous/new owner IDs, and new role.

    Raises
    ------
    HTTPException (401)
        If user is not authenticated.
    HTTPException (403)
        If user is not the current owner of the group.
    HTTPException (404)
        If group or new owner not found.
    HTTPException (400)
        If new owner is not a member of the group or trying to transfer to self.

    Examples
    --------
    >>> POST /api/groups/550e8400-e29b-41d4-a716-446655440000/transfer
    >>> Body: {"new_owner_user_id": "507f1f77bcf86cd799439011"}
    {
        "message": "Ownership transferred successfully",
        "group_id": "550e8400-e29b-41d4-a716-446655440000",
        "previous_owner_id": "507f1f77bcf86cd799439010",
        "new_owner_id": "507f1f77bcf86cd799439011",
        "previous_owner_new_role": "admin"
    }
    """
    current_user = get_current_user_from_context()
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to transfer ownership",
        )

    # Validate group UUID
    try:
        group_public_id = UUID(group_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        ) from None

    # Validate new owner MongoDB ObjectId
    try:
        new_owner_object_id = PydanticObjectId(request.new_owner_user_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid user ID format: {request.new_owner_user_id}",
        ) from None

    # Find group
    group = await Group.find_by_public_id(group_public_id)
    if group is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Group with ID '{group_id}' not found",
        )

    # Check if current user is the owner
    current_user_id = PydanticObjectId(current_user.id)
    if group.owner_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the group owner can transfer ownership",
        )

    # Find new owner user
    from app.models.user import User

    new_owner_user = await User.find_one(User.id == new_owner_object_id)
    if new_owner_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{request.new_owner_user_id}' not found",
        )

    # Check if trying to transfer to self
    if new_owner_object_id == current_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot transfer ownership to yourself",
        )

    # Check if new owner is a member of the group
    new_owner_membership = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == new_owner_object_id,
        GroupMembership.is_active == True,  # noqa: E712
    )

    if new_owner_membership is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New owner must be an existing member of the group",
        )

    # Check if new owner membership is active
    if new_owner_membership.status != MembershipStatus.ACTIVE:
        detail = (
            "New owner membership must be ACTIVE," f" current status: {new_owner_membership.status}"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )

    # Find current owner's membership (if exists)
    current_owner_membership = await GroupMembership.find_one(
        GroupMembership.group_id == group.id,
        GroupMembership.user_id == current_user_id,
        GroupMembership.is_active == True,  # noqa: E712
    )

    # Convert role string to GroupRole enum (Pydantic already validated it's admin or member)
    new_role_for_previous = GroupRole(request.new_role_for_previous_owner)

    # Perform the ownership transfer
    # Update group owner_id
    group.owner_id = new_owner_object_id
    await group.save()

    # Update new owner's membership role to OWNER
    new_owner_membership.role = GroupRole.OWNER
    await new_owner_membership.save()

    # Update previous owner's membership role (if they have a membership)
    if current_owner_membership is not None:
        current_owner_membership.role = new_role_for_previous
        await current_owner_membership.save()
    else:
        # Create a membership for the previous owner if they don't have one
        previous_owner_membership = GroupMembership(
            user_id=current_user_id,
            group_id=group.id,
            role=new_role_for_previous,
            status=MembershipStatus.ACTIVE,
            invited_by=new_owner_object_id,
            created_by=current_user_id,
            owner_id=current_user_id,
        )
        await previous_owner_membership.insert()

    # Return response
    return TransferOwnershipResponse(
        group_id=str(group.public_id),
        previous_owner_id=str(current_user_id),
        new_owner_id=str(new_owner_object_id),
        previous_owner_new_role=new_role_for_previous.value,
        message="Ownership transferred successfully",
    )
