"""Admin UI schemas for dashboard and metrics."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ModelMetrics(BaseModel):
    """
    Metrics for a single model.

    Attributes
    ----------
    model_name : str
        Name of the model (e.g., 'User', 'Article').
    total_count : int
        Total number of documents.
    active_count : int
        Number of active documents (is_active=True).
    deleted_count : int
        Number of soft-deleted documents (is_active=False).
    created_today : int
        Number of documents created today.
    created_this_week : int
        Number of documents created in the last 7 days.
    created_this_month : int
        Number of documents created in the last 30 days.
    last_created_at : datetime | None
        Timestamp of the most recently created document.
    """

    model_name: str = Field(..., description="Name of the model")
    total_count: int = Field(..., description="Total number of documents")
    active_count: int = Field(..., description="Number of active documents")
    deleted_count: int = Field(..., description="Number of deleted documents")
    created_today: int = Field(..., description="Documents created today")
    created_this_week: int = Field(..., description="Documents created this week")
    created_this_month: int = Field(..., description="Documents created this month")
    last_created_at: datetime | None = Field(None, description="Most recent creation timestamp")


class ActivityDataPoint(BaseModel):
    """
    Single data point for activity charts.

    Attributes
    ----------
    date : str
        Date label (e.g., '2025-01-15', 'Mon', 'Jan').
    count : int
        Number of items created on this date.
    """

    date: str = Field(..., description="Date label")
    count: int = Field(..., description="Count of items")


class ModelActivity(BaseModel):
    """
    Activity data for a single model.

    Attributes
    ----------
    model_name : str
        Name of the model.
    data : list[ActivityDataPoint]
        Time series data points.
    """

    model_name: str = Field(..., description="Name of the model")
    data: list[ActivityDataPoint] = Field(..., description="Activity data points")


class DashboardResponse(BaseModel):
    """
    Complete dashboard data response.

    Attributes
    ----------
    metrics : list[ModelMetrics]
        Metrics for each registered model.
    activity : list[ModelActivity]
        Activity charts data for each model.
    summary : dict[str, Any]
        Overall summary statistics.
    """

    metrics: list[ModelMetrics] = Field(..., description="Metrics by model")
    activity: list[ModelActivity] = Field(..., description="Activity data by model")
    summary: dict[str, Any] = Field(..., description="Overall summary")


class GlobalStats(BaseModel):
    """
    Global statistics across all models.

    Attributes
    ----------
    total_models : int
        Number of registered models.
    total_documents : int
        Total documents across all models.
    total_active : int
        Total active documents.
    total_deleted : int
        Total soft-deleted documents.
    created_today : int
        Total documents created today.
    created_this_week : int
        Total documents created this week.
    created_this_month : int
        Total documents created this month.
    models_breakdown : dict[str, int]
        Document count per model.
    """

    total_models: int = Field(..., description="Number of registered models")
    total_documents: int = Field(..., description="Total documents")
    total_active: int = Field(..., description="Total active documents")
    total_deleted: int = Field(..., description="Total deleted documents")
    created_today: int = Field(..., description="Created today")
    created_this_week: int = Field(..., description="Created this week")
    created_this_month: int = Field(..., description="Created this month")
    models_breakdown: dict[str, int] = Field(..., description="Count per model")


class ModelStats(BaseModel):
    """
    Detailed statistics for a specific model.

    Attributes
    ----------
    model_name : str
        Name of the model.
    total_count : int
        Total number of documents.
    active_count : int
        Number of active documents.
    deleted_count : int
        Number of deleted documents.
    created_today : int
        Documents created today.
    created_this_week : int
        Documents created this week.
    created_this_month : int
        Documents created this month.
    last_created_at : datetime | None
        Most recent creation timestamp.
    last_updated_at : datetime | None
        Most recent update timestamp.
    field_aggregations : dict[str, Any]
        Aggregations by field (e.g., count by status, role, etc.).
    growth_rate : dict[str, float]
        Growth percentage (daily, weekly, monthly).
    """

    model_name: str = Field(..., description="Model name")
    total_count: int = Field(..., description="Total documents")
    active_count: int = Field(..., description="Active documents")
    deleted_count: int = Field(..., description="Deleted documents")
    created_today: int = Field(..., description="Created today")
    created_this_week: int = Field(..., description="Created this week")
    created_this_month: int = Field(..., description="Created this month")
    last_created_at: datetime | None = Field(None, description="Last creation time")
    last_updated_at: datetime | None = Field(None, description="Last update time")
    field_aggregations: dict[str, Any] = Field(
        default_factory=dict, description="Field aggregations"
    )
    growth_rate: dict[str, float] = Field(default_factory=dict, description="Growth percentages")
