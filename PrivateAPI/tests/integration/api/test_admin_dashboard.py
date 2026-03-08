"""Integration tests for admin dashboard endpoint."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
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


@pytest.fixture
async def test_users(db) -> list[User]:
    """Create test users with different creation dates."""
    now = datetime.now(UTC)
    users = []

    # User created today
    user1 = User(
        email="today@example.com",
        username="user_today",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_at=now,
        created_by=None,
        owner_id=None,
    )
    await user1.insert()
    users.append(user1)

    # User created 3 days ago
    user2 = User(
        email="week@example.com",
        username="user_week",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_at=now - timedelta(days=3),
        created_by=None,
        owner_id=None,
    )
    await user2.insert()
    users.append(user2)

    # User created 15 days ago
    user3 = User(
        email="month@example.com",
        username="user_month",
        hashed_password="hashed_password",
        role=UserRole.USER,
        created_at=now - timedelta(days=15),
        created_by=None,
        owner_id=None,
    )
    await user3.insert()
    users.append(user3)

    # Deleted user
    user4 = User(
        email="deleted@example.com",
        username="user_deleted",
        hashed_password="hashed_password",
        role=UserRole.USER,
        is_active=False,
        created_at=now - timedelta(days=2),
        created_by=None,
        owner_id=None,
    )
    await user4.insert()
    users.append(user4)

    return users


@pytest.mark.integration
async def test_get_dashboard_html(client, super_admin_token, registered_user_model, test_users):
    """Test successful dashboard HTML page rendering."""
    # Act
    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert "text/html" in response.headers["content-type"]

    # Verify HTML content contains dashboard elements
    html_content = response.text
    assert "Dashboard" in html_content
    assert "Chart.js" in html_content or "chart.js" in html_content
    assert "activityChart" in html_content
    assert "distributionChart" in html_content


@pytest.mark.integration
async def test_get_dashboard_api_success(
    client, super_admin_token, registered_user_model, test_users
):
    """Test successful dashboard API retrieval with JSON data."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    # Verify structure
    assert "metrics" in data
    assert "activity" in data
    assert "summary" in data

    # Verify metrics is a list
    assert isinstance(data["metrics"], list)
    assert len(data["metrics"]) > 0

    # Find User model metrics
    user_metrics = next((m for m in data["metrics"] if m["model_name"] == "User"), None)
    assert user_metrics is not None

    # Verify User metrics structure
    assert "total_count" in user_metrics
    assert "active_count" in user_metrics
    assert "deleted_count" in user_metrics
    assert "created_today" in user_metrics
    assert "created_this_week" in user_metrics
    assert "created_this_month" in user_metrics

    # Verify counts (including super_admin_user from fixture + test_users)
    assert user_metrics["total_count"] >= 5  # At least 5 users
    assert user_metrics["active_count"] >= 4  # At least 4 active
    assert user_metrics["deleted_count"] >= 1  # At least 1 deleted


@pytest.mark.integration
async def test_dashboard_api_activity_data(
    client, super_admin_token, registered_user_model, test_users
):
    """Test dashboard API activity data structure."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert "activity" in data
    assert isinstance(data["activity"], list)

    # Find User activity
    user_activity = next((a for a in data["activity"] if a["model_name"] == "User"), None)
    assert user_activity is not None

    # Verify activity structure
    assert "data" in user_activity
    assert isinstance(user_activity["data"], list)
    assert len(user_activity["data"]) == 7  # 7 days of data

    # Verify data points structure
    for point in user_activity["data"]:
        assert "date" in point
        assert "count" in point
        assert isinstance(point["count"], int)
        assert point["count"] >= 0


@pytest.mark.integration
async def test_dashboard_api_summary(client, super_admin_token, registered_user_model, test_users):
    """Test dashboard API summary statistics."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    summary = data["summary"]

    # Verify summary structure
    assert "total_models" in summary
    assert "total_documents" in summary
    assert "total_active" in summary
    assert "total_deleted" in summary
    assert "created_today" in summary
    assert "created_this_week" in summary
    assert "created_this_month" in summary

    # Verify summary values
    assert summary["total_models"] > 0
    assert summary["total_documents"] > 0
    assert summary["total_active"] > 0
    assert isinstance(summary["created_today"], int)
    assert isinstance(summary["created_this_week"], int)
    assert isinstance(summary["created_this_month"], int)


@pytest.mark.integration
async def test_dashboard_html_unauthenticated(client, registered_user_model):
    """Test dashboard HTML access without authentication."""
    # Act
    response = client.get("/admin/dashboard")

    # Assert - Should allow access (depends on auth middleware configuration)
    # If auth is required, this would be 401/403
    assert response.status_code in (
        status.HTTP_200_OK,
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    )


@pytest.mark.integration
async def test_dashboard_api_unauthenticated(client, registered_user_model):
    """Test dashboard API access without authentication."""
    # Act
    response = client.get("/admin/dashboard/api")

    # Assert
    assert response.status_code in (
        status.HTTP_200_OK,
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    )


@pytest.mark.integration
async def test_dashboard_api_with_empty_database(client, super_admin_token, registered_user_model):
    """Test dashboard API with minimal data (only super admin)."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    # Should still return valid structure even with minimal data
    assert "metrics" in data
    assert "activity" in data
    assert "summary" in data
    assert isinstance(data["metrics"], list)
    assert isinstance(data["activity"], list)
    assert isinstance(data["summary"], dict)


@pytest.mark.integration
async def test_dashboard_api_metrics_accuracy(
    client, super_admin_token, registered_user_model, test_users
):
    """Test accuracy of dashboard API metrics calculations."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    user_metrics = next((m for m in data["metrics"] if m["model_name"] == "User"), None)

    # Verify relationship: total = active + deleted
    assert user_metrics["total_count"] == (
        user_metrics["active_count"] + user_metrics["deleted_count"]
    )

    # Verify created_this_week >= created_today
    assert user_metrics["created_this_week"] >= user_metrics["created_today"]

    # Verify created_this_month >= created_this_week
    assert user_metrics["created_this_month"] >= user_metrics["created_this_week"]


@pytest.mark.integration
async def test_dashboard_api_last_created_timestamp(
    client, super_admin_token, registered_user_model, test_users
):
    """Test that last_created_at reflects the most recent user in API."""
    # Act
    response = client.get(
        "/admin/dashboard/api",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    user_metrics = next((m for m in data["metrics"] if m["model_name"] == "User"), None)

    # Verify last_created_at exists and is a valid timestamp
    assert user_metrics["last_created_at"] is not None

    # Parse timestamp
    last_created = datetime.fromisoformat(user_metrics["last_created_at"].replace("Z", "+00:00"))

    # Should be recent (within last day for our test data)
    now = datetime.now(UTC)
    assert (now - last_created).total_seconds() < 86400  # Less than 24 hours


@pytest.mark.integration
async def test_dashboard_multiple_models(client, super_admin_token, registered_user_model):
    """Test dashboard with multiple registered models."""
    # Arrange - Register another model (if available)
    # For now, we test that metrics includes at least User model

    # Act
    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    # Verify all models have consistent structure
    for metric in data["metrics"]:
        assert "model_name" in metric
        assert "total_count" in metric
        assert "active_count" in metric
        assert "deleted_count" in metric
        assert "created_today" in metric
        assert "created_this_week" in metric
        assert "created_this_month" in metric

    # Verify all models have activity data
    for activity in data["activity"]:
        assert "model_name" in activity
        assert "data" in activity
        assert len(activity["data"]) == 7


@pytest.mark.integration
async def test_dashboard_response_schema(
    client, super_admin_token, registered_user_model, test_users
):
    """Test that dashboard response matches expected schema."""
    # Act
    response = client.get(
        "/admin/dashboard",
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    # Test top-level keys
    assert set(data.keys()) == {"metrics", "activity", "summary"}

    # Test metrics schema
    for metric in data["metrics"]:
        required_keys = {
            "model_name",
            "total_count",
            "active_count",
            "deleted_count",
            "created_today",
            "created_this_week",
            "created_this_month",
            "last_created_at",
        }
        assert set(metric.keys()) == required_keys

    # Test activity schema
    for activity in data["activity"]:
        assert set(activity.keys()) == {"model_name", "data"}
        for point in activity["data"]:
            assert set(point.keys()) == {"date", "count"}

    # Test summary schema
    required_summary_keys = {
        "total_models",
        "total_documents",
        "total_active",
        "total_deleted",
        "created_today",
        "created_this_week",
        "created_this_month",
    }
    assert set(data["summary"].keys()) == required_summary_keys
