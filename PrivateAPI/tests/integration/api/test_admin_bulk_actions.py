"""Integration tests for admin bulk actions."""

from __future__ import annotations

import csv
import io

import pytest
from fastapi import status

from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelConfig, ModelRegistry
from app.models.user import User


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


@pytest.mark.integration
async def test_bulk_export_csv(
    client, super_admin_user, admin_user, super_admin_token, registered_user_model
):
    """Test bulk CSV export functionality."""
    # Arrange
    ids = [str(super_admin_user.id), str(admin_user.id)]

    # Act
    response = client.post(
        "/admin/User/bulk-export",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in response.headers.get("content-disposition", "")

    # Verify CSV content
    content = response.content.decode("utf-8")
    csv_reader = csv.reader(io.StringIO(content))
    rows = list(csv_reader)

    assert len(rows) > 1  # Header + at least 1 data row
    assert "username" in rows[0]  # Check header
    assert "email" in rows[0]


@pytest.mark.integration
async def test_bulk_export_with_public_ids(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test bulk export using public_ids."""
    # Arrange
    ids = [str(super_admin_user.public_id)]

    # Act
    response = client.post(
        "/admin/User/bulk-export",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.integration
async def test_bulk_export_no_items(
    client, super_admin_token, registered_user_model
):
    """Test bulk export with no matching items."""
    # Arrange
    ids = ["nonexistent-id"]

    # Act
    response = client.post(
        "/admin/User/bulk-export",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
async def test_bulk_delete(
    client, admin_user, super_admin_token, registered_user_model
):
    """Test bulk delete functionality."""
    # Arrange
    user_id = str(admin_user.id)
    ids = [user_id]

    # Act
    response = client.post(
        "/admin/User/bulk-delete",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True
    assert data["deleted_count"] == 1

    # Verify user was soft deleted
    deleted_user = await User.find_one(User.id == admin_user.id)
    assert deleted_user is not None
    assert deleted_user.is_active is False


@pytest.mark.integration
async def test_bulk_delete_multiple(
    client, super_admin_user, admin_user, super_admin_token, registered_user_model
):
    """Test bulk delete with multiple items."""
    # Arrange - Create additional users
    test_user1 = User(
        email="test1@example.com",
        username="test1",
        hashed_password="hashedpass",
        created_by=super_admin_user.id,
        owner_id=super_admin_user.id,
    )
    await test_user1.insert()

    test_user2 = User(
        email="test2@example.com",
        username="test2",
        hashed_password="hashedpass",
        created_by=super_admin_user.id,
        owner_id=super_admin_user.id,
    )
    await test_user2.insert()

    ids = [str(test_user1.id), str(test_user2.id)]

    # Act
    response = client.post(
        "/admin/User/bulk-delete",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True
    assert data["deleted_count"] == 2

    # Verify both users were soft deleted
    deleted1 = await User.find_one(User.id == test_user1.id)
    deleted2 = await User.find_one(User.id == test_user2.id)
    assert deleted1 is not None and deleted1.is_active is False
    assert deleted2 is not None and deleted2.is_active is False


@pytest.mark.integration
async def test_bulk_delete_with_public_ids(
    client, admin_user, super_admin_token, registered_user_model
):
    """Test bulk delete using public_ids."""
    # Arrange
    ids = [str(admin_user.public_id)]

    # Act
    response = client.post(
        "/admin/User/bulk-delete",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["deleted_count"] == 1


@pytest.mark.integration
async def test_bulk_delete_no_items(
    client, super_admin_token, registered_user_model
):
    """Test bulk delete with no matching items."""
    # Arrange
    ids = ["nonexistent-id"]

    # Act
    response = client.post(
        "/admin/User/bulk-delete",
        json={"ids": ids},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
async def test_bulk_actions_model_not_found(client, super_admin_token):
    """Test bulk actions with non-existent model."""
    # Act - Export
    export_response = client.post(
        "/admin/NonExistentModel/bulk-export",
        json={"ids": ["123"]},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert export_response.status_code == status.HTTP_404_NOT_FOUND

    # Act - Delete
    delete_response = client.post(
        "/admin/NonExistentModel/bulk-delete",
        json={"ids": ["123"]},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert delete_response.status_code == status.HTTP_404_NOT_FOUND
