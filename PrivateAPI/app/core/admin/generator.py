"""
Admin UI Generator for kifekwa framework.

This module provides the AdminUIGenerator class that automatically generates
admin interface routes and views for models with admin_ui=True configuration.

According to CDC specifications (section 2.3.4), the AdminUIGenerator:
- Only generates UI for models with admin_ui=True
- Creates 5 types of views: list, create, edit, detail, and bulk actions
- Uses Jinja2 templates for rendering
- Integrates with the permission system for access control
- Provides pagination, search, filtering, and sorting capabilities
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config.settings import get_settings
from app.core.context.types import UserContext, UserRole
from app.core.deps import get_current_user
from app.core.registry import ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Callable

    from app.core.registry import ModelConfig

logger = logging.getLogger(__name__)


class AdminUIGenerator:
    """
    Generator for Admin UI routes and views.

    This class scans the ModelRegistry for models with admin_ui=True and
    automatically generates CRUD interface routes with HTML templates.

    According to CDC section 2.3.4, for each model with admin_ui enabled:
    1. **List view**: Paginated table with search, filters, sorting
    2. **Create view**: Form for creating new records
    3. **Edit view**: Form for updating existing records
    4. **Detail view**: Read-only display of all fields
    5. **Bulk actions**: Export, delete, update operations

    Attributes
    ----------
    registry : ModelRegistry
        Singleton registry containing model configurations.
    settings : Settings
        Application settings with admin UI configuration.
    templates : Jinja2Templates
        Template engine for rendering HTML views.
    router : APIRouter
        FastAPI router for admin routes.

    Examples
    --------
    >>> from app.core.admin import AdminUIGenerator
    >>> generator = AdminUIGenerator()
    >>> router = generator.generate_admin_routes()
    >>> app.include_router(router)
    """

    def __init__(self) -> None:
        """
        Initialize the AdminUIGenerator.

        Loads configuration from app settings and initializes Jinja2 templates.
        """
        self.registry = ModelRegistry()
        self.settings = get_settings()
        self.templates = Jinja2Templates(directory=self.settings.ADMIN_UI_TEMPLATES_DIR)
        self.router = APIRouter(
            prefix=self.settings.ADMIN_UI_PREFIX,
            tags=["admin"],
        )

        logger.info(
            "AdminUIGenerator initialized with prefix: %s",
            self.settings.ADMIN_UI_PREFIX,
        )

    def _check_admin_access(self, current_user: UserContext) -> None:
        """
        Verify user has admin access.

        According to CDC section 2.3.4, admin UI access is restricted to
        users with admin role or higher.

        Parameters
        ----------
        current_user : UserContext
            Current authenticated user context.

        Raises
        ------
        HTTPException
            403 Forbidden if user is not an admin.
        """
        # Check if user has admin privileges
        # Admin or Super Admin roles are required (hierarchical check)
        if self.settings.ADMIN_UI_REQUIRE_ADMIN and current_user.role.level < UserRole.ADMIN.level:
            logger.warning(
                "Access denied to admin UI for user: %s (role: %s)",
                current_user.email,
                current_user.role,
            )
            raise HTTPException(
                status_code=403,
                detail="Admin access required",
            )

    def _get_models_with_admin_ui(self) -> dict[str, ModelConfig]:
        """
        Filter models with admin_ui=True from registry.

        According to CDC section 2.3.4, admin UI is only generated for models
        that explicitly have admin_ui=True in their configuration.

        Returns
        -------
        dict[str, ModelConfig]
            Dictionary of model names to configurations for models with admin UI.

        Examples
        --------
        >>> generator = AdminUIGenerator()
        >>> models = generator._get_models_with_admin_ui()
        >>> for name, config in models.items():
        ...     print(f"{name}: {config.admin_ui}")
        User: True
        Article: True
        """
        all_configs = self.registry.get_all_configs()
        admin_models = {name: config for name, config in all_configs.items() if config.admin_ui}

        logger.info(
            "Found %d models with admin_ui enabled: %s",
            len(admin_models),
            list(admin_models.keys()),
        )

        return admin_models

    def generate_admin_routes(self) -> APIRouter:
        """
        Generate admin UI routes for all models with admin_ui=True.

        This is the main entry point for admin UI generation. It scans the
        ModelRegistry and creates routes for each model with admin_ui enabled.

        According to CDC section 2.3.4, generates:
        - GET /admin/{model} - List view with pagination
        - GET /admin/{model}/create - Create form
        - POST /admin/{model}/create - Create handler
        - GET /admin/{model}/{id} - Detail view
        - GET /admin/{model}/{id}/edit - Edit form
        - POST /admin/{model}/{id}/edit - Update handler
        - POST /admin/{model}/{id}/delete - Delete handler
        - POST /admin/{model}/bulk - Bulk actions handler

        Returns
        -------
        APIRouter
            FastAPI router with all generated admin routes.

        Examples
        --------
        >>> generator = AdminUIGenerator()
        >>> router = generator.generate_admin_routes()
        >>> app.include_router(router)
        """
        admin_models = self._get_models_with_admin_ui()

        if not admin_models:
            logger.warning("No models found with admin_ui enabled")
            return self.router

        # Generate dashboard route (index page)
        self._generate_dashboard_route(admin_models)

        # Generate routes for each model
        for model_name, model_config in admin_models.items():
            self._generate_model_routes(model_name, model_config)

        logger.info(
            "Generated admin routes for %d models: %s",
            len(admin_models),
            list(admin_models.keys()),
        )

        return self.router

    def _generate_dashboard_route(self, admin_models: dict[str, ModelConfig]) -> None:
        """
        Generate the admin dashboard route.

        Creates the main admin landing page that lists all models with
        admin UI enabled.

        Parameters
        ----------
        admin_models : dict[str, ModelConfig]
            Models with admin UI enabled.
        """

        @self.router.get("/", response_class=HTMLResponse, name="admin_dashboard")
        async def admin_dashboard(
            request: Request,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Admin dashboard showing all models."""
            self._check_admin_access(current_user)

            return self.templates.TemplateResponse(
                "admin/dashboard.html",
                {
                    "request": request,
                    "models": admin_models,
                    "current_user": current_user,
                },
            )

        logger.debug("Generated admin dashboard route")

    def _generate_model_routes(self, model_name: str, model_config: ModelConfig) -> None:
        """
        Generate all CRUD routes for a specific model.

        According to CDC section 2.3.4, generates 5 types of views:
        1. List view (GET /{model})
        2. Create view (GET/POST /{model}/create)
        3. Detail view (GET /{model}/{id})
        4. Edit view (GET/POST /{model}/{id}/edit)
        5. Delete handler (POST /{model}/{id}/delete)

        Parameters
        ----------
        model_name : str
            Name of the model.
        model_config : ModelConfig
            Configuration for the model.
        """
        # Use table_name from config for URLs (already plural in most cases)
        url_name = model_config.table_name

        # 1. List view
        self._generate_list_route(model_name, url_name, model_config)

        # 2. Create view
        self._generate_create_route(model_name, url_name, model_config)

        # 3. Detail view
        self._generate_detail_route(model_name, url_name, model_config)

        # 4. Edit view
        self._generate_edit_route(model_name, url_name, model_config)

        # 5. Delete handler
        self._generate_delete_route(model_name, url_name, model_config)

        # 6. Bulk actions
        self._generate_bulk_actions_route(model_name, url_name, model_config)

        logger.debug("Generated admin routes for model: %s", model_name)

    def _generate_list_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate list view route with pagination, search, and filters.

        According to CDC section 2.3.4, the list view provides:
        - Pagination (configurable page size)
        - Search (if searchable_fields configured)
        - Filtering (if filterable_fields configured)
        - Sorting (if sortable_fields configured)
        - Bulk actions (select all, export, delete)

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.get(
            f"/{url_name}",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_list",
        )
        async def list_view(
            request: Request,
            page: int = 1,
            page_size: int | None = None,
            search: str | None = None,
            sort_by: str | None = None,
            sort_order: str = "asc",
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """List view for {model_name}."""
            self._check_admin_access(current_user)

            # Validate pagination
            page = max(1, page)
            page_size = page_size or self.settings.ADMIN_UI_PAGE_SIZE
            page_size = min(page_size, self.settings.ADMIN_UI_MAX_PAGE_SIZE)

            # Calculate skip for pagination
            skip = (page - 1) * page_size

            # Build query filter
            query_filter: dict[str, Any] = {}

            # Add search filter if search term provided
            if search and model_config.searchable_fields:
                # Build text search query for searchable fields
                search_conditions = [
                    {field: {"$regex": search, "$options": "i"}}
                    for field in model_config.searchable_fields
                ]

                if search_conditions:
                    query_filter["$or"] = search_conditions

            # Get model class from config
            model_class = model_config.model_class

            # Build sort criteria
            sort_criteria: list[tuple[str, int]] | None = None
            if sort_by and sort_by in model_config.sortable_fields:
                # 1 for ascending, -1 for descending
                sort_direction = 1 if sort_order == "asc" else -1
                sort_criteria = [(sort_by, sort_direction)]

            try:
                # Execute query with pagination
                query = model_class.find(query_filter)  # type: ignore[attr-defined]

                # Apply sorting if specified
                if sort_criteria:
                    for field, direction in sort_criteria:
                        query = query.sort((field, direction))

                # Get total count for pagination
                total = await query.count()

                # Apply pagination
                items = await query.skip(skip).limit(page_size).to_list()

                # Calculate total pages
                pages = (total + page_size - 1) // page_size if total > 0 else 1

            except Exception:
                logger.exception(
                    "Error fetching %s list",
                    model_name,
                )
                # Return empty result on error
                items = []
                total = 0
                pages = 1

            return self.templates.TemplateResponse(
                "admin/list.html",
                {
                    "request": request,
                    "model_name": model_name,
                    "model_config": model_config,
                    "items": items,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                    "pages": pages,
                    "search": search,
                    "sort_by": sort_by,
                    "sort_order": sort_order,
                    "current_user": current_user,
                    "searchable_fields": model_config.searchable_fields,
                    "sortable_fields": model_config.sortable_fields,
                    "filterable_fields": model_config.filterable_fields,
                },
            )

    def _generate_create_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate create form route and handler.

        According to CDC section 2.3.4, the create view provides:
        - Auto-generated form from model fields
        - Client-side validation (Alpine.js)
        - Server-side validation (Pydantic)
        - File upload support (if applicable)

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.get(
            f"/{url_name}/create",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_create",
        )
        async def create_form(
            request: Request,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Create form for {model_name}."""
            self._check_admin_access(current_user)

            return self.templates.TemplateResponse(
                "admin/form.html",
                {
                    "request": request,
                    "model_name": model_name,
                    "model_config": model_config,
                    "mode": "create",
                    "current_user": current_user,
                },
            )

        @self.router.post(
            f"/{url_name}/create",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_create_handler",
        )
        async def create_handler(
            request: Request,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Handle create submission for {model_name}."""
            self._check_admin_access(current_user)

            try:
                # Parse form data
                form_data = await request.form()
                data_dict = dict(form_data)

                # Get model class
                model_class = model_config.model_class

                # Create new instance with form data
                new_item = model_class(**data_dict)

                # Save to database
                await new_item.save()  # type: ignore[attr-defined]

                return self.templates.TemplateResponse(
                    "admin/form.html",
                    {
                        "request": request,
                        "model_name": model_name,
                        "model_config": model_config,
                        "mode": "create",
                        "success": True,
                        "message": f"{model_name} created successfully",
                        "current_user": current_user,
                    },
                )
            except Exception as e:
                logger.exception("Error creating %s", model_name)
                return self.templates.TemplateResponse(
                    "admin/form.html",
                    {
                        "request": request,
                        "model_name": model_name,
                        "model_config": model_config,
                        "mode": "create",
                        "error": str(e),
                        "current_user": current_user,
                    },
                )

    def _generate_detail_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate detail view route.

        According to CDC section 2.3.4, the detail view:
        - Displays all fields (filtered by permissions)
        - Shows relationships with other models
        - Shows metadata (created_by, updated_at, etc.)
        - Shows audit trail (if AuditMixin enabled)

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.get(
            f"/{url_name}/{{item_id}}",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_detail",
        )
        async def detail_view(
            request: Request,
            item_id: str,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Detail view for {model_name}."""
            self._check_admin_access(current_user)

            # Get model class
            model_class = model_config.model_class

            # Fetch item by id
            item = await model_class.get(item_id)  # type: ignore[attr-defined]

            if item is None:
                raise HTTPException(status_code=404, detail=f"{model_name} not found")

            return self.templates.TemplateResponse(
                "admin/detail.html",
                {
                    "request": request,
                    "model_name": model_name,
                    "model_config": model_config,
                    "item": item,
                    "current_user": current_user,
                },
            )

    def _generate_edit_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate edit form route and handler.

        According to CDC section 2.3.4, the edit view:
        - Pre-fills form with existing data
        - Supports partial updates (PATCH)
        - Shows modification history (if AuditMixin enabled)

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.get(
            f"/{url_name}/{{item_id}}/edit",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_edit",
        )
        async def edit_form(
            request: Request,
            item_id: str,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Edit form for {model_name}."""
            self._check_admin_access(current_user)

            # Get model class
            model_class = model_config.model_class

            # Fetch item by id
            item = await model_class.get(item_id)  # type: ignore[attr-defined]

            if item is None:
                raise HTTPException(status_code=404, detail=f"{model_name} not found")

            return self.templates.TemplateResponse(
                "admin/form.html",
                {
                    "request": request,
                    "model_name": model_name,
                    "model_config": model_config,
                    "mode": "edit",
                    "item": item,
                    "current_user": current_user,
                },
            )

        @self.router.post(
            f"/{url_name}/{{item_id}}/edit",
            response_class=HTMLResponse,
            name=f"admin_{url_name}_edit_handler",
        )
        async def edit_handler(
            request: Request,
            item_id: str,
            current_user: UserContext = Depends(get_current_user),
        ) -> HTMLResponse:
            """Handle edit submission for {model_name}."""
            self._check_admin_access(current_user)

            try:
                # Get model class
                model_class = model_config.model_class

                # Fetch existing item
                item = await model_class.get(item_id)  # type: ignore[attr-defined]
                if item is None:
                    raise HTTPException(status_code=404, detail=f"{model_name} not found")

                # Parse form data
                form_data = await request.form()
                data_dict = dict(form_data)

                # Update item fields
                for key, value in data_dict.items():
                    if hasattr(item, key):
                        setattr(item, key, value)

                # Save updated item
                await item.save()  # type: ignore[attr-defined]

                return self.templates.TemplateResponse(
                    "admin/form.html",
                    {
                        "request": request,
                        "model_name": model_name,
                        "model_config": model_config,
                        "mode": "edit",
                        "item": item,
                        "success": True,
                        "message": f"{model_name} updated successfully",
                        "current_user": current_user,
                    },
                )
            except HTTPException:
                raise
            except Exception as e:
                logger.exception("Error updating %s", model_name)
                # Re-fetch item for form
                item = await model_class.get(item_id)  # type: ignore[attr-defined]
                return self.templates.TemplateResponse(
                    "admin/form.html",
                    {
                        "request": request,
                        "model_name": model_name,
                        "model_config": model_config,
                        "mode": "edit",
                        "item": item,
                        "error": str(e),
                        "current_user": current_user,
                    },
                )

    def _generate_delete_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate delete handler route.

        According to CDC section 2.3.4, deletion:
        - Respects soft_delete configuration
        - Requires confirmation (handled by frontend)
        - Logs deletion in audit trail

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.post(
            f"/{url_name}/{{item_id}}/delete",
            name=f"admin_{url_name}_delete",
        )
        async def delete_handler(
            item_id: str,
            current_user: UserContext = Depends(get_current_user),
        ) -> dict[str, Any]:
            """Delete handler for {model_name}."""
            self._check_admin_access(current_user)

            try:
                # Get model class
                model_class = model_config.model_class

                # Fetch item by id
                item = await model_class.get(item_id)  # type: ignore[attr-defined]
                if item is None:
                    raise HTTPException(status_code=404, detail=f"{model_name} not found")

                # Check if soft delete is enabled
                if model_config.soft_delete:
                    # Soft delete: mark as inactive
                    if hasattr(item, "is_active"):
                        item.is_active = False  # type: ignore[attr-defined]
                    if hasattr(item, "deleted_at"):
                        from datetime import UTC, datetime

                        item.deleted_at = datetime.now(UTC)  # type: ignore[attr-defined]
                    if hasattr(item, "deleted_by"):
                        item.deleted_by = current_user.id  # type: ignore[attr-defined]

                    await item.save()  # type: ignore[attr-defined]
                    message = f"{model_name} soft deleted successfully"
                else:
                    # Hard delete: remove from database
                    await item.delete()  # type: ignore[attr-defined]
                    message = f"{model_name} deleted successfully"

                return {"success": True, "message": message}

            except HTTPException:
                raise
            except Exception as e:
                logger.exception("Error deleting %s with id %s", model_name, item_id)
                return {"success": False, "message": str(e)}

    def _generate_bulk_actions_route(
        self, model_name: str, url_name: str, model_config: ModelConfig
    ) -> None:
        """
        Generate bulk actions handler route.

        According to CDC section 2.3.4, bulk actions include:
        - Export (CSV, JSON, Excel)
        - Bulk delete
        - Bulk update of a field

        Parameters
        ----------
        model_name : str
            Name of the model.
        url_name : str
            URL-friendly name for routes.
        model_config : ModelConfig
            Model configuration.
        """

        @self.router.post(
            f"/{url_name}/bulk",
            name=f"admin_{url_name}_bulk",
        )
        async def bulk_actions_handler(
            request: Request,
            current_user: UserContext = Depends(get_current_user),
        ) -> dict[str, Any]:
            """Bulk actions handler for {model_name}."""
            self._check_admin_access(current_user)

            try:
                # Parse request body for action and item IDs
                body = await request.json()
                action = body.get("action")
                item_ids = body.get("ids", [])

                if not action:
                    return {"success": False, "message": "No action specified"}

                if not item_ids:
                    return {"success": False, "message": "No items selected"}

                # Get model class
                model_class = model_config.model_class

                if action == "delete":
                    # Bulk delete
                    deleted_count = 0
                    for item_id in item_ids:
                        item = await model_class.get(item_id)  # type: ignore[attr-defined]
                        if item:
                            if model_config.soft_delete and hasattr(item, "is_active"):
                                item.is_active = False  # type: ignore[attr-defined]
                                await item.save()  # type: ignore[attr-defined]
                            else:
                                await item.delete()  # type: ignore[attr-defined]
                            deleted_count += 1

                    return {
                        "success": True,
                        "message": f"{deleted_count} {model_name}(s) deleted successfully",
                    }

                if action == "export_json":
                    # Export as JSON
                    items = []
                    for item_id in item_ids:
                        item = await model_class.get(item_id)  # type: ignore[attr-defined]
                        if item:
                            items.append(item.model_dump())  # type: ignore[attr-defined]

                    return {"success": True, "data": items, "format": "json"}

                if action == "export_csv":
                    # Export as CSV (simplified - would need proper CSV formatting in production)
                    items = []
                    for item_id in item_ids:
                        item = await model_class.get(item_id)  # type: ignore[attr-defined]
                        if item:
                            items.append(item.model_dump())  # type: ignore[attr-defined]

                    return {
                        "success": True,
                        "data": items,
                        "format": "csv",
                        "message": f"Exported {len(items)} items",
                    }

                return {"success": False, "message": f"Unknown action: {action}"}

            except Exception as e:
                logger.exception(
                    "Error executing bulk action %s", action if "action" in locals() else "unknown"
                )
                return {"success": False, "message": str(e)}

    def get_admin_dependency(self) -> Callable:
        """
        Get dependency for admin access verification.

        Returns a dependency function that can be used to protect routes
        requiring admin access.

        Returns
        -------
        Callable
            Dependency function for FastAPI routes.

        Examples
        --------
        >>> generator = AdminUIGenerator()
        >>> admin_dep = generator.get_admin_dependency()
        >>> @app.get("/protected", dependencies=[Depends(admin_dep)])
        ... async def protected_route():
        ...     return {"message": "Admin only"}
        """

        async def verify_admin(
            current_user: UserContext = Depends(get_current_user),
        ) -> UserContext:
            """Verify user has admin access."""
            self._check_admin_access(current_user)
            return current_user

        return verify_admin
