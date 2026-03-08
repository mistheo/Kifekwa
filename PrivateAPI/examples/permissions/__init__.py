"""
Permission checkers for kifekwa application.

This module contains custom permission checker functions registered via
the @permission_checker decorator. These functions are used with AuthLevel.CUSTOM
to implement complex authorization logic beyond the standard auth levels.

Usage:
    Import this module in your application startup to register all permission
    checkers:

    >>> from app.permissions import *  # Register all checkers

Available Permission Checkers:
    - team_member: Team-based project access
    - manager_or_owner: Hierarchical task management
    - active_member: Time-based membership validation
    - can_edit_document: State-based document editing
    - project_admin: Hierarchical project administration
    - published_or_owner: Publication-based visibility
"""

from examples.permissions.article import is_published_or_owner
from examples.permissions.document import can_edit_document, is_active_member
from examples.permissions.hierarchy import is_manager_or_owner, is_project_admin
from examples.permissions.hybrid_ownership import (
    is_user_or_group_admin,
    is_user_or_group_member,
    is_user_or_group_owner,
    is_user_owner_or_group_member,
)
from examples.permissions.team import is_team_member

__all__ = [
    "can_edit_document",
    "is_active_member",
    "is_manager_or_owner",
    "is_project_admin",
    "is_published_or_owner",
    "is_team_member",
    "is_user_or_group_admin",
    "is_user_or_group_member",
    "is_user_or_group_owner",
    "is_user_owner_or_group_member",
]
