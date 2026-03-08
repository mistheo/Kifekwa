"""Admin routes for user management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.context.types import UserContext
from app.core.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/admin/users", tags=["admin", "users"])
templates = Jinja2Templates(directory="app/templates")


@router.get("", response_class=HTMLResponse)
async def list_users(
    request: Request,
    page: int = 1,
    per_page: int = 20,
    current_user: UserContext | None = Depends(get_current_user),
) -> HTMLResponse:
    """
    Display list of users with bulk actions.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    page : int, optional
        Page number, by default 1
    per_page : int, optional
        Items per page, by default 20
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered users list template.
    """
    # Calculate pagination
    skip = (page - 1) * per_page

    # Fetch users
    users = await User.find({"is_active": True}).skip(skip).limit(per_page).to_list()
    total = await User.find({"is_active": True}).count()

    # Calculate total pages
    pages = (total + per_page - 1) // per_page

    # Prepare columns for table
    columns = [
        {"key": "username", "label": "Nom d'utilisateur", "sortable": True},
        {"key": "email", "label": "Email", "sortable": True, "format": "email"},
        {"key": "role", "label": "Rôle", "format": "badge"},
        {
            "key": "email_verified",
            "label": "Email vérifié",
            "format": "boolean",
        },
        {"key": "created_at", "label": "Créé le", "sortable": True, "format": "date"},
    ]

    # Prepare actions for each row
    actions = [
        {
            "label": "Voir",
            "url": "/admin/User/{id}",
            "color": "blue",
        },
        {
            "label": "Modifier",
            "url": "/admin/users/{id}/edit",
            "color": "green",
        },
        {
            "label": "Supprimer",
            "url": "/admin/users/{id}/delete",
            "color": "red",
            "confirm": "Êtes-vous sûr de vouloir supprimer cet utilisateur ?",
        },
    ]

    # Get item IDs for bulk actions
    item_ids = [str(user.id) for user in users]

    return templates.TemplateResponse(
        "admin/list.html",
        {
            "request": request,
            "current_user": current_user,
            "model_name": "User",
            "items": users,
            "columns": columns,
            "actions": actions,
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": pages,
            "item_ids": item_ids,
        },
    )
