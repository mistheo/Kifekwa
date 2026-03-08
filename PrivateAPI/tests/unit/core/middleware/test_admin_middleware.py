"""Unit tests for admin access middleware."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException, status
from starlette.requests import Request
from starlette.responses import Response

from app.core.context.types import UserContext
from app.core.middleware.admin_middleware import AdminAccessMiddleware
from app.models.user import UserRole


@pytest.fixture
def mock_request():
    """Create mock request."""
    request = MagicMock(spec=Request)
    request.url.path = "/admin/users"
    request.method = "GET"
    request.query_params = {}
    request.client.host = "127.0.0.1"
    return request


@pytest.fixture
def mock_call_next():
    """Create mock call_next function."""
    async def call_next(request):
        return Response(status_code=200)

    return call_next


@pytest.mark.unit
async def test_admin_middleware_allows_admin_user(
    mock_request, mock_call_next, mocker
):
    """Test that admin middleware allows admin users."""
    # Arrange
    admin_user = UserContext(
        id="123",
        email="admin@example.com",
        role=UserRole.ADMIN,
        username="admin",
    )

    mocker.patch(
        "app.core.middleware.admin_middleware.get_current_user_from_context",
        return_value=admin_user,
    )

    middleware = AdminAccessMiddleware(None)

    # Act
    response = await middleware.dispatch(mock_request, mock_call_next)

    # Assert
    assert response.status_code == 200


@pytest.mark.unit
async def test_admin_middleware_allows_super_admin(
    mock_request, mock_call_next, mocker
):
    """Test that admin middleware allows super admin users."""
    # Arrange
    super_admin = UserContext(
        id="123",
        email="superadmin@example.com",
        role=UserRole.SUPER_ADMIN,
        username="superadmin",
    )

    mocker.patch(
        "app.core.middleware.admin_middleware.get_current_user_from_context",
        return_value=super_admin,
    )

    middleware = AdminAccessMiddleware(None)

    # Act
    response = await middleware.dispatch(mock_request, mock_call_next)

    # Assert
    assert response.status_code == 200


@pytest.mark.unit
async def test_admin_middleware_blocks_regular_user(mock_request, mocker):
    """Test that admin middleware blocks regular users."""
    # Arrange
    regular_user = UserContext(
        id="123",
        email="user@example.com",
        role=UserRole.USER,
        username="user",
    )

    mocker.patch(
        "app.core.middleware.admin_middleware.get_current_user_from_context",
        return_value=regular_user,
    )

    middleware = AdminAccessMiddleware(None)

    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await middleware.dispatch(mock_request, AsyncMock())

    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
    assert "Admin privileges required" in exc_info.value.detail


@pytest.mark.unit
async def test_admin_middleware_blocks_unauthenticated(mock_request, mocker):
    """Test that admin middleware blocks unauthenticated requests."""
    # Arrange
    mocker.patch(
        "app.core.middleware.admin_middleware.get_current_user_from_context",
        return_value=None,
    )

    middleware = AdminAccessMiddleware(None)

    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await middleware.dispatch(mock_request, AsyncMock())

    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.unit
async def test_admin_middleware_allows_excluded_paths(mocker):
    """Test that middleware allows excluded paths without auth."""
    # Arrange
    request = MagicMock(spec=Request)
    request.url.path = "/docs"

    async def call_next(request):
        return Response(status_code=200)

    middleware = AdminAccessMiddleware(None, excluded_paths={"/docs"})

    # Act
    response = await middleware.dispatch(request, call_next)

    # Assert
    assert response.status_code == 200


@pytest.mark.unit
async def test_admin_middleware_allows_non_admin_paths(mock_request, mock_call_next):
    """Test that middleware allows non-admin paths."""
    # Arrange
    mock_request.url.path = "/api/users"
    middleware = AdminAccessMiddleware(None)

    # Act
    response = await middleware.dispatch(mock_request, mock_call_next)

    # Assert
    assert response.status_code == 200


@pytest.mark.unit
async def test_admin_middleware_logs_write_actions(mock_request, mock_call_next, mocker):
    """Test that middleware logs write actions."""
    # Arrange
    admin_user = UserContext(
        id="123",
        email="admin@example.com",
        role=UserRole.ADMIN,
        username="admin",
    )

    mocker.patch(
        "app.core.middleware.admin_middleware.get_current_user_from_context",
        return_value=admin_user,
    )

    mock_logger = mocker.patch("app.core.middleware.admin_middleware.logger")
    mock_request.method = "POST"

    middleware = AdminAccessMiddleware(None)

    # Act
    await middleware.dispatch(mock_request, mock_call_next)

    # Assert
    assert mock_logger.warning.called or mock_logger.info.called
