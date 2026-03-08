"""Tests for admin UI templates rendering."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from fastapi.templating import Jinja2Templates
from starlette.testclient import TestClient

from app.core.context.types import UserContext, UserRole
from app.main import create_application

if TYPE_CHECKING:
    from starlette.requests import Request


@pytest.fixture
def templates() -> Jinja2Templates:
    """Get Jinja2 templates instance."""
    return Jinja2Templates(directory="app/templates")


@pytest.fixture
def mock_request() -> Request:
    """Create a mock request for template rendering."""
    app = create_application()
    client = TestClient(app)
    # Create a real request using the test client
    with client:
        response = client.get("/admin/test")
        return response.request


@pytest.fixture
def mock_user() -> UserContext:
    """Create a mock user context."""
    return UserContext(
        id="user123",
        email="test@example.com",
        role=UserRole.ADMIN,
        username="testuser",
    )


class TestBaseTemplate:
    """Tests for base.html template."""

    def test_base_template_renders(self, templates: Jinja2Templates, mock_request: Request) -> None:
        """Test that base template renders without errors."""
        response = templates.TemplateResponse(
            "base.html",
            {"request": mock_request},
        )
        assert response.status_code == 200

    def test_base_template_has_tailwind_css(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that base template includes TailwindCSS link."""
        response = templates.TemplateResponse(
            "base.html",
            {"request": mock_request},
        )
        content = response.body.decode()
        assert "/static/css/output.css" in content

    def test_base_template_has_alpinejs(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that base template includes Alpine.js script."""
        response = templates.TemplateResponse(
            "base.html",
            {"request": mock_request},
        )
        content = response.body.decode()
        assert "alpinejs" in content.lower()
        assert "defer" in content

    def test_base_template_with_user_context(
        self,
        templates: Jinja2Templates,
        mock_request: Request,
        mock_user: UserContext,
    ) -> None:
        """Test that base template renders with user context."""
        response = templates.TemplateResponse(
            "base.html",
            {"request": mock_request, "current_user": mock_user},
        )
        content = response.body.decode()
        assert response.status_code == 200
        assert mock_user.username in content

    def test_base_template_sidebar_structure(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that base template has sidebar structure."""
        response = templates.TemplateResponse(
            "base.html",
            {"request": mock_request},
        )
        content = response.body.decode()
        assert "sidebar" in content.lower()
        assert "kifekwa Admin" in content


class TestTableComponent:
    """Tests for table.html component."""

    def test_table_component_renders_empty(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test table component renders with empty items."""
        context = {
            "request": mock_request,
            "items": [],
            "columns": [
                {"key": "id", "label": "ID"},
                {"key": "name", "label": "Name"},
            ],
        }
        response = templates.TemplateResponse(
            "components/table.html",
            context,
        )
        content = response.body.decode()
        assert response.status_code == 200
        assert "Aucun élément trouvé" in content

    def test_table_component_renders_with_items(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test table component renders with items."""
        items = [
            {"id": "1", "name": "Item 1", "is_active": True},
            {"id": "2", "name": "Item 2", "is_active": False},
        ]
        columns = [
            {"key": "id", "label": "ID", "sortable": True},
            {"key": "name", "label": "Name", "sortable": True},
            {"key": "is_active", "label": "Active", "format": "boolean"},
        ]
        context = {
            "request": mock_request,
            "items": items,
            "columns": columns,
        }
        response = templates.TemplateResponse(
            "components/table.html",
            context,
        )
        content = response.body.decode()
        assert response.status_code == 200
        assert "Item 1" in content
        assert "Item 2" in content

    def test_table_component_with_sortable_columns(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test table component with sortable columns."""
        items = [{"id": "1", "name": "Item 1"}]
        columns = [{"key": "name", "label": "Name", "sortable": True}]
        context = {
            "request": mock_request,
            "items": items,
            "columns": columns,
            "sort_by": "name",
            "sort_order": "asc",
        }
        response = templates.TemplateResponse(
            "components/table.html",
            context,
        )
        content = response.body.decode()
        assert "sort_by=name" in content

    def test_table_component_with_actions(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test table component with action buttons."""
        items = [{"id": "1", "name": "Item 1"}]
        columns = [{"key": "name", "label": "Name"}]
        actions = [
            {"label": "View", "url": "/admin/items/{id}", "color": "blue"},
            {"label": "Delete", "url": "/admin/items/{id}/delete", "color": "red"},
        ]
        context = {
            "request": mock_request,
            "items": items,
            "columns": columns,
            "actions": actions,
        }
        response = templates.TemplateResponse(
            "components/table.html",
            context,
        )
        content = response.body.decode()
        assert "View" in content
        assert "Delete" in content
        assert "/admin/items/1" in content

    def test_table_component_with_date_format(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test table component with date formatting."""
        now = datetime.now(UTC)
        items = [{"id": "1", "created_at": now}]
        columns = [{"key": "created_at", "label": "Created", "format": "date"}]
        context = {
            "request": mock_request,
            "items": items,
            "columns": columns,
        }
        response = templates.TemplateResponse(
            "components/table.html",
            context,
        )
        content = response.body.decode()
        assert response.status_code == 200
        # Date should be formatted
        assert str(now.day) in content


class TestFormComponent:
    """Tests for form.html component."""

    def test_form_component_renders_basic(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test form component renders with basic fields."""
        fields = [
            {
                "name": "username",
                "label": "Username",
                "type": "text",
                "required": True,
            },
            {
                "name": "email",
                "label": "Email",
                "type": "email",
                "required": True,
            },
        ]
        context = {
            "request": mock_request,
            "fields": fields,
        }
        response = templates.TemplateResponse(
            "components/form.html",
            context,
        )
        content = response.body.decode()
        assert response.status_code == 200
        assert "Username" in content
        assert "Email" in content
        assert 'type="text"' in content
        assert 'type="email"' in content

    def test_form_component_with_textarea(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test form component with textarea field."""
        fields = [
            {
                "name": "description",
                "label": "Description",
                "type": "textarea",
                "rows": 5,
            }
        ]
        context = {
            "request": mock_request,
            "fields": fields,
        }
        response = templates.TemplateResponse(
            "components/form.html",
            context,
        )
        content = response.body.decode()
        assert "<textarea" in content
        assert 'rows="5"' in content

    def test_form_component_with_select(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test form component with select field."""
        fields = [
            {
                "name": "role",
                "label": "Role",
                "type": "select",
                "options": [
                    {"value": "user", "label": "User"},
                    {"value": "admin", "label": "Admin"},
                ],
            }
        ]
        context = {
            "request": mock_request,
            "fields": fields,
        }
        response = templates.TemplateResponse(
            "components/form.html",
            context,
        )
        content = response.body.decode()
        assert "<select" in content
        assert "User" in content
        assert "Admin" in content

    def test_form_component_with_errors(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test form component displays errors."""
        fields = [
            {
                "name": "email",
                "label": "Email",
                "type": "email",
            }
        ]
        errors = {"email": "Invalid email format"}
        context = {
            "request": mock_request,
            "fields": fields,
            "errors": errors,
        }
        response = templates.TemplateResponse(
            "components/form.html",
            context,
        )
        content = response.body.decode()
        assert "Invalid email format" in content
        assert "text-red-600" in content

    def test_form_component_with_checkbox(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test form component with checkbox field."""
        fields = [
            {
                "name": "is_active",
                "label": "Active",
                "type": "checkbox",
                "value": True,
            }
        ]
        context = {
            "request": mock_request,
            "fields": fields,
        }
        response = templates.TemplateResponse(
            "components/form.html",
            context,
        )
        content = response.body.decode()
        assert 'type="checkbox"' in content
        assert "checked" in content


class TestPaginationComponent:
    """Tests for pagination.html component."""

    def test_pagination_component_single_page(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test pagination component with single page."""
        context = {
            "request": mock_request,
            "page": 1,
            "pages": 1,
            "total": 5,
        }
        response = templates.TemplateResponse(
            "components/pagination.html",
            context,
        )
        # Should not render pagination for single page
        assert response.status_code == 200

    def test_pagination_component_multiple_pages(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test pagination component with multiple pages."""
        context = {
            "request": mock_request,
            "page": 2,
            "pages": 5,
            "total": 50,
            "page_size": 10,
        }
        response = templates.TemplateResponse(
            "components/pagination.html",
            context,
        )
        content = response.body.decode()
        assert "Précédent" in content
        assert "Suivant" in content
        # Should show current page info
        assert "11" in content  # Start item
        assert "20" in content  # End item
        assert "50" in content  # Total

    def test_pagination_component_first_page(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test pagination component on first page."""
        context = {
            "request": mock_request,
            "page": 1,
            "pages": 5,
            "total": 50,
        }
        response = templates.TemplateResponse(
            "components/pagination.html",
            context,
        )
        content = response.body.decode()
        # Previous button should be disabled
        assert "cursor-not-allowed" in content

    def test_pagination_component_last_page(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test pagination component on last page."""
        context = {
            "request": mock_request,
            "page": 5,
            "pages": 5,
            "total": 50,
        }
        response = templates.TemplateResponse(
            "components/pagination.html",
            context,
        )
        content = response.body.decode()
        # Next button should be disabled
        assert "cursor-not-allowed" in content


class TestAlertsComponent:
    """Tests for alerts.html component."""

    def test_alerts_component_success(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test alerts component with success type."""
        context = {
            "request": mock_request,
            "alert_type": "success",
            "alert_message": "Operation successful!",
        }
        response = templates.TemplateResponse(
            "components/alerts.html",
            context,
        )
        content = response.body.decode()
        assert "Operation successful!" in content
        assert "bg-green-50" in content

    def test_alerts_component_error(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test alerts component with error type."""
        context = {
            "request": mock_request,
            "alert_type": "error",
            "alert_message": "An error occurred",
            "alert_title": "Error",
        }
        response = templates.TemplateResponse(
            "components/alerts.html",
            context,
        )
        content = response.body.decode()
        assert "An error occurred" in content
        assert "Error" in content
        assert "bg-red-50" in content

    def test_alerts_component_warning(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test alerts component with warning type."""
        context = {
            "request": mock_request,
            "alert_type": "warning",
            "alert_message": "Warning message",
        }
        response = templates.TemplateResponse(
            "components/alerts.html",
            context,
        )
        content = response.body.decode()
        assert "Warning message" in content
        assert "bg-yellow-50" in content

    def test_alerts_component_info(self, templates: Jinja2Templates, mock_request: Request) -> None:
        """Test alerts component with info type."""
        context = {
            "request": mock_request,
            "alert_type": "info",
            "alert_message": "Info message",
        }
        response = templates.TemplateResponse(
            "components/alerts.html",
            context,
        )
        content = response.body.decode()
        assert "Info message" in content
        assert "bg-blue-50" in content

    def test_alerts_component_no_message(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test alerts component with no message doesn't render."""
        context = {"request": mock_request}
        response = templates.TemplateResponse(
            "components/alerts.html",
            context,
        )
        content = response.body.decode()
        # Should be empty or minimal
        assert len(content.strip()) < 100


class TestAdminTestTemplate:
    """Tests for admin/test.html template."""

    def test_admin_test_template_renders(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that admin test template renders."""
        response = templates.TemplateResponse(
            "admin/test.html",
            {"request": mock_request},
        )
        assert response.status_code == 200

    def test_admin_test_template_has_stats_cards(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that admin test template has stats cards."""
        response = templates.TemplateResponse(
            "admin/test.html",
            {"request": mock_request},
        )
        content = response.body.decode()
        assert "Total Utilisateurs" in content
        assert "Articles" in content
        assert "Vues" in content
        assert "Revenus" in content

    def test_admin_test_template_has_demo_components(
        self, templates: Jinja2Templates, mock_request: Request
    ) -> None:
        """Test that admin test template has demo components."""
        response = templates.TemplateResponse(
            "admin/test.html",
            {"request": mock_request},
        )
        content = response.body.decode()
        assert "Démo Modal" in content
        assert "Démo Tabs" in content
        assert "Démo Counter" in content
        assert "Démo Search" in content
