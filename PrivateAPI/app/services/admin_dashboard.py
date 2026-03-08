"""Admin dashboard service for metrics calculation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from beanie import Document
from pymongo import DESCENDING

from app.core.registry import ModelRegistry
from app.schemas.admin import ActivityDataPoint, DashboardResponse, ModelActivity, ModelMetrics


class AdminDashboardService:
    """Service for calculating admin dashboard metrics and activity data."""

    def __init__(self) -> None:
        """Initialize the dashboard service with model registry."""
        self.registry = ModelRegistry()

    async def get_dashboard_data(self) -> DashboardResponse:
        """
        Calculate and return complete dashboard data.

        Returns
        -------
        DashboardResponse
            Complete dashboard with metrics, activity, and summary.

        Examples
        --------
        >>> service = AdminDashboardService()
        >>> dashboard = await service.get_dashboard_data()
        >>> print(dashboard.summary["total_models"])
        """
        metrics: list[ModelMetrics] = []
        activity: list[ModelActivity] = []

        # Get all registered models
        all_configs = self.registry.get_all_configs()

        # Calculate metrics for each model
        for model_name, config in all_configs.items():
            model_class = config.model_class

            # Skip if not a Beanie document
            if not issubclass(model_class, Document):
                continue

            # Calculate metrics
            model_metrics = await self._calculate_model_metrics(model_name, model_class)
            metrics.append(model_metrics)

            # Calculate activity (last 7 days)
            model_activity = await self._calculate_model_activity(model_name, model_class, days=7)
            activity.append(model_activity)

        # Calculate overall summary
        summary = self._calculate_summary(metrics)

        return DashboardResponse(metrics=metrics, activity=activity, summary=summary)

    async def _calculate_model_metrics(
        self, model_name: str, model_class: type[Document]
    ) -> ModelMetrics:
        """
        Calculate metrics for a single model.

        Parameters
        ----------
        model_name : str
            Name of the model.
        model_class : type[Document]
            The Beanie document class.

        Returns
        -------
        ModelMetrics
            Calculated metrics for the model.
        """
        now = datetime.now(UTC)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)

        # Total count
        total_count = await model_class.count()  # type: ignore[attr-defined]

        # Active count (has is_active field)
        active_count = total_count
        deleted_count = 0
        if hasattr(model_class, "is_active"):
            active_count = await model_class.find(  # type: ignore[attr-defined]
                {"is_active": True}
            ).count()
            deleted_count = total_count - active_count

        # Created today
        created_today = 0
        if hasattr(model_class, "created_at"):
            created_today = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": today_start}}
            ).count()

        # Created this week
        created_this_week = 0
        if hasattr(model_class, "created_at"):
            created_this_week = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": week_ago}}
            ).count()

        # Created this month
        created_this_month = 0
        if hasattr(model_class, "created_at"):
            created_this_month = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": month_ago}}
            ).count()

        # Last created timestamp
        last_created_at = None
        if hasattr(model_class, "created_at"):
            last_doc = (
                await model_class.find()  # type: ignore[attr-defined]
                .sort([("created_at", DESCENDING)])  # type: ignore[list-item]
                .limit(1)
                .to_list()
            )
            if last_doc:
                last_created_at = last_doc[0].created_at  # type: ignore[attr-defined]

        return ModelMetrics(
            model_name=model_name,
            total_count=total_count,
            active_count=active_count,
            deleted_count=deleted_count,
            created_today=created_today,
            created_this_week=created_this_week,
            created_this_month=created_this_month,
            last_created_at=last_created_at,
        )

    async def _calculate_model_activity(
        self, model_name: str, model_class: type[Document], days: int = 7
    ) -> ModelActivity:
        """
        Calculate activity data for a model over the last N days.

        Parameters
        ----------
        model_name : str
            Name of the model.
        model_class : type[Document]
            The Beanie document class.
        days : int, optional
            Number of days to include. Default is 7.

        Returns
        -------
        ModelActivity
            Activity data with daily counts.
        """
        now = datetime.now(UTC)
        data_points: list[ActivityDataPoint] = []

        # Check if model has created_at field
        if not hasattr(model_class, "created_at"):
            # Return empty data if no created_at field
            return ModelActivity(model_name=model_name, data=data_points)

        # Calculate daily counts for the last N days
        for i in range(days - 1, -1, -1):  # Reverse order (oldest to newest)
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)

            # Count documents created on this day
            count = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": day_start, "$lt": day_end}}
            ).count()

            # Format date label (e.g., "Mon", "Tue")
            date_label = day_start.strftime("%a")  # Abbreviated weekday name

            data_points.append(ActivityDataPoint(date=date_label, count=count))

        return ModelActivity(model_name=model_name, data=data_points)

    def _calculate_summary(self, metrics: list[ModelMetrics]) -> dict[str, Any]:
        """
        Calculate overall summary statistics.

        Parameters
        ----------
        metrics : list[ModelMetrics]
            List of model metrics.

        Returns
        -------
        dict[str, Any]
            Summary statistics.
        """
        total_documents = sum(m.total_count for m in metrics)
        total_active = sum(m.active_count for m in metrics)
        total_deleted = sum(m.deleted_count for m in metrics)
        total_created_today = sum(m.created_today for m in metrics)
        total_created_this_week = sum(m.created_this_week for m in metrics)
        total_created_this_month = sum(m.created_this_month for m in metrics)

        return {
            "total_models": len(metrics),
            "total_documents": total_documents,
            "total_active": total_active,
            "total_deleted": total_deleted,
            "created_today": total_created_today,
            "created_this_week": total_created_this_week,
            "created_this_month": total_created_this_month,
        }
