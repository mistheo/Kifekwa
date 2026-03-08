"""Admin UI routes for testing and development."""

from __future__ import annotations

import contextlib
import csv
import io
import logging
from datetime import UTC, datetime
from typing import Any

from beanie import Document, PydanticObjectId
from fastapi import APIRouter, Body, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context.types import UserContext
from app.core.registry import ModelRegistry
from app.core.security import verify_password
from app.models.user import User, UserRole
from app.schemas.admin import DashboardResponse
from app.services.admin_dashboard import AdminDashboardService
from app.services.admin_logs import AdminLogsService
from app.services.admin_stats import AdminStatsService
from app.services.jwt import JWTService


class BulkActionRequest(BaseModel):
    """Request model for bulk actions."""

    ids: list[str]


router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="app/templates")


def _pluralize_model_name(model_name: str) -> str:
    """
    Convert model name to plural lowercase format for URLs.

    Parameters
    ----------
    model_name : str
        The model name in singular form (e.g., 'User', 'Article').

    Returns
    -------
    str
        Pluralized lowercase name (e.g., 'users', 'articles').

    Examples
    --------
    >>> _pluralize_model_name("User")
    'users'
    >>> _pluralize_model_name("Article")
    'articles'
    """
    # Simple pluralization rules
    name_lower = model_name.lower()

    # Handle irregular plurals
    irregulars = {
        "person": "people",
        "child": "children",
        "tooth": "teeth",
        "foot": "feet",
        "mouse": "mice",
        "goose": "geese",
    }

    if name_lower in irregulars:
        return irregulars[name_lower]

    # Standard pluralization rules
    if name_lower.endswith(("s", "x", "z", "ch", "sh")):
        return name_lower + "es"
    if name_lower.endswith("y") and len(name_lower) > 1 and name_lower[-2] not in "aeiou":
        return name_lower[:-1] + "ies"
    if name_lower.endswith("f"):
        return name_lower[:-1] + "ves"
    if name_lower.endswith("fe"):
        return name_lower[:-2] + "ves"
    return name_lower + "s"


def _get_model_from_plural(plural_name: str) -> str | None:
    """
    Get the model name from plural lowercase format.

    This function searches the registry to find a model whose pluralized
    name matches the given plural_name.

    Parameters
    ----------
    plural_name : str
        The pluralized lowercase name (e.g., 'users', 'articles').

    Returns
    -------
    str | None
        The model name if found, None otherwise.

    Examples
    --------
    >>> _get_model_from_plural("users")
    'User'
    >>> _get_model_from_plural("articles")
    'Article'
    """
    registry = ModelRegistry()
    all_models = registry.get_all_models()

    for model_name in all_models:
        if _pluralize_model_name(model_name) == plural_name.lower():
            return model_name

    return None


def register_admin_exception_handlers(app: Any) -> None:
    """
    Register custom exception handlers for admin routes.

    This should be called in the main application setup.

    Parameters
    ----------
    app : FastAPI
        The FastAPI application instance.
    """

    @app.exception_handler(StarletteHTTPException)
    async def custom_http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> Response:
        """Handle HTTP exceptions with custom error pages for admin routes."""
        # Only apply custom error pages to /admin/* routes (except /admin/login and /admin/logout)
        if request.url.path.startswith("/admin") and request.url.path not in {
            "/admin/login",
            "/admin/logout",
        }:
            # Check if this is an HTML request
            accept = request.headers.get("accept", "")

            if "text/html" in accept or not accept:
                error_messages = {
                    400: {
                        "title": "Requête invalide",
                        "message": "Les données envoyées sont incorrectes ou incomplètes.",
                        "additional_info": "Vérifiez les informations saisies et réessayez.",
                    },
                    401: {
                        "title": "Non autorisé",
                        "message": "Vous devez vous connecter pour accéder à cette page.",
                        "home_url": "/admin/login",
                        "show_back_button": False,
                    },
                    403: {
                        "title": "Accès refusé",
                        "message": (
                            "Vous n'avez pas les permissions nécessaires "
                            "pour accéder à cette page."
                        ),
                        "additional_info": (
                            "Cette fonctionnalité est réservée aux administrateurs."
                        ),
                    },
                    404: {
                        "title": "Page non trouvée",
                        "message": "La page que vous recherchez n'existe pas ou a été déplacée.",
                        "additional_info": "Vérifiez l'URL ou retournez à l'accueil.",
                    },
                    422: {
                        "title": "Données invalides",
                        "message": "Les données soumises ne sont pas valides.",
                        "additional_info": "Veuillez corriger les erreurs et réessayer.",
                    },
                    500: {
                        "title": "Erreur interne",
                        "message": "Une erreur inattendue s'est produite.",
                        "additional_info": "Veuillez réessayer dans quelques instants.",
                    },
                    503: {
                        "title": "Service indisponible",
                        "message": "Le service est temporairement indisponible.",
                        "additional_info": (
                            "Nous effectuons une maintenance. " "Réessayez dans quelques minutes."
                        ),
                    },
                }

                error_info = error_messages.get(
                    exc.status_code,
                    {
                        "title": f"Erreur {exc.status_code}",
                        "message": exc.detail
                        if hasattr(exc, "detail")
                        else "Une erreur s'est produite.",
                    },
                )

                return render_admin_error(
                    request=request,
                    status_code=exc.status_code,
                    **error_info,
                )

        # For non-admin routes or API requests, return JSON
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail if hasattr(exc, "detail") else str(exc)},
        )

    @app.exception_handler(Exception)
    async def custom_general_exception_handler(request: Request, exc: Exception) -> Response:
        """Handle unexpected exceptions with custom error pages for admin routes."""
        logger = logging.getLogger(__name__)
        logger.exception("Unexpected error", exc_info=exc)

        # Only apply to /admin/* routes (except /admin/login and /admin/logout)
        if request.url.path.startswith("/admin") and request.url.path not in {
            "/admin/login",
            "/admin/logout",
        }:
            accept = request.headers.get("accept", "")

            if "text/html" in accept or not accept:
                return render_admin_error(
                    request=request,
                    status_code=500,
                    title="Erreur interne",
                    message="Une erreur inattendue s'est produite.",
                    additional_info="L'équipe technique a été informée du problème.",
                )

        # For non-admin routes or API requests
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )


def render_admin_error(
    request: Request,
    status_code: int,
    title: str,
    message: str,
    home_url: str = "/admin/dashboard",
    show_back_button: bool = True,
    additional_info: str | None = None,
) -> HTMLResponse:
    """
    Render admin error page.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    status_code : int
        HTTP status code (401, 403, 404, 500, etc.).
    title : str
        Error title.
    message : str
        Error message.
    home_url : str
        URL to redirect to home (default: /admin/dashboard).
    show_back_button : bool
        Whether to show back button (default: True).
    additional_info : str | None
        Additional information to display.

    Returns
    -------
    HTMLResponse
        Rendered error page.
    """
    # Define icons and colors for different error types
    error_config = {
        400: {
            "icon_bg_color": "bg-orange-100",
            "icon_color": "text-orange-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 '
                "2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 "
                '0L3.34 16c-.77 1.333.192 3 1.732 3z" />'
            ),
        },
        401: {
            "icon_bg_color": "bg-yellow-100",
            "icon_color": "text-yellow-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 '
                "00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 "
                '00-8 0v4h8z" />'
            ),
        },
        403: {
            "icon_bg_color": "bg-red-100",
            "icon_color": "text-red-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M18.364 18.364A9 9 0 005.636 '
                "5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 "
                '12.728L5.636 5.636" />'
            ),
        },
        404: {
            "icon_bg_color": "bg-blue-100",
            "icon_color": "text-blue-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 '
                '10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />'
            ),
        },
        422: {
            "icon_bg_color": "bg-purple-100",
            "icon_color": "text-purple-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 '
                "012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 "
                '2 0 01-2 2z" />'
            ),
        },
        500: {
            "icon_bg_color": "bg-red-100",
            "icon_color": "text-red-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 '
                "2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 "
                '0L3.34 16c-.77 1.333.192 3 1.732 3z" />'
            ),
        },
        503: {
            "icon_bg_color": "bg-gray-100",
            "icon_color": "text-gray-600",
            "icon_path": (
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 '
                "0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 "
                "1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 "
                "00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 "
                "00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 "
                "00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 "
                "00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 "
                "001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 "
                '2.572-1.065z" />'
                '<path stroke-linecap="round" stroke-linejoin="round" '
                'stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />'
            ),
        },
    }

    # Get config for status code or use default (500)
    config = error_config.get(status_code, error_config[500])

    return templates.TemplateResponse(
        "admin/error.html",
        {
            "request": request,
            "status_code": status_code,
            "title": title,
            "message": message,
            "home_url": home_url,
            "show_back_button": show_back_button,
            "additional_info": additional_info,
            **config,
        },
        status_code=status_code,
    )


async def verify_admin_auth(
    admin_access_token: str | None = Cookie(default=None),
) -> UserContext | None:
    """
    Verify admin authentication from cookie.

    Parameters
    ----------
    admin_access_token : str | None
        Admin access token from cookie.

    Returns
    -------
    UserContext | None
        Authenticated admin user context or None if not authenticated.
    """
    # Check if token exists
    if not admin_access_token:
        return None

    # Verify token
    jwt_service = JWTService()
    try:
        claims = await jwt_service.verify_token(admin_access_token)
    except Exception:
        # Token invalid or expired
        return None

    # Check if token is blacklisted
    if await jwt_service.is_blacklisted(admin_access_token):
        return None

    # Get user from database to verify they still exist and are active
    try:
        user = await User.get(claims["user_id"])
    except Exception:
        return None

    if not user or not user.is_active:
        return None

    # Verify user is admin or super admin
    if user.role not in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
        return None

    # Create UserContext
    return UserContext(
        id=str(user.id),
        email=user.email,
        role=user.role.value,
        username=user.username,
    )


@router.get("/login", response_class=HTMLResponse)
async def admin_login_page(
    request: Request,
    error: str | None = None,
) -> HTMLResponse:
    """
    Display admin login page.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    error : str | None
        Optional error message to display.

    Returns
    -------
    HTMLResponse
        Rendered login page.
    """
    return templates.TemplateResponse(
        "admin/login.html",
        {
            "request": request,
            "error": error,
        },
    )


@router.post("/login")
async def admin_login(
    request: Request,
) -> Any:
    """
    Handle admin login authentication.

    Only ADMIN and SUPER_ADMIN users can access the admin panel.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    username : str
        Username for authentication.
    password : str
        Password for authentication.

    Returns
    -------
    Any
        Redirect to dashboard on success, or login page with error.
    """
    from fastapi.responses import RedirectResponse

    # Get form data
    form_data = await request.form()
    username_raw = form_data.get("username", "")
    password_raw = form_data.get("password", "")

    # Ensure we have strings (not UploadFile)
    username = str(username_raw) if username_raw else ""
    password = str(password_raw) if password_raw else ""

    # Find user by username
    user = await User.find_by_username(username)

    # Check if user exists and password is correct
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            "admin/login.html",
            {
                "request": request,
                "error": "Nom d'utilisateur ou mot de passe incorrect",
                "username": username,
            },
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    # Check if user is admin or super admin
    if user.role not in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
        return templates.TemplateResponse(
            "admin/login.html",
            {
                "request": request,
                "error": "Accès refusé. Seuls les administrateurs peuvent se connecter.",
                "username": username,
            },
            status_code=status.HTTP_403_FORBIDDEN,
        )

    # Check if user is active
    if not user.is_active:
        return templates.TemplateResponse(
            "admin/login.html",
            {
                "request": request,
                "error": "Ce compte a été désactivé.",
                "username": username,
            },
            status_code=status.HTTP_403_FORBIDDEN,
        )

    # Update last login
    await user.update_last_login()

    # Create access token using JWT service
    jwt_service = JWTService()
    access_token, _ = await jwt_service.create_access_token(
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
        username=user.username,
    )

    # Redirect to dashboard with token in cookie
    response = RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="admin_access_token",
        value=access_token,
        httponly=True,
        max_age=1800,  # 30 minutes
        samesite="lax",
    )

    return response


@router.get("/logout")
async def admin_logout() -> Any:
    """
    Logout admin user.

    Returns
    -------
    Any
        Redirect to login page.
    """
    from fastapi.responses import RedirectResponse

    response = RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="admin_access_token")
    return response


@router.get("/", response_class=HTMLResponse)
async def admin_index(
    request: Request,
    admin_access_token: str | None = Cookie(default=None),
) -> Any:
    """
    Admin index route - redirects to dashboard or login.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    admin_access_token : str | None
        Admin access token from cookie.

    Returns
    -------
    Any
        Redirect to dashboard or login.
    """
    # If token exists and is valid, redirect to dashboard
    if admin_access_token:
        try:
            jwt_service = JWTService()
            await jwt_service.verify_token(admin_access_token)
            # Token is valid, redirect to dashboard
            return RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_302_FOUND)
        except Exception:  # nosec B110
            # Token invalid, redirect to login
            pass

    return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)


@router.get("/dashboard", response_model=None)
async def get_dashboard(
    request: Request,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> HTMLResponse | RedirectResponse:
    """
    Display admin dashboard with metrics and activity charts.

    This endpoint provides a comprehensive HTML dashboard with:
    - Summary cards showing overall statistics
    - Interactive Chart.js visualizations (activity trends, distribution)
    - Detailed metrics table for all registered models

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered dashboard page with charts and metrics.

    Examples
    --------
    GET /admin/dashboard

    Displays:
    - 4 summary cards (models, documents, weekly/monthly stats)
    - Line chart: 7-day activity trends per model
    - Doughnut chart: Document distribution across models
    - Table: Detailed metrics for each model
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    # Get dashboard data from service
    service = AdminDashboardService()
    dashboard_data = await service.get_dashboard_data()

    # Convert Pydantic models to JSON-serializable dicts for template
    # Use model_dump with mode='json' to handle datetime serialization
    return templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "current_user": current_user,
            "metrics": [m.model_dump(mode="json") for m in dashboard_data.metrics],
            "activity": [a.model_dump(mode="json") for a in dashboard_data.activity],
            "summary": dashboard_data.summary,
        },
    )


@router.get("/dashboard/api", response_model=DashboardResponse)
async def get_dashboard_api(
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> DashboardResponse:
    """
    Get dashboard data as JSON (API endpoint).

    This endpoint returns raw dashboard data in JSON format for API clients.
    For the HTML dashboard with charts, use GET /admin/dashboard instead.

    Parameters
    ----------
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    DashboardResponse
        Complete dashboard data with metrics, activity, and summary.

    Examples
    --------
    GET /admin/dashboard/api

    Response:
    {
        "metrics": [...],
        "activity": [...],
        "summary": {...}
    }
    """
    # Raise 401 if not authenticated (API endpoint)
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    service = AdminDashboardService()
    return await service.get_dashboard_data()


@router.get("/{model_name}/list", response_model=None)
async def admin_list_view(
    request: Request,
    model_name: str,
    page: int = 1,
    per_page: int = 20,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> HTMLResponse | RedirectResponse:
    """
    Display list view for a specific model with pagination and bulk actions.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    page : int, optional
        Page number, by default 1
    per_page : int, optional
        Items per page, by default 20
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered list view template.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration from registry
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Calculate pagination
    skip = (page - 1) * per_page

    # Fetch items with pagination
    items = await model_class.find({"is_active": True}).skip(skip).limit(per_page).to_list()  # type: ignore[attr-defined]
    total = await model_class.find({"is_active": True}).count()  # type: ignore[attr-defined]

    # Calculate total pages
    pages = (total + per_page - 1) // per_page

    # Generate columns from model fields
    columns = _generate_column_definitions(model_class)

    # Get model plural for URLs
    model_plural = _pluralize_model_name(actual_model_name)

    # Generate row actions
    actions = [
        {
            "label": "Voir",
            "url": f"/admin/{model_plural}/{{id}}",
            "color": "blue",
        },
        {
            "label": "Modifier",
            "url": f"/admin/{model_plural}/{{id}}/edit",
            "color": "green",
        },
        {
            "label": "Supprimer",
            "url": f"/admin/{model_plural}/{{id}}/delete",
            "color": "red",
            "confirm": "Êtes-vous sûr de vouloir supprimer cet élément ?",
        },
    ]

    # Get item IDs for bulk actions (use public_id)
    item_ids = [str(item.public_id) for item in items]  # type: ignore[attr-defined]

    return templates.TemplateResponse(
        "admin/list.html",
        {
            "request": request,
            "current_user": current_user,
            "model_name": actual_model_name,
            "model_plural": model_plural,
            "items": items,
            "columns": columns,
            "actions": actions,
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": pages,
            "item_ids": item_ids,
        },
    )


@router.get("/{model_name}/create", response_model=None)
async def admin_create_view(
    request: Request,
    model_name: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> HTMLResponse | RedirectResponse:
    """
    Display create form for a specific model.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered create form template.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration from registry
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Generate form fields from model schema
    fields = _generate_form_fields(model_class)

    # Get model plural for URLs
    model_plural = _pluralize_model_name(actual_model_name)

    return templates.TemplateResponse(
        "admin/form.html",
        {
            "request": request,
            "current_user": current_user,
            "model_name": actual_model_name,
            "model_plural": model_plural,
            "fields": fields,
            "action": f"/admin/{model_plural}/create",
            "method": "POST",
            "title": f"Créer {actual_model_name}",
            "submit_label": "Créer",
        },
    )


@router.post("/{model_name}/create")
async def admin_create_submit(
    request: Request,
    model_name: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> RedirectResponse:
    """
    Handle create form submission.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    RedirectResponse
        Redirect to list view after successful creation.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
    """
    # Raise 401 if not authenticated
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Get form data
    form_data = await request.form()
    raw_data = dict(form_data)

    # Convert form data to correct types
    data = _convert_form_data(raw_data, model_class)

    # Create new item
    item = model_class(**data)
    await item.insert()  # type: ignore[attr-defined]

    # Get model plural for redirect
    model_plural = _pluralize_model_name(actual_model_name)

    # Redirect to list view
    return RedirectResponse(
        url=f"/admin/{model_plural}/list",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/{model_name}/{item_id}", response_model=None)
async def admin_detail_view(
    request: Request,
    model_name: str,
    item_id: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> HTMLResponse | RedirectResponse:
    """
    Display detail view for a specific model item.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    item_id : str
        ID of the item to display (public_id or ObjectId).
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered detail view template.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        404 if item not found in database.
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration from registry
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Try to fetch item by public_id first, then by ObjectId
    item = await _fetch_item(model_class, actual_model_name, item_id)

    # Generate field definitions based on model schema
    fields = _generate_field_definitions(model_class)

    # Get model plural for URLs
    model_plural = _pluralize_model_name(actual_model_name)

    # Generate actions
    actions = [
        {
            "label": "Retour",
            "url": f"/admin/{model_plural}/list",
            "color": "gray",
            "icon": "back",
        },
        {
            "label": "Modifier",
            "url": f"/admin/{model_plural}/{item_id}/edit",
            "color": "blue",
            "icon": "edit",
        },
    ]

    # Pass both the original item (for datetime methods) and JSON version (for serialization)
    item_json = item.model_dump(mode="json") if hasattr(item, "model_dump") else item.dict()

    return templates.TemplateResponse(
        "admin/detail.html",
        {
            "request": request,
            "current_user": current_user,
            "model_name": actual_model_name,
            "model_plural": model_plural,
            "item": item,  # Original object for datetime methods
            "item_json": item_json,  # JSON-serializable version for tojson filter
            "fields": fields,
            "actions": actions,
        },
    )


@router.get("/{model_name}/{item_id}/edit", response_model=None)
async def admin_edit_view(
    request: Request,
    model_name: str,
    item_id: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> HTMLResponse | RedirectResponse:
    """
    Display edit form for a specific model item.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    item_id : str
        ID of the item to edit (public_id).
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    HTMLResponse
        Rendered edit form template.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        404 if item not found in database.
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration from registry
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Fetch the item
    item = await _fetch_item(model_class, actual_model_name, item_id)

    # Generate form fields from model schema with current values
    fields = _generate_form_fields(model_class, item)

    # Get model plural for URLs
    model_plural = _pluralize_model_name(actual_model_name)

    return templates.TemplateResponse(
        "admin/form.html",
        {
            "request": request,
            "current_user": current_user,
            "model_name": actual_model_name,
            "model_plural": model_plural,
            "fields": fields,
            "action": f"/admin/{model_plural}/{item_id}/edit",
            "method": "POST",
            "title": f"Modifier {actual_model_name}",
            "submit_label": "Enregistrer",
            "item": item,
        },
    )


@router.post("/{model_name}/{item_id}/edit")
async def admin_edit_submit(
    request: Request,
    model_name: str,
    item_id: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> RedirectResponse:
    """
    Handle edit form submission.

    Parameters
    ----------
    request : Request
        The FastAPI request object.
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    item_id : str
        ID of the item to edit (public_id).
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    RedirectResponse
        Redirect to detail view after successful update.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        404 if item not found in database.
    """
    # Raise 401 if not authenticated
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Fetch the item
    item = await _fetch_item(model_class, actual_model_name, item_id)

    # Get form data
    form_data = await request.form()
    raw_data = dict(form_data)

    # Convert form data to correct types
    data = _convert_form_data(raw_data, model_class)

    # Update item fields
    for key, value in data.items():
        if hasattr(item, key):
            setattr(item, key, value)

    # Save changes
    await item.save()  # type: ignore[attr-defined]

    # Get model plural for redirect
    model_plural = _pluralize_model_name(actual_model_name)

    # Redirect to detail view
    return RedirectResponse(
        url=f"/admin/{model_plural}/{item_id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/{model_name}/{item_id}/delete")
async def admin_delete_item(
    model_name: str,
    item_id: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> RedirectResponse:
    """
    Soft delete a specific item.

    Parameters
    ----------
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    item_id : str
        ID of the item to delete (public_id).
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    RedirectResponse
        Redirect to list view after successful deletion.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        404 if item not found in database.
    """
    # Raise 401 if not authenticated
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Fetch the item
    item = await _fetch_item(model_class, actual_model_name, item_id)

    # Soft delete (set is_active to False)
    item.is_active = False  # type: ignore[attr-defined]
    item.deleted_at = datetime.now(UTC)  # type: ignore[attr-defined]
    item.deleted_by = current_user.id  # type: ignore[attr-defined]
    await item.save()  # type: ignore[attr-defined]

    # Get model plural for redirect
    model_plural = _pluralize_model_name(actual_model_name)

    # Redirect to list view
    return RedirectResponse(
        url=f"/admin/{model_plural}/list",
        status_code=status.HTTP_303_SEE_OTHER,
    )


async def _fetch_item(model_class: type[Document], model_name: str, item_id: str) -> Document:
    """
    Fetch item by public_id or ObjectId.

    Parameters
    ----------
    model_class : type[Document]
        The model class (must be Beanie Document).
    model_name : str
        Name of the model for error messages.
    item_id : str
        ID to search for (public_id or ObjectId).

    Returns
    -------
    Document
        The found document.

    Raises
    ------
    HTTPException
        404 if item not found.
        500 if database error occurs.
    """
    try:
        # Try as public_id (UUID)
        item = await model_class.find_one({"public_id": item_id})  # type: ignore[attr-defined]

        # If not found, try as ObjectId
        if item is None:
            try:
                object_id = PydanticObjectId(item_id)
                item = await model_class.find_one({"_id": object_id})  # type: ignore[attr-defined]
            except Exception:
                # Invalid ObjectId format - continue to raise 404
                item = None

        if item is not None:
            return item

        msg = f"{model_name} with ID '{item_id}' not found"
        raise HTTPException(status_code=404, detail=msg)  # noqa: TRY301

    except HTTPException:
        raise
    except Exception as e:
        msg = f"Error fetching {model_name}: {e!s}"
        raise HTTPException(status_code=500, detail=msg) from e


def _generate_field_definitions(model_class: type[Document]) -> list[dict[str, Any]]:
    """
    Generate field definitions for the detail view based on model schema.

    Parameters
    ----------
    model_class : type[Document]
        The model class (must be Beanie Document).

    Returns
    -------
    list[dict[str, Any]]
        List of field definitions with key, label, and format.
    """
    fields = []

    # Get model fields from Pydantic schema
    if hasattr(model_class, "model_fields"):
        model_fields = model_class.model_fields
    else:
        # Fallback for older Pydantic versions
        model_fields = model_class.__fields__  # type: ignore[attr-defined]

    # Fields to exclude from main display (shown in metadata section)
    excluded_fields = {
        "id",
        "public_id",
        "created_at",
        "updated_at",
        "created_by",
        "owner_id",
        "is_active",
        "deleted_at",
        "deleted_by",
        "hashed_password",  # Never show password hash
        "revision_id",  # Internal field
    }

    for field_name, field_info in model_fields.items():
        if field_name in excluded_fields:
            continue

        # Generate label from field name (capitalize and replace underscores)
        label = field_name.replace("_", " ").title()

        # Determine format based on field type
        field_format = "text"  # default

        # Get field annotation
        field_type = str(field_info.annotation) if hasattr(field_info, "annotation") else ""

        if "email" in field_name.lower() or "EmailStr" in field_type:
            field_format = "email"
        elif "bool" in field_type.lower():
            field_format = "boolean"
        elif "datetime" in field_type.lower():
            field_format = "datetime"
        elif "date" in field_type.lower() and "datetime" not in field_type.lower():
            field_format = "date"
        elif "UUID" in field_type:
            field_format = "uuid"
        elif "PydanticObjectId" in field_type:
            field_format = "objectid"
        elif "role" in field_name.lower() or "status" in field_name.lower():
            field_format = "badge"

        fields.append(
            {
                "key": field_name,
                "label": label,
                "format": field_format,
            }
        )

    return fields


def _generate_column_definitions(model_class: type[Document]) -> list[dict[str, Any]]:
    """
    Generate column definitions for the list view table based on model schema.

    Parameters
    ----------
    model_class : type[Document]
        The model class (must be Beanie Document).

    Returns
    -------
    list[dict[str, Any]]
        List of column definitions with key, label, format, and sortable flag.
    """
    columns = []

    # Get model fields from Pydantic schema
    if hasattr(model_class, "model_fields"):
        model_fields = model_class.model_fields
    else:
        # Fallback for older Pydantic versions
        model_fields = model_class.__fields__  # type: ignore[attr-defined]

    # Fields to exclude from list view (too detailed or sensitive)
    excluded_fields = {
        "public_id",
        "created_by",
        "owner_id",
        "deleted_at",
        "deleted_by",
        "hashed_password",  # Never show password hash
        "revision_id",  # Internal field
        "updated_at",  # Less important in list view
    }

    # Fields with high priority to show first
    priority_fields = ["username", "email", "name", "title"]

    # Collect all columns
    all_columns = []

    for field_name, field_info in model_fields.items():
        if field_name in excluded_fields:
            continue

        # Generate label from field name (capitalize and replace underscores)
        label = field_name.replace("_", " ").title()

        # Determine format based on field type
        field_format = "text"  # default
        sortable = True  # Most fields are sortable

        # Get field annotation
        field_type = str(field_info.annotation) if hasattr(field_info, "annotation") else ""

        if "email" in field_name.lower() or "EmailStr" in field_type:
            field_format = "email"
        elif "bool" in field_type.lower():
            field_format = "boolean"
        elif "datetime" in field_type.lower() or (
            "date" in field_type.lower() and "datetime" not in field_type.lower()
        ):
            field_format = "date"
            sortable = True
        elif "role" in field_name.lower() or "status" in field_name.lower():
            field_format = "badge"

        priority = 0
        if field_name in priority_fields:
            priority = 1

        all_columns.append(
            {
                "key": field_name,
                "label": label,
                "format": field_format,
                "sortable": sortable,
                "priority": priority,
            }
        )

    # Sort by priority (high first), then alphabetically
    all_columns.sort(key=lambda x: (-x["priority"], x["label"]))

    # Limit to first 5-6 columns for better UX
    for col in all_columns[:6]:
        # Remove priority key before returning
        col.pop("priority", None)
        columns.append(col)

    return columns


def _convert_form_data(form_data: dict[str, Any], model_class: type[Document]) -> dict[str, Any]:
    """
    Convert form data to correct types based on model schema.

    Parameters
    ----------
    form_data : dict[str, Any]
        Raw form data from request.
    model_class : type[Document]
        The model class to convert data for.

    Returns
    -------
    dict[str, Any]
        Converted data with correct types.
    """
    from datetime import datetime

    converted_data = {}

    # Get model fields
    if hasattr(model_class, "model_fields"):
        model_fields = model_class.model_fields
    else:
        model_fields = model_class.__fields__  # type: ignore[attr-defined]

    for key, value in form_data.items():
        # Skip display fields (we only want the hidden fields for dates)
        if key.endswith("_display"):
            continue

        if key not in model_fields:
            continue

        field_info = model_fields[key]
        field_annotation = str(field_info.annotation) if hasattr(field_info, "annotation") else ""

        # Extract actual type from Annotated if present
        actual_type = field_annotation.lower()
        if "annotated[" in actual_type:
            start = actual_type.find("[") + 1
            end = actual_type.find(",")
            if end == -1:
                end = actual_type.find("]")
            actual_type = actual_type[start:end].strip()

        # Skip empty values for optional fields
        if not value or value == "":
            # Check if field is optional (has None in union)
            if "none" in field_annotation.lower() or "optional" in field_annotation.lower():
                converted_data[key] = None
                continue
            # For required fields, skip empty values (let Pydantic validation handle it)
            continue

        # Convert fields based on type
        if "bool" in actual_type:
            # Handle checkbox: "True"/"False" strings or missing key
            converted_data[key] = value == "True" if isinstance(value, str) else bool(value)
        elif "datetime" in field_annotation.lower():
            # Parse datetime from ISO format (YYYY-MM-DDTHH:MM or YYYY-MM-DDTHH:MM:SS)
            try:
                if isinstance(value, str):
                    # Handle both with and without seconds
                    if len(value) == 16:  # YYYY-MM-DDTHH:MM
                        value = value + ":00"
                    # Parse as UTC-aware datetime
                    dt = datetime.fromisoformat(value)
                    # Ensure timezone awareness
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=UTC)
                    converted_data[key] = dt
            except (ValueError, AttributeError):
                # Invalid datetime format, skip it
                continue
        elif "date" in field_annotation.lower() and "datetime" not in field_annotation.lower():
            # Parse date from ISO format (YYYY-MM-DD)
            try:
                if isinstance(value, str):
                    from datetime import date as date_type

                    converted_data[key] = date_type.fromisoformat(value)
            except (ValueError, AttributeError):
                # Invalid date format, skip it
                continue
        else:
            converted_data[key] = value

    return converted_data


def _generate_form_fields(
    model_class: type[Document], item: Document | None = None
) -> list[dict[str, Any]]:
    """
    Generate form field definitions based on model schema.

    Parameters
    ----------
    model_class : type[Document]
        The model class (must be Beanie Document).
    item : Document | None, optional
        Existing item to populate field values (for edit mode).

    Returns
    -------
    list[dict[str, Any]]
        List of form field definitions with key, label, type, value, and required flag.
    """
    fields = []

    # Get model fields from Pydantic schema
    if hasattr(model_class, "model_fields"):
        model_fields = model_class.model_fields
    else:
        # Fallback for older Pydantic versions
        model_fields = model_class.__fields__  # type: ignore[attr-defined]

    # Fields to exclude from forms (auto-generated or internal)
    excluded_fields = {
        "id",
        "public_id",
        "created_at",
        "updated_at",
        "created_by",
        "owner_id",
        "deleted_at",
        "deleted_by",
        "is_active",
        "revision_id",
    }

    for field_name, field_info in model_fields.items():
        if field_name in excluded_fields:
            continue

        # Generate label from field name (capitalize and replace underscores)
        label = field_name.replace("_", " ").title()

        # Get current value if item provided - convert None to empty string
        value = getattr(item, field_name, None) if item else None
        # Convert None to empty string to avoid "None" string in templates
        if value is None:
            value = ""

        # Determine field type and attributes
        field_type = "text"  # default
        required = field_info.is_required() if hasattr(field_info, "is_required") else True

        # Get field annotation to determine input type
        field_annotation = str(field_info.annotation) if hasattr(field_info, "annotation") else ""

        # Extract actual type from Annotated if present
        actual_type = field_annotation.lower()
        if "annotated[" in actual_type:
            # Extract the first type argument from Annotated[type, ...]
            # Example: "Annotated[bool, Field(...)]" -> "bool"
            start = actual_type.find("[") + 1
            end = actual_type.find(",")
            if end == -1:
                end = actual_type.find("]")
            actual_type = actual_type[start:end].strip()

        # Special handling - CHECK TYPE FIRST, then field names
        if field_name in {"hashed_password", "password"}:
            # Skip password field in edit mode (item exists)
            # Only show password in create mode
            if item is not None:
                continue
            field_type = "password"
            label = "Mot de passe"
        elif "bool" in actual_type:
            # Check boolean type BEFORE email field name check
            field_type = "checkbox"
            # For booleans, keep the actual boolean value (not empty string)
            value = bool(getattr(item, field_name, False)) if item else False
        elif "datetime" in field_annotation.lower():
            # Check datetime BEFORE email field name check (email_verified_at contains "email")
            field_type = "datetime-local"
            # Get original value (might be None)
            original_value = getattr(item, field_name, None) if item else None
            if original_value and hasattr(original_value, "strftime"):
                # Format datetime for HTML input
                value = original_value.strftime("%Y-%m-%dT%H:%M")
            else:
                value = ""
        elif "date" in field_annotation.lower() and "datetime" not in field_annotation.lower():
            # Check date BEFORE email field name check
            field_type = "date"
            # Get original value (might be None)
            original_value = getattr(item, field_name, None) if item else None
            if original_value and hasattr(original_value, "strftime"):
                value = original_value.strftime("%Y-%m-%d")
            else:
                value = ""
        elif "color" in field_name.lower() or (
            isinstance(value, str) and value and value.startswith("#")
        ):
            # Color picker for fields with color in name or hex color values
            field_type = "color"
            # Ensure value is a valid hex color
            if not value or not isinstance(value, str) or not value.startswith("#"):
                value = "#000000"
        elif "email" in field_name.lower() or "EmailStr" in field_annotation:
            # Check email AFTER datetime/date checks to avoid false positives
            field_type = "email"
        elif "int" in field_annotation.lower():
            field_type = "number"
        elif "UserRole" in field_annotation or "role" in field_name.lower():
            field_type = "select"
            # For UserRole enum
            original_value = getattr(item, field_name, None) if item else None
            if original_value and hasattr(original_value, "value"):
                value = original_value.value
            else:
                value = value if value else ""
        elif field_name == "username":
            label = "Nom d'utilisateur"

        fields.append(
            {
                "key": field_name,
                "label": label,
                "type": field_type,
                "value": value,
                "required": required,
            }
        )

    return fields


@router.post("/{model_name}/bulk-export")
async def bulk_export_csv(
    model_name: str,
    request_data: BulkActionRequest = Body(...),
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> StreamingResponse:
    """
    Export selected items to CSV.

    Parameters
    ----------
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    request_data : BulkActionRequest
        List of IDs to export.
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    StreamingResponse
        CSV file as streaming response.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        401 if not authenticated.
    """
    # Raise 401 if not authenticated
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Fetch items
    items = await _fetch_items_by_ids(model_class, request_data.ids)

    if not items:
        raise HTTPException(status_code=404, detail="No items found")

    # Generate CSV
    output = io.StringIO()
    field_defs = _generate_field_definitions(model_class)

    # Get all field keys including metadata
    all_fields = ["id", "public_id"] + [f["key"] for f in field_defs]
    all_fields += ["created_at", "updated_at", "is_active"]

    writer = csv.DictWriter(output, fieldnames=all_fields)
    writer.writeheader()

    for item in items:
        row = {}
        for field in all_fields:
            value = getattr(item, field, None)
            if value is not None:
                # Format datetime objects
                if hasattr(value, "isoformat"):
                    row[field] = value.isoformat()
                else:
                    row[field] = str(value)
            else:
                row[field] = ""
        writer.writerow(row)

    # Prepare response
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{model_name}_export.csv"'},
    )


@router.post("/{model_name}/bulk-delete")
async def bulk_delete(
    model_name: str,
    request_data: BulkActionRequest = Body(...),
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> dict[str, Any]:
    """
    Soft delete multiple items.

    Parameters
    ----------
    model_name : str
        Pluralized lowercase model name (e.g., 'users', 'articles').
    request_data : BulkActionRequest
        List of IDs to delete.
    current_user : UserContext | None
        Current authenticated user context.

    Returns
    -------
    dict[str, Any]
        Result with count of deleted items.

    Raises
    ------
    HTTPException
        404 if model not found in registry.
        401 if not authenticated.
    """
    # Raise 401 if not authenticated
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    # Convert plural name to actual model name
    actual_model_name = _get_model_from_plural(model_name)

    if not actual_model_name:
        raise HTTPException(
            status_code=404,
            detail=f"Model with plural name '{model_name}' not found in registry",
        )

    # Get model configuration
    registry = ModelRegistry()
    model_config = registry.get_model_config(actual_model_name)

    if not model_config:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{actual_model_name}' not found in registry",
        )

    model_class = model_config.model_class

    # Fetch items
    items = await _fetch_items_by_ids(model_class, request_data.ids)

    if not items:
        raise HTTPException(status_code=404, detail="No items found to delete")

    # Soft delete items (use safe_delete if available, otherwise update is_active)
    deleted_count = 0
    for item in items:
        if hasattr(item, "safe_delete"):
            # Use the safe_delete method from BaseFastForgeDocument
            await item.safe_delete()  # type: ignore[attr-defined]
        else:
            # Fallback to setting is_active = False
            item.is_active = False  # type: ignore[attr-defined]
            await item.save()  # type: ignore[attr-defined]
        deleted_count += 1

    return {"success": True, "deleted_count": deleted_count}


async def _fetch_items_by_ids(model_class: type[Document], ids: list[str]) -> list[Document]:
    """
    Fetch multiple items by their IDs.

    Parameters
    ----------
    model_class : type[Document]
        The model class.
    ids : list[str]
        List of IDs (public_id or ObjectId).

    Returns
    -------
    list[Document]
        List of found documents.
    """
    items: list[Document] = []

    for item_id in ids:
        try:
            # Try as public_id first
            item = await model_class.find_one({"public_id": item_id})  # type: ignore[attr-defined]

            # If not found, try as ObjectId
            if item is None:
                try:
                    object_id = PydanticObjectId(item_id)
                    item = await model_class.find_one({"_id": object_id})  # type: ignore[attr-defined]
                except Exception:  # nosec B112
                    continue

            if item is not None:
                items.append(item)
        except Exception:  # nosec B112
            # Skip invalid IDs
            continue

    return items


@router.get("/stats")
async def get_global_stats(
    request: Request,
    current_user: UserContext | None = Depends(verify_admin_auth),
    filter_type: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    year: int | None = None,
    month: int | None = None,
    quarter: int | None = None,
) -> Response:
    """
    Get global statistics across all models.

    This endpoint provides comprehensive statistics across all registered
    models including total counts, active/deleted documents, and time-based
    metrics.

    Parameters
    ----------
    request : Request
        The incoming request.
    current_user : UserContext | None
        Current authenticated admin user.
    filter_type : str | None
        Type of period filter ('all', 'custom', 'month', 'quarter', 'year').
    start_date : str | None
        Start date for custom range (YYYY-MM-DD).
    end_date : str | None
        End date for custom range (YYYY-MM-DD).
    year : int | None
        Year for month/quarter/year filters.
    month : int | None
        Month (1-12) for month filter.
    quarter : int | None
        Quarter (1-4) for quarter filter.

    Returns
    -------
    Response
        HTML page with global statistics.

    Raises
    ------
    HTTPException
        401 if not authenticated as admin.

    Examples
    --------
    GET /admin/stats
    GET /admin/stats?filter_type=month&year=2025&month=12
    GET /admin/stats?filter_type=custom&start_date=2025-01-01&end_date=2025-12-31

    Returns HTML page with:
    - Total models count
    - Total documents count
    - Active/deleted counts
    - Time-based metrics (today, week, month)
    - Models breakdown
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    service = AdminStatsService()
    stats = await service.get_global_stats()

    # Generate available years (current year and 4 previous years)
    from datetime import datetime

    current_year = datetime.now().year
    available_years = list(range(current_year, current_year - 5, -1))

    # Generate period label
    period_label = None
    if filter_type == "custom" and start_date and end_date:
        period_label = f"{start_date} - {end_date}"
    elif filter_type == "month" and year and month:
        months_fr = [
            "Janvier",
            "Février",
            "Mars",
            "Avril",
            "Mai",
            "Juin",
            "Juillet",
            "Août",
            "Septembre",
            "Octobre",
            "Novembre",
            "Décembre",
        ]
        period_label = f"{months_fr[month - 1]} {year}"
    elif filter_type == "quarter" and year and quarter:
        period_label = f"Q{quarter} {year}"
    elif filter_type == "year" and year:
        period_label = str(year)

    # Set default values for template
    if not year:
        year = current_year
    if not month:
        month = datetime.now().month

    return templates.TemplateResponse(
        "admin/stats_global.html",
        {
            "request": request,
            "stats": stats,
            "filter_type": filter_type or "all",
            "start_date": start_date,
            "end_date": end_date,
            "year": year,
            "month": month,
            "quarter": quarter,
            "available_years": available_years,
            "period_label": period_label,
        },
    )


@router.get("/stats/{model_name}")
async def get_model_stats(
    request: Request,
    model_name: str,
    current_user: UserContext | None = Depends(verify_admin_auth),
) -> Response:
    """
    Get detailed statistics for a specific model.

    This endpoint provides comprehensive statistics for a single model
    including counts, aggregations, growth rates, and field-specific data.

    Parameters
    ----------
    request : Request
        The incoming request.
    model_name : str
        Name of the model (e.g., 'User', 'Group').
    current_user : UserContext | None
        Current authenticated admin user.

    Returns
    -------
    Response
        HTML page with model statistics.

    Raises
    ------
    HTTPException
        401 if not authenticated.
        404 if model not found.

    Examples
    --------
    GET /admin/stats/User

    Returns HTML page with:
    - Total/active/deleted counts
    - Time-based metrics
    - Growth rates
    - Field aggregations (by role, status, etc.)
    - Last activity timestamps
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    service = AdminStatsService()

    try:
        stats = await service.get_model_stats(model_name)
        return templates.TemplateResponse(
            "admin/stats_model.html",
            {"request": request, "stats": stats},
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.get("/logs")
async def get_audit_logs(
    request: Request,
    current_user: UserContext | None = Depends(verify_admin_auth),
    model: str | None = None,
    user_id: str | None = None,
    action: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
) -> Response:
    """
    Get audit logs with optional filtering.

    This endpoint displays activity logs from all registered models,
    showing create, update, and delete operations with timestamps,
    users, and affected documents.

    Parameters
    ----------
    request : Request
        The incoming request.
    current_user : UserContext | None
        Current authenticated admin user.
    model : str | None
        Filter by specific model name.
    user_id : str | None
        Filter by user ID who performed actions.
    action : str | None
        Filter by action type (create, update, delete).
    start_date : str | None
        Filter logs after this date (YYYY-MM-DD).
    end_date : str | None
        Filter logs before this date (YYYY-MM-DD).
    page : int
        Page number for pagination.

    Returns
    -------
    Response
        HTML page with audit logs table.

    Raises
    ------
    HTTPException
        401 if not authenticated.

    Examples
    --------
    GET /admin/logs
    GET /admin/logs?action=create
    GET /admin/logs?model=User&start_date=2025-01-01
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    service = AdminLogsService()

    # Parse date strings to datetime
    from datetime import datetime

    start_dt = None
    end_dt = None
    if start_date:
        with contextlib.suppress(ValueError):
            start_dt = datetime.fromisoformat(start_date)
    if end_date:
        try:
            # Set to end of day
            end_dt = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59)
        except ValueError:
            pass

    # Get logs
    logs, total_count = await service.get_logs(
        model=model,
        user_id=user_id,
        action=action,
        start_date=start_dt,
        end_date=end_dt,
        page=page,
        page_size=50,
    )

    # Calculate pagination
    total_pages = (total_count + 49) // 50  # Ceiling division

    # Check if any filter is active
    filter_active = bool(model or user_id or action or start_date or end_date)

    # Build query string for pagination and export
    query_params = []
    if model:
        query_params.append(f"model={model}")
    if user_id:
        query_params.append(f"user_id={user_id}")
    if action:
        query_params.append(f"action={action}")
    if start_date:
        query_params.append(f"start_date={start_date}")
    if end_date:
        query_params.append(f"end_date={end_date}")
    query_string = "&".join(query_params) if query_params else None

    return templates.TemplateResponse(
        "admin/logs.html",
        {
            "request": request,
            "logs": logs,
            "total_logs": total_count,
            "page": page,
            "total_pages": total_pages,
            "available_models": service.get_available_models(),
            "model": model,
            "user_id": user_id,
            "action": action,
            "start_date": start_date,
            "end_date": end_date,
            "filter_active": filter_active,
            "query_string": query_string,
        },
    )


@router.get("/logs/export")
async def export_audit_logs(
    request: Request,
    current_user: UserContext | None = Depends(verify_admin_auth),
    format: str = "csv",
    model: str | None = None,
    user_id: str | None = None,
    action: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> Response:
    """
    Export audit logs in CSV or JSON format.

    This endpoint exports filtered audit logs for download.
    No pagination is applied - exports all matching logs.

    Parameters
    ----------
    request : Request
        The incoming request.
    current_user : UserContext | None
        Current authenticated admin user.
    format : str
        Export format: 'csv' or 'json'.
    model : str | None
        Filter by specific model name.
    user_id : str | None
        Filter by user ID who performed actions.
    action : str | None
        Filter by action type (create, update, delete).
    start_date : str | None
        Filter logs after this date (YYYY-MM-DD).
    end_date : str | None
        Filter logs before this date (YYYY-MM-DD).

    Returns
    -------
    Response
        StreamingResponse with file download.

    Raises
    ------
    HTTPException
        401 if not authenticated.
        400 if invalid format.

    Examples
    --------
    GET /admin/logs/export?format=csv
    GET /admin/logs/export?format=json&action=delete
    """
    # Redirect to login if not authenticated
    if not current_user:
        return RedirectResponse(url="/admin/login", status_code=status.HTTP_302_FOUND)

    if format not in {"csv", "json"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format must be 'csv' or 'json'",
        )

    service = AdminLogsService()

    # Parse date strings to datetime
    from datetime import datetime

    start_dt = None
    end_dt = None
    if start_date:
        with contextlib.suppress(ValueError):
            start_dt = datetime.fromisoformat(start_date)
    if end_date:
        with contextlib.suppress(ValueError):
            end_dt = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59)

    # Get all logs (no pagination for export)
    logs, _ = await service.get_logs(
        model=model,
        user_id=user_id,
        action=action,
        start_date=start_dt,
        end_date=end_dt,
        page=1,
        page_size=100000,  # Get all logs
    )

    if format == "csv":
        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow(["Timestamp", "Model", "Action", "User ID", "Document ID", "Details"])

        # Data
        for log in logs:
            writer.writerow(
                [
                    log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    log.model_name,
                    log.action,
                    log.user_id or "",
                    log.document_id,
                    log.details or "",
                ]
            )

        # Create response
        content = output.getvalue()
        output.close()

        return StreamingResponse(
            iter([content]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            },
        )
    # Generate JSON
    import json

    logs_data = [
        {
            "timestamp": log.timestamp.isoformat(),
            "model": log.model_name,
            "action": log.action,
            "user_id": log.user_id,
            "document_id": log.document_id,
            "details": log.details,
        }
        for log in logs
    ]

    content = json.dumps(logs_data, indent=2, ensure_ascii=False)

    return StreamingResponse(
        iter([content]),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        },
    )
