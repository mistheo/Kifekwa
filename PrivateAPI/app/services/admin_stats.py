"""Admin statistics service for aggregations and analytics."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from app.core.registry import ModelRegistry
from app.schemas.admin import GlobalStats, ModelStats

if TYPE_CHECKING:
    from beanie import Document


class AdminStatsService:
    """
    Service for generating admin statistics and analytics.

    This service provides methods to calculate various statistics
    across all models or for specific models.
    """

    def __init__(self) -> None:
        """Initialize the stats service."""
        self.registry = ModelRegistry()

    async def get_global_stats(self) -> GlobalStats:
        """
        Get global statistics across all registered models.

        Returns
        -------
        GlobalStats
            Global statistics summary.

        Examples
        --------
        >>> service = AdminStatsService()
        >>> stats = await service.get_global_stats()
        >>> print(stats.total_documents)
        150
        """
        models = self.registry.get_all_configs()

        total_documents = 0
        total_active = 0
        total_deleted = 0
        created_today = 0
        created_this_week = 0
        created_this_month = 0
        models_breakdown: dict[str, int] = {}

        # Calculate time boundaries
        now = datetime.now(UTC)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - timedelta(days=7)
        month_start = now - timedelta(days=30)

        for model_name, model_config in models.items():
            model_class = model_config.model_class

            # Total count
            count = await model_class.count()  # type: ignore[attr-defined]
            total_documents += count
            models_breakdown[model_name] = count

            # Active/deleted counts
            active = await model_class.find({"is_active": True}).count()  # type: ignore[attr-defined]
            deleted = await model_class.find({"is_active": False}).count()  # type: ignore[attr-defined]
            total_active += active
            total_deleted += deleted

            # Time-based counts
            today_count = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": today_start}}
            ).count()
            created_today += today_count

            week_count = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": week_start}}
            ).count()
            created_this_week += week_count

            month_count = await model_class.find(  # type: ignore[attr-defined]
                {"created_at": {"$gte": month_start}}
            ).count()
            created_this_month += month_count

        return GlobalStats(
            total_models=len(models),
            total_documents=total_documents,
            total_active=total_active,
            total_deleted=total_deleted,
            created_today=created_today,
            created_this_week=created_this_week,
            created_this_month=created_this_month,
            models_breakdown=models_breakdown,
        )

    async def get_model_stats(self, model_name: str) -> ModelStats:
        """
        Get detailed statistics for a specific model.

        Parameters
        ----------
        model_name : str
            Name of the model to get stats for.

        Returns
        -------
        ModelStats
            Detailed model statistics.

        Raises
        ------
        ValueError
            If model is not found in registry.

        Examples
        --------
        >>> service = AdminStatsService()
        >>> stats = await service.get_model_stats("User")
        >>> print(stats.total_count)
        42
        """
        model_config = self.registry.get_model_config(model_name)

        if not model_config:
            msg = f"Model '{model_name}' not found in registry"
            raise ValueError(msg)

        model_class = model_config.model_class

        # Calculate time boundaries
        now = datetime.now(UTC)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - timedelta(days=7)
        month_start = now - timedelta(days=30)
        yesterday_start = today_start - timedelta(days=1)

        # Basic counts
        total_count = await model_class.count()  # type: ignore[attr-defined]
        active_count = await model_class.find({"is_active": True}).count()  # type: ignore[attr-defined]
        deleted_count = await model_class.find({"is_active": False}).count()  # type: ignore[attr-defined]

        # Time-based counts
        created_today = await model_class.find({"created_at": {"$gte": today_start}}).count()  # type: ignore[attr-defined]
        created_this_week = await model_class.find({"created_at": {"$gte": week_start}}).count()  # type: ignore[attr-defined]
        created_this_month = await model_class.find({"created_at": {"$gte": month_start}}).count()  # type: ignore[attr-defined]

        # Yesterday's count for growth rate
        created_yesterday = await model_class.find(  # type: ignore[attr-defined]
            {"created_at": {"$gte": yesterday_start, "$lt": today_start}}
        ).count()

        # Last timestamps
        last_created_doc = (
            await model_class.find()  # type: ignore[attr-defined]
            .sort("-created_at")
            .limit(1)
            .to_list()
        )
        last_created_at = last_created_doc[0].created_at if last_created_doc else None

        last_updated_doc = (
            await model_class.find()  # type: ignore[attr-defined]
            .sort("-updated_at")
            .limit(1)
            .to_list()
        )
        last_updated_at = last_updated_doc[0].updated_at if last_updated_doc else None

        # Calculate growth rates
        growth_rate = {}
        if created_yesterday > 0:
            growth_rate["daily"] = ((created_today - created_yesterday) / created_yesterday) * 100
        else:
            growth_rate["daily"] = 100.0 if created_today > 0 else 0.0

        # Field aggregations (model-specific)
        field_aggregations = await self._get_field_aggregations(model_class, model_name)

        return ModelStats(
            model_name=model_name,
            total_count=total_count,
            active_count=active_count,
            deleted_count=deleted_count,
            created_today=created_today,
            created_this_week=created_this_week,
            created_this_month=created_this_month,
            last_created_at=last_created_at,
            last_updated_at=last_updated_at,
            field_aggregations=field_aggregations,
            growth_rate=growth_rate,
        )

    async def _get_field_aggregations(
        self, model_class: type[Document], model_name: str
    ) -> dict[str, Any]:
        """
        Get aggregations for specific fields based on model type.

        Parameters
        ----------
        model_class : type[Document]
            The model class to aggregate.
        model_name : str
            Name of the model.

        Returns
        -------
        dict[str, Any]
            Field aggregations (e.g., count by role, status, etc.).
        """
        aggregations: dict[str, Any] = {}

        # Common aggregations for User model
        if model_name == "User":
            # Aggregate by role using pymongo collection directly
            pipeline: list[dict[str, Any]] = [
                {"$group": {"_id": "$role", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}},
            ]
            collection = model_class.get_pymongo_collection()  # type: ignore[attr-defined]
            cursor = await collection.aggregate(pipeline)
            results = await cursor.to_list(length=None)
            aggregations["by_role"] = {item["_id"]: item["count"] for item in results}

            # Email verification status
            verified_count = await model_class.find({"email_verified": True}).count()  # type: ignore[attr-defined]
            unverified_count = await model_class.find({"email_verified": False}).count()  # type: ignore[attr-defined]
            aggregations["email_verification"] = {
                "verified": verified_count,
                "unverified": unverified_count,
            }

        # Add more model-specific aggregations here as needed

        return aggregations
