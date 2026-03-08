"""
Unit tests for Admin UI List View.

Tests verify:
1. Route generation and accessibility
2. Pagination logic (page, page_size, skip)
3. Search functionality with searchable_fields
4. Sorting functionality with sortable_fields
5. Query building and execution
6. Error handling
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest
from beanie import Document
from pydantic import Field

from app.core.admin.generator import AdminUIGenerator
from app.core.context.types import UserContext, UserRole
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Generator


class SampleTestModel(Document):
    """Sample model for admin list view tests."""

    name: str = Field(description="Name field")
    email: str = Field(description="Email field")
    age: int = Field(description="Age field")

    class Settings:
        """Beanie settings."""

        name = "test_models"


@pytest.fixture
def mock_settings() -> Generator[MagicMock]:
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
def registry() -> Generator[ModelRegistry]:
    """Provide a clean ModelRegistry instance."""
    registry_instance = ModelRegistry()
    registry_instance.clear()
    yield registry_instance
    registry_instance.clear()


@pytest.fixture
def test_model_config() -> ModelConfig:
    """Create a test model configuration."""
    return ModelConfig(
        model_class=SampleTestModel,
        table_name="test_models",
        admin_ui=True,
        searchable_fields=["name", "email"],
        sortable_fields=["name", "email", "age"],
        filterable_fields=["age"],
        endpoints={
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


class TestListViewPagination:
    """Tests for list view pagination."""

    @pytest.mark.asyncio
    async def test_default_pagination(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that default pagination values are applied."""
        registry.register_model("TestModel", test_model_config)

        # Mock the find query
        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=50)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            # Find the list route
            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            # Create mock request
            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            # Call the endpoint
            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=None,  # Should use default
                search=None,
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify skip was called with correct value (page 1 = skip 0)
            mock_query.skip.assert_called_once_with(0)

            # Verify limit was called with default page size
            mock_query.limit.assert_called_once_with(20)

    @pytest.mark.asyncio
    async def test_custom_page_size(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that custom page size is respected."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=50)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=50,
                search=None,
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify limit was called with custom page size
            mock_query.limit.assert_called_once_with(50)

    @pytest.mark.asyncio
    async def test_max_page_size_limit(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that page size is capped at maximum."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=500)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=200,  # Exceeds max
                search=None,
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify limit was capped at max (100)
            mock_query.limit.assert_called_once_with(100)

    @pytest.mark.asyncio
    async def test_page_skip_calculation(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that skip is calculated correctly for different pages."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=100)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            # Test page 3 with page_size 20
            # skip should be (3-1) * 20 = 40
            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=3,
                page_size=20,
                search=None,
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            mock_query.skip.assert_called_once_with(40)


class TestListViewSearch:
    """Tests for list view search functionality."""

    @pytest.mark.asyncio
    async def test_search_builds_regex_query(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that search term builds correct regex query."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=5)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query) as mock_find:
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search="john",
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify find was called with $or query for searchable fields
            call_args = mock_find.call_args[0][0]
            assert "$or" in call_args
            assert len(call_args["$or"]) == 2  # name and email fields

            # Check regex pattern
            assert call_args["$or"][0]["name"]["$regex"] == "john"
            assert call_args["$or"][0]["name"]["$options"] == "i"  # Case insensitive

    @pytest.mark.asyncio
    async def test_search_without_searchable_fields(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        admin_user: UserContext,
    ) -> None:
        """Test that search is ignored if no searchable fields configured."""
        config_no_search = ModelConfig(
            model_class=SampleTestModel,
            table_name="test_models",
            admin_ui=True,
            searchable_fields=[],  # No searchable fields
        )
        registry.register_model("TestModel", config_no_search)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=10)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query) as mock_find:
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search="john",  # Search term provided but should be ignored
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify find was called with empty filter
            call_args = mock_find.call_args[0][0]
            assert call_args == {}


class TestListViewSorting:
    """Tests for list view sorting functionality."""

    @pytest.mark.asyncio
    async def test_sort_ascending(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that ascending sort is applied correctly."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=10)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search=None,
                sort_by="name",
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify sort was called with ascending direction (1)
            mock_query.sort.assert_called_once_with(("name", 1))

    @pytest.mark.asyncio
    async def test_sort_descending(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that descending sort is applied correctly."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=10)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search=None,
                sort_by="age",
                sort_order="desc",
                current_user=admin_user,
            )

            # Verify sort was called with descending direction (-1)
            mock_query.sort.assert_called_once_with(("age", -1))

    @pytest.mark.asyncio
    async def test_sort_invalid_field_ignored(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that sort on non-sortable field is ignored."""
        registry.register_model("TestModel", test_model_config)

        mock_query = AsyncMock()
        mock_query.count = AsyncMock(return_value=10)
        mock_query.skip = Mock(return_value=mock_query)
        mock_query.limit = Mock(return_value=mock_query)
        mock_query.to_list = AsyncMock(return_value=[])
        mock_query.sort = Mock(return_value=mock_query)

        with patch.object(SampleTestModel, "find", return_value=mock_query):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search=None,
                sort_by="invalid_field",  # Not in sortable_fields
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify sort was NOT called
            mock_query.sort.assert_not_called()


class TestListViewErrorHandling:
    """Tests for list view error handling."""

    @pytest.mark.asyncio
    async def test_query_error_returns_empty_result(
        self,
        mock_settings: MagicMock,
        registry: ModelRegistry,
        test_model_config: ModelConfig,
        admin_user: UserContext,
    ) -> None:
        """Test that query errors are handled gracefully."""
        registry.register_model("TestModel", test_model_config)

        # Mock find to raise an exception
        with patch.object(SampleTestModel, "find", side_effect=Exception("Database error")):
            generator = AdminUIGenerator()
            router = generator.generate_admin_routes()

            list_route = next(
                route
                for route in router.routes
                if route.name == "admin_test_models_list"  # type: ignore[attr-defined]
            )

            mock_request = Mock()
            mock_request.url = Mock()
            mock_request.url.path = "/admin/test_models"

            # Should not raise exception
            response = await list_route.endpoint(  # type: ignore[attr-defined]
                request=mock_request,
                page=1,
                page_size=20,
                search=None,
                sort_by=None,
                sort_order="asc",
                current_user=admin_user,
            )

            # Verify empty result was returned (implementation detail - check template context)
            assert response is not None
