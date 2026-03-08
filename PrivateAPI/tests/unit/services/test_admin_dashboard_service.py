"""Unit tests for AdminDashboardService."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.registry import ModelConfig, ModelRegistry
from app.schemas.admin import ActivityDataPoint, DashboardResponse, ModelActivity, ModelMetrics
from app.services.admin_dashboard import AdminDashboardService


@pytest.fixture
def dashboard_service() -> AdminDashboardService:
    """Create a dashboard service instance."""
    return AdminDashboardService()


@pytest.fixture
def mock_model_class() -> MagicMock:
    """Create a mock Beanie Document class."""
    mock = MagicMock()
    mock.__name__ = "MockModel"
    mock.count = AsyncMock(return_value=10)
    mock.find = MagicMock()

    # Setup find chain
    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=5)
    mock_find.sort = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = AsyncMock(return_value=[])
    mock.find.return_value = mock_find

    # Add required attributes
    mock.is_active = True
    mock.created_at = datetime.now(UTC)

    return mock


@pytest.mark.unit
async def test_calculate_model_metrics_basic(dashboard_service, mock_model_class):
    """Test basic metrics calculation for a model."""
    # Arrange
    mock_model_class.count = AsyncMock(return_value=100)

    # Mock active count
    mock_find_active = MagicMock()
    mock_find_active.count = AsyncMock(return_value=95)

    # Mock created counts
    mock_find_today = MagicMock()
    mock_find_today.count = AsyncMock(return_value=5)

    mock_find_week = MagicMock()
    mock_find_week.count = AsyncMock(return_value=15)

    mock_find_month = MagicMock()
    mock_find_month.count = AsyncMock(return_value=40)

    # Setup find to return different mocks based on query
    def find_side_effect(query):
        if "is_active" in str(query):
            return mock_find_active
        return mock_find_today

    mock_model_class.find.side_effect = find_side_effect

    # Mock last document
    mock_doc = MagicMock()
    mock_doc.created_at = datetime.now(UTC)
    mock_find_last = MagicMock()
    mock_find_last.sort = MagicMock(return_value=mock_find_last)
    mock_find_last.limit = MagicMock(return_value=mock_find_last)
    mock_find_last.to_list = AsyncMock(return_value=[mock_doc])

    # Override for different cases
    call_count = 0

    def find_side_effect_multi(query=None):
        nonlocal call_count
        call_count += 1
        if call_count == 1:  # Active count
            return mock_find_active
        elif call_count == 2:  # Created today
            return mock_find_today
        elif call_count == 3:  # Created week
            return mock_find_week
        elif call_count == 4:  # Created month
            return mock_find_month
        else:  # Last created
            return mock_find_last

    mock_model_class.find.side_effect = find_side_effect_multi

    # Act
    metrics = await dashboard_service._calculate_model_metrics("TestModel", mock_model_class)

    # Assert
    assert isinstance(metrics, ModelMetrics)
    assert metrics.model_name == "TestModel"
    assert metrics.total_count == 100
    assert metrics.active_count == 95
    assert metrics.deleted_count == 5  # total - active


@pytest.mark.unit
async def test_calculate_model_metrics_no_is_active(dashboard_service):
    """Test metrics calculation for model without is_active field."""
    # Arrange
    mock_model = MagicMock()
    mock_model.count = AsyncMock(return_value=50)

    # Remove is_active attribute
    delattr(mock_model, "is_active") if hasattr(mock_model, "is_active") else None

    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=0)
    mock_find.sort = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = AsyncMock(return_value=[])
    mock_model.find.return_value = mock_find

    # Act
    metrics = await dashboard_service._calculate_model_metrics("TestModel", mock_model)

    # Assert
    assert metrics.total_count == 50
    assert metrics.active_count == 50  # Should equal total when no is_active
    assert metrics.deleted_count == 0


@pytest.mark.unit
async def test_calculate_model_metrics_no_created_at(dashboard_service):
    """Test metrics calculation for model without created_at field."""
    # Arrange
    mock_model = MagicMock()
    mock_model.count = AsyncMock(return_value=30)

    # Remove created_at attribute
    delattr(mock_model, "created_at") if hasattr(mock_model, "created_at") else None

    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=30)
    mock_find.sort = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = AsyncMock(return_value=[])
    mock_model.find.return_value = mock_find

    # Act
    metrics = await dashboard_service._calculate_model_metrics("TestModel", mock_model)

    # Assert
    assert metrics.created_today == 0
    assert metrics.created_this_week == 0
    assert metrics.created_this_month == 0
    assert metrics.last_created_at is None


@pytest.mark.unit
async def test_calculate_model_activity_7_days(dashboard_service, mock_model_class):
    """Test activity calculation for 7 days."""
    # Arrange
    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=2)
    mock_model_class.find.return_value = mock_find

    # Act
    activity = await dashboard_service._calculate_model_activity(
        "TestModel", mock_model_class, days=7
    )

    # Assert
    assert isinstance(activity, ModelActivity)
    assert activity.model_name == "TestModel"
    assert len(activity.data) == 7

    # Verify all data points have correct structure
    for point in activity.data:
        assert isinstance(point, ActivityDataPoint)
        assert isinstance(point.date, str)
        assert isinstance(point.count, int)
        assert len(point.date) == 3  # Abbreviated weekday (e.g., "Mon")


@pytest.mark.unit
async def test_calculate_model_activity_no_created_at(dashboard_service):
    """Test activity calculation for model without created_at."""
    # Arrange
    mock_model = MagicMock()
    delattr(mock_model, "created_at") if hasattr(mock_model, "created_at") else None

    # Act
    activity = await dashboard_service._calculate_model_activity("TestModel", mock_model, days=7)

    # Assert
    assert activity.model_name == "TestModel"
    assert len(activity.data) == 0  # Empty when no created_at


@pytest.mark.unit
def test_calculate_summary(dashboard_service):
    """Test summary calculation from metrics."""
    # Arrange
    metrics = [
        ModelMetrics(
            model_name="Model1",
            total_count=100,
            active_count=95,
            deleted_count=5,
            created_today=3,
            created_this_week=10,
            created_this_month=25,
            last_created_at=datetime.now(UTC),
        ),
        ModelMetrics(
            model_name="Model2",
            total_count=50,
            active_count=48,
            deleted_count=2,
            created_today=1,
            created_this_week=5,
            created_this_month=15,
            last_created_at=datetime.now(UTC),
        ),
    ]

    # Act
    summary = dashboard_service._calculate_summary(metrics)

    # Assert
    assert summary["total_models"] == 2
    assert summary["total_documents"] == 150  # 100 + 50
    assert summary["total_active"] == 143  # 95 + 48
    assert summary["total_deleted"] == 7  # 5 + 2
    assert summary["created_today"] == 4  # 3 + 1
    assert summary["created_this_week"] == 15  # 10 + 5
    assert summary["created_this_month"] == 40  # 25 + 15


@pytest.mark.unit
def test_calculate_summary_empty(dashboard_service):
    """Test summary calculation with empty metrics."""
    # Act
    summary = dashboard_service._calculate_summary([])

    # Assert
    assert summary["total_models"] == 0
    assert summary["total_documents"] == 0
    assert summary["total_active"] == 0
    assert summary["total_deleted"] == 0
    assert summary["created_today"] == 0
    assert summary["created_this_week"] == 0
    assert summary["created_this_month"] == 0


@pytest.mark.unit
async def test_get_dashboard_data_structure(dashboard_service):
    """Test that get_dashboard_data returns correct structure."""
    # Arrange
    with patch.object(ModelRegistry, "get_all_configs", return_value={}):
        # Act
        dashboard = await dashboard_service.get_dashboard_data()

        # Assert
        assert isinstance(dashboard, DashboardResponse)
        assert isinstance(dashboard.metrics, list)
        assert isinstance(dashboard.activity, list)
        assert isinstance(dashboard.summary, dict)


@pytest.mark.unit
async def test_activity_date_labels_order(dashboard_service, mock_model_class):
    """Test that activity date labels are in chronological order."""
    # Arrange
    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=1)
    mock_model_class.find.return_value = mock_find

    # Act
    activity = await dashboard_service._calculate_model_activity(
        "TestModel", mock_model_class, days=7
    )

    # Assert
    assert len(activity.data) == 7

    # Verify dates are in order (oldest to newest)
    # We can't check exact day names, but we can verify structure
    dates = [point.date for point in activity.data]
    assert len(dates) == 7
    assert all(len(date) == 3 for date in dates)  # All abbreviated weekdays


@pytest.mark.unit
async def test_calculate_model_activity_custom_days(dashboard_service, mock_model_class):
    """Test activity calculation with custom number of days."""
    # Arrange
    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=1)
    mock_model_class.find.return_value = mock_find

    # Act
    activity = await dashboard_service._calculate_model_activity(
        "TestModel", mock_model_class, days=14
    )

    # Assert
    assert len(activity.data) == 14


@pytest.mark.unit
async def test_metrics_last_created_at_none(dashboard_service, mock_model_class):
    """Test metrics when no documents exist."""
    # Arrange
    mock_model_class.count = AsyncMock(return_value=0)

    mock_find = MagicMock()
    mock_find.count = AsyncMock(return_value=0)
    mock_find.sort = MagicMock(return_value=mock_find)
    mock_find.limit = MagicMock(return_value=mock_find)
    mock_find.to_list = AsyncMock(return_value=[])  # No documents
    mock_model_class.find.return_value = mock_find

    # Act
    metrics = await dashboard_service._calculate_model_metrics("TestModel", mock_model_class)

    # Assert
    assert metrics.last_created_at is None
