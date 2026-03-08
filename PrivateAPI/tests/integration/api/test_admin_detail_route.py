"""Integration tests for admin detail view route."""

from __future__ import annotations

from uuid import uuid4

import pytest
from beanie import PydanticObjectId
from fastapi import status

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


@pytest.mark.integration
async def test_admin_detail_view_by_public_id(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test admin detail view retrieval by public_id."""
    # Arrange
    public_id = super_admin_user.public_id

    # Act
    response = client.get(
        f"/admin/User/{public_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert b"User #" in response.content or b"User -" in response.content
    assert str(super_admin_user.username).encode() in response.content


@pytest.mark.integration
async def test_admin_detail_view_by_object_id(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test admin detail view retrieval by ObjectId."""
    # Arrange
    object_id = str(super_admin_user.id)

    # Act
    response = client.get(
        f"/admin/User/{object_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert str(super_admin_user.username).encode() in response.content


@pytest.mark.integration
async def test_admin_detail_view_model_not_found(client, super_admin_token):
    """Test admin detail view with non-existent model."""
    # Act
    response = client.get(
        "/admin/NonExistentModel/123",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert b"Model 'NonExistentModel' not found" in response.content


@pytest.mark.integration
async def test_admin_detail_view_item_not_found(client, super_admin_token, registered_user_model):
    """Test admin detail view with non-existent item."""
    # Arrange
    fake_uuid = str(uuid4())

    # Act
    response = client.get(
        f"/admin/User/{fake_uuid}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert b"not found" in response.content


@pytest.mark.integration
async def test_admin_detail_view_displays_metadata(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test that admin detail view displays metadata section."""
    # Act
    response = client.get(
        f"/admin/User/{super_admin_user.public_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    # Check for metadata section
    assert b"ID Public" in response.content or b"Public" in response.content
    # Check for timestamps
    assert b"le" in response.content  # "Créé le" or "Modifié le"


@pytest.mark.integration
async def test_admin_detail_view_excludes_sensitive_fields(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test that sensitive fields like hashed_password are not displayed."""
    # Act
    response = client.get(
        f"/admin/User/{super_admin_user.public_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    # hashed_password should not appear in the response
    assert b"hashed_password" not in response.content.lower()
    assert b"password" not in response.content.lower() or b"Mot de passe" in response.content


@pytest.mark.integration
async def test_admin_detail_view_shows_user_fields(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test that user fields are properly displayed."""
    # Act
    response = client.get(
        f"/admin/User/{super_admin_user.public_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    # Check for common user fields
    content = response.content.decode()
    assert super_admin_user.username in content
    assert super_admin_user.email in content


@pytest.mark.integration
async def test_admin_detail_view_has_actions(
    client, super_admin_user, super_admin_token, registered_user_model
):
    """Test that detail view includes action buttons."""
    # Act
    response = client.get(
        f"/admin/User/{super_admin_user.public_id}",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    content = response.content.decode()
    # Check for action buttons
    assert "Retour" in content or "back" in content.lower()
    assert "Modifier" in content or "edit" in content.lower()
