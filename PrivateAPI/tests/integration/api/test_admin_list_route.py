"""Integration tests for admin list route."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.user import User, UserRole


@pytest.fixture
async def registered_user_model() -> None:
    """Register User model in the registry for testing."""
    registry = ModelRegistry()

    # Check if already registered
    if not registry.get_model_config("User"):
        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={
                CRUDOperation.READ: EndpointConfig(enabled=True),
            },
            soft_delete=True,
            admin_ui=True,
        )
        registry.register_model("User", config)


@pytest.fixture
async def test_users(db) -> list[User]:
    """Create test users for list view testing."""
    now = datetime.now(UTC)
    users = []

    # Create 3 active users
    for i in range(3):
        user = User(
            email=f"user{i}@example.com",
            username=f"user_{i}",
            hashed_password="hashed_password",
            role=UserRole.USER,
            created_at=now,
            created_by=None,
            owner_id=None,
        )
        await user.insert()
        users.append(user)

    return users


@pytest.mark.integration
async def test_admin_list_route_user_model(
    client,
    super_admin_token,
    registered_user_model,
    test_users,
) -> None:
    """
    Test that /admin/users/list returns list of users.

    Parameters
    ----------
    client
        Test client.
    super_admin_token : str
        Super admin authentication token.
    registered_user_model
        Fixture to register User model.
    test_users
        Fixture to create test users.
    """
    response = await client.get(
        "/admin/users/list",
        cookies={"admin_access_token": super_admin_token},
        follow_redirects=False,
    )

    assert response.status_code == 200
    assert b"User" in response.content
    # Check for table or list elements
    assert b"list.html" in response.text or b"<table" in response.content


@pytest.mark.integration
async def test_admin_list_route_pagination(
    client,
    super_admin_token,
    registered_user_model,
    test_users,
) -> None:
    """
    Test pagination on list route.

    Parameters
    ----------
    client
        Test client.
    super_admin_token : str
        Super admin authentication token.
    registered_user_model
        Fixture to register User model.
    test_users
        Fixture to create test users.
    """
    response = await client.get(
        "/admin/users/list?page=1&per_page=2",
        cookies={"admin_access_token": super_admin_token},
        follow_redirects=False,
    )

    assert response.status_code == 200


@pytest.mark.integration
async def test_admin_list_route_requires_auth(
    client,
) -> None:
    """
    Test that list route requires authentication.

    Parameters
    ----------
    client
        Test client.
    """
    response = await client.get(
        "/admin/users/list",
        follow_redirects=False,
    )

    # Should redirect to login
    assert response.status_code == 302
    assert response.headers["location"] == "/admin/login"


@pytest.mark.integration
async def test_admin_list_route_invalid_model(
    client,
    super_admin_token,
) -> None:
    """
    Test that list route returns 404 for invalid model.

    Parameters
    ----------
    client
        Test client.
    super_admin_token : str
        Super admin authentication token.
    """
    response = await client.get(
        "/admin/invalidmodels/list",
        cookies={"admin_access_token": super_admin_token},
        follow_redirects=False,
    )

    assert response.status_code == 404
