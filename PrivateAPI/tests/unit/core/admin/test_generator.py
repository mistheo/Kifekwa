"""
Unit tests for AdminUIGenerator.

Tests verify:
1. Initialization with settings
2. Filtering models with admin_ui=True
3. Admin access verification
4. Route generation for models
5. Dashboard route generation
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.core.admin.generator import AdminUIGenerator
from app.core.context.types import UserContext
from app.core.enums.auth import UserRole
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture
def mock_settings() -> Generator[MagicMock, None, None]:
    """Mock application settings."""
    with patch("app.core.admin.generator.get_settings") as mock:
        settings = MagicMock()
        settings.ADMIN_UI_PREFIX = "/admin"
        settings.ADMIN_UI_TEMPLATES_DIR = "app/templates"
        settings.ADMIN_UI_PAGE_SIZE = 20
        settings.ADMIN_UI_MAX_PAGE_SIZE = 100
        settings.ADMIN_UI_REQUIRE_ADMIN = True
        mock.return_value = settings
        yield mock


@pytest.fixture
def registry() -> Generator[ModelRegistry, None, None]:
    """Provide a clean ModelRegistry instance."""
    registry_instance = ModelRegistry()
    registry_instance.clear()
    yield registry_instance
    registry_instance.clear()


@pytest.fixture
def sample_model_config() -> ModelConfig:
    """Create a sample model configuration with admin_ui enabled."""

    class SampleModel:
        """Sample model class."""

        pass

    return ModelConfig(
        model_class=SampleModel,
        table_name="samples",
        admin_ui=True,
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(enabled=True),
            CRUDOperation.READ: EndpointConfig(enabled=True),
            CRUDOperation.UPDATE: EndpointConfig(enabled=True),
            CRUDOperation.DELETE: EndpointConfig(enabled=True),
            CRUDOperation.LIST: EndpointConfig(enabled=True),
        },
    )


@pytest.fixture
def admin_user() -> UserContext:
    """Create an admin user context."""
    return UserContext(
        id="507f1f77bcf86cd799439011",
        email="admin@example.com",
        role=UserRole.ADMIN,
        username="admin",
    )


@pytest.fixture
def regular_user() -> UserContext:
    """Create a regular user context."""
    return UserContext(
        id="507f1f77bcf86cd799439012",
        email="user@example.com",
        role=UserRole.USER,
        username="user",
    )


class TestAdminUIGeneratorInitialization:
    """Tests for AdminUIGenerator initialization."""

    def test_init_loads_settings(self, mock_settings: MagicMock) -> None:
        """Test that initialization loads settings correctly."""
        generator = AdminUIGenerator()

        assert generator.settings is not None
        assert generator.settings.ADMIN_UI_PREFIX == "/admin"
        assert generator.settings.ADMIN_UI_PAGE_SIZE == 20
        mock_settings.assert_called_once()

    def test_init_creates_router(self, mock_settings: MagicMock) -> None:
        """Test that initialization creates FastAPI router."""
        generator = AdminUIGenerator()

        assert generator.router is not None
        assert generator.router.prefix == "/admin"
        assert "admin" in generator.router.tags

    def test_init_creates_templates(self, mock_settings: MagicMock) -> None:
        """Test that initialization creates Jinja2 templates."""
        generator = AdminUIGenerator()

        assert generator.templates is not None

    def test_init_gets_model_registry(self, mock_settings: MagicMock) -> None:
        """Test that initialization retrieves ModelRegistry singleton."""
        generator = AdminUIGenerator()

        assert generator.registry is not None
        assert isinstance(generator.registry, ModelRegistry)


class TestAdminAccessVerification:
    """Tests for admin access verification."""

    def test_check_admin_access_allows_admin(
        self, mock_settings: MagicMock, admin_user: UserContext
    ) -> None:
        """Test that admin users can access admin UI."""
        generator = AdminUIGenerator()

        # Should not raise exception
        generator._check_admin_access(admin_user)

    def test_check_admin_access_allows_super_admin(self, mock_settings: MagicMock) -> None:
        """Test that super admin users can access admin UI."""
        generator = AdminUIGenerator()
        super_admin = UserContext(
            id="507f1f77bcf86cd799439013",
            email="superadmin@example.com",
            role=UserRole.SUPER_ADMIN,
            username="superadmin",
        )

        # Should not raise exception
        generator._check_admin_access(super_admin)

    def test_check_admin_access_denies_regular_user(
        self, mock_settings: MagicMock, regular_user: UserContext
    ) -> None:
        """Test that regular users cannot access admin UI."""
        generator = AdminUIGenerator()

        with pytest.raises(HTTPException) as exc_info:
            generator._check_admin_access(regular_user)

        assert exc_info.value.status_code == 403
        assert "Admin access required" in str(exc_info.value.detail)

    def test_check_admin_access_respects_require_admin_setting(
        self, mock_settings: MagicMock, regular_user: UserContext
    ) -> None:
        """Test that access check respects ADMIN_UI_REQUIRE_ADMIN setting."""
        generator = AdminUIGenerator()
        generator.settings.ADMIN_UI_REQUIRE_ADMIN = False

        # Should not raise exception when require_admin is False
        generator._check_admin_access(regular_user)


class TestModelFiltering:
    """Tests for filtering models with admin_ui=True."""

    def test_get_models_with_admin_ui_filters_correctly(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        sample_model_config: ModelConfig,
    ) -> None:
        """Test that only models with admin_ui=True are returned."""

        class ModelWithAdminUI:
            pass

        class ModelWithoutAdminUI:
            pass

        # Register model with admin UI
        config_with_ui = ModelConfig(
            model_class=ModelWithAdminUI,
            table_name="with_ui",
            admin_ui=True,
        )
        registry.register_model("ModelWithAdminUI", config_with_ui)

        # Register model without admin UI
        config_without_ui = ModelConfig(
            model_class=ModelWithoutAdminUI,
            table_name="without_ui",
            admin_ui=False,
        )
        registry.register_model("ModelWithoutAdminUI", config_without_ui)

        generator = AdminUIGenerator()
        admin_models = generator._get_models_with_admin_ui()

        assert len(admin_models) == 1
        assert "ModelWithAdminUI" in admin_models
        assert "ModelWithoutAdminUI" not in admin_models

    def test_get_models_with_admin_ui_returns_empty_when_none(
        self, mock_settings: MagicMock, registry: ModelRegistry
    ) -> None:
        """Test that empty dict is returned when no models have admin_ui."""

        class ModelWithoutUI:
            pass

        config = ModelConfig(
            model_class=ModelWithoutUI,
            table_name="no_ui",
            admin_ui=False,
        )
        registry.register_model("ModelWithoutUI", config)

        generator = AdminUIGenerator()
        admin_models = generator._get_models_with_admin_ui()

        assert len(admin_models) == 0
        assert isinstance(admin_models, dict)


class TestRouteGeneration:
    """Tests for route generation."""

    def test_generate_admin_routes_returns_router(
        self, mock_settings: MagicMock, registry: ModelRegistry
    ) -> None:
        """Test that generate_admin_routes returns APIRouter."""
        generator = AdminUIGenerator()
        router = generator.generate_admin_routes()

        assert router is not None
        assert router == generator.router

    def test_generate_admin_routes_warns_when_no_models(
        self, mock_settings: MagicMock, registry: ModelRegistry, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Test that warning is logged when no models have admin_ui."""
        generator = AdminUIGenerator()
        generator.generate_admin_routes()

        assert "No models found with admin_ui enabled" in caplog.text

    def test_generate_admin_routes_creates_dashboard(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        sample_model_config: ModelConfig,
    ) -> None:
        """Test that dashboard route is generated."""
        registry.register_model("SampleModel", sample_model_config)

        generator = AdminUIGenerator()
        router = generator.generate_admin_routes()

        # Check that dashboard route exists
        route_names = [route.name for route in router.routes]
        assert "admin_dashboard" in route_names

    def test_generate_model_routes_creates_all_routes(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        sample_model_config: ModelConfig,
    ) -> None:
        """Test that all CRUD routes are generated for a model."""
        registry.register_model("SampleModel", sample_model_config)

        generator = AdminUIGenerator()
        router = generator.generate_admin_routes()

        route_names = [route.name for route in router.routes]

        # According to CDC section 2.3.4, should generate:
        # - List, Create (GET/POST), Detail, Edit (GET/POST), Delete, Bulk
        expected_routes = [
            "admin_dashboard",
            "admin_samples_list",
            "admin_samples_create",
            "admin_samples_create_handler",
            "admin_samples_detail",
            "admin_samples_edit",
            "admin_samples_edit_handler",
            "admin_samples_delete",
            "admin_samples_bulk",
        ]

        for expected in expected_routes:
            assert expected in route_names, f"Missing route: {expected}"


class TestAdminDependency:
    """Tests for admin dependency."""

    def test_get_admin_dependency_returns_callable(self, mock_settings: MagicMock) -> None:
        """Test that get_admin_dependency returns a callable."""
        generator = AdminUIGenerator()
        dependency = generator.get_admin_dependency()

        assert callable(dependency)

    @pytest.mark.asyncio
    async def test_admin_dependency_allows_admin(
        self, mock_settings: MagicMock, admin_user: UserContext
    ) -> None:
        """Test that admin dependency allows admin users."""
        generator = AdminUIGenerator()
        dependency = generator.get_admin_dependency()

        # Should not raise exception
        result = await dependency(admin_user)
        assert result == admin_user

    @pytest.mark.asyncio
    async def test_admin_dependency_denies_regular_user(
        self, mock_settings: MagicMock, regular_user: UserContext
    ) -> None:
        """Test that admin dependency denies regular users."""
        generator = AdminUIGenerator()
        dependency = generator.get_admin_dependency()

        with pytest.raises(HTTPException) as exc_info:
            await dependency(regular_user)

        assert exc_info.value.status_code == 403


class TestIntegration:
    """Integration tests for AdminUIGenerator."""

    def test_full_generation_workflow(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        sample_model_config: ModelConfig,
    ) -> None:
        """Test the complete workflow of generating admin UI."""
        # Register multiple models
        registry.register_model("Model1", sample_model_config)

        class Model2:
            pass

        config2 = ModelConfig(
            model_class=Model2,
            table_name="model2s",
            admin_ui=True,
        )
        registry.register_model("Model2", config2)

        # Generate admin UI
        generator = AdminUIGenerator()
        router = generator.generate_admin_routes()

        # Verify dashboard exists
        assert any(route.name == "admin_dashboard" for route in router.routes)

        # Verify routes for Model1 exist
        assert any(route.name == "admin_samples_list" for route in router.routes)

        # Verify routes for Model2 exist
        assert any(route.name == "admin_model2s_list" for route in router.routes)

        # Verify total number of routes
        # Dashboard (1) + Model1 (8) + Model2 (8) = 17 routes
        assert len(router.routes) == 17
