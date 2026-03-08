"""Admin audit logs service for tracking model activities."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from beanie import PydanticObjectId

from app.core.registry import ModelRegistry

if TYPE_CHECKING:
    from datetime import datetime


class AuditLog:
    """Represents a single audit log entry."""

    def __init__(
        self,
        timestamp: datetime,
        model_name: str,
        action: str,
        user_id: str | None,
        document_id: str,
        details: str | None = None,
    ) -> None:
        """Initialize an audit log entry.

        Parameters
        ----------
        timestamp : datetime
            When the action occurred.
        model_name : str
            Name of the model affected.
        action : str
            Type of action (create, update, delete).
        user_id : str | None
            ID of user who performed the action.
        document_id : str
            ID of the affected document.
        details : str | None
            Additional details about the action.
        """
        self.timestamp = timestamp
        self.model_name = model_name
        self.action = action
        self.user_id = user_id
        self.document_id = document_id
        self.details = details


class AdminLogsService:
    """
    Service for collecting and filtering audit logs from all models.

    This service aggregates audit information from model lifecycle fields
    (created_by, created_at, updated_at, deleted_by, deleted_at) across
    all registered models.
    """

    def __init__(self) -> None:
        """Initialize the audit logs service."""
        self.registry = ModelRegistry()

    async def get_logs(
        self,
        model: str | None = None,
        user_id: str | None = None,
        action: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[AuditLog], int]:
        """
        Get audit logs with optional filtering.

        Parameters
        ----------
        model : str | None
            Filter by specific model name.
        user_id : str | None
            Filter by user who performed the action.
        action : str | None
            Filter by action type (create, update, delete).
        start_date : datetime | None
            Filter logs after this date.
        end_date : datetime | None
            Filter logs before this date.
        page : int
            Page number for pagination (1-indexed).
        page_size : int
            Number of logs per page.

        Returns
        -------
        tuple[list[AuditLog], int]
            Tuple of (logs list, total count).

        Examples
        --------
        >>> service = AdminLogsService()
        >>> logs, total = await service.get_logs(action="create", page=1)
        >>> for log in logs:
        ...     print(f"{log.timestamp}: {log.action} on {log.model_name}")
        """
        all_logs: list[AuditLog] = []

        # Get models to query
        models = self.registry.get_all_configs()
        if model:
            if model not in models:
                return [], 0
            models = {model: models[model]}

        # Collect logs from each model
        for model_name, model_config in models.items():
            model_class = model_config.model_class

            # Collect create logs
            if not action or action == "create":
                logs = await self._get_create_logs(
                    model_name, model_class, user_id, start_date, end_date
                )
                all_logs.extend(logs)

            # Collect update logs
            if not action or action == "update":
                logs = await self._get_update_logs(
                    model_name, model_class, user_id, start_date, end_date
                )
                all_logs.extend(logs)

            # Collect delete logs
            if not action or action == "delete":
                logs = await self._get_delete_logs(
                    model_name, model_class, user_id, start_date, end_date
                )
                all_logs.extend(logs)

        # Sort by timestamp descending (newest first)
        all_logs.sort(key=lambda x: x.timestamp, reverse=True)

        # Pagination
        total_count = len(all_logs)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_logs = all_logs[start_idx:end_idx]

        return paginated_logs, total_count

    async def _get_create_logs(
        self,
        model_name: str,
        model_class: type,
        user_id: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> list[AuditLog]:
        """Get creation logs for a model."""
        if not hasattr(model_class, "created_at"):
            return []

        query: dict[str, Any] = {}

        # Date range filter
        if start_date or end_date:
            date_filter: dict[str, Any] = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            query["created_at"] = date_filter

        # User filter
        if user_id and hasattr(model_class, "created_by"):
            try:
                query["created_by"] = PydanticObjectId(user_id)
            except Exception:
                return []

        # Query documents
        documents = await model_class.find(query).to_list()  # type: ignore[attr-defined]

        logs = []
        for doc in documents:
            created_by = None
            if hasattr(doc, "created_by") and doc.created_by:
                created_by = str(doc.created_by)

            log = AuditLog(
                timestamp=doc.created_at,
                model_name=model_name,
                action="create",
                user_id=created_by,
                document_id=str(doc.id),
                details="Document créé",
            )
            logs.append(log)

        return logs

    async def _get_update_logs(
        self,
        model_name: str,
        model_class: type,
        user_id: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> list[AuditLog]:
        """Get update logs for a model."""
        if not hasattr(model_class, "updated_at"):
            return []

        query: dict[str, Any] = {}

        # Only include documents where updated_at != created_at (actual updates)
        if hasattr(model_class, "created_at"):
            query["$expr"] = {"$ne": ["$updated_at", "$created_at"]}

        # Date range filter
        if start_date or end_date:
            date_filter: dict[str, Any] = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            query["updated_at"] = date_filter

        # For updates, we can't directly filter by user since updated_by
        # is not tracked in base model. Skip user filter for updates.

        # Query documents
        documents = await model_class.find(query).to_list()  # type: ignore[attr-defined]

        logs = []
        for doc in documents:
            # Try to get owner_id as proxy for who updated
            updated_by = None
            if hasattr(doc, "owner_id") and doc.owner_id:
                updated_by = str(doc.owner_id)

            log = AuditLog(
                timestamp=doc.updated_at,
                model_name=model_name,
                action="update",
                user_id=updated_by,
                document_id=str(doc.id),
                details="Document modifié",
            )
            logs.append(log)

        return logs

    async def _get_delete_logs(
        self,
        model_name: str,
        model_class: type,
        user_id: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> list[AuditLog]:
        """Get deletion logs for a model."""
        if not hasattr(model_class, "deleted_at"):
            return []

        query: dict[str, Any] = {"deleted_at": {"$ne": None}}

        # Date range filter
        if start_date or end_date:
            date_filter: dict[str, Any] = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            query["deleted_at"] = date_filter

        # User filter
        if user_id and hasattr(model_class, "deleted_by"):
            try:
                query["deleted_by"] = PydanticObjectId(user_id)
            except Exception:
                return []

        # Query documents
        documents = await model_class.find(query).to_list()  # type: ignore[attr-defined]

        logs = []
        for doc in documents:
            deleted_by = None
            if hasattr(doc, "deleted_by") and doc.deleted_by:
                deleted_by = str(doc.deleted_by)

            log = AuditLog(
                timestamp=doc.deleted_at,
                model_name=model_name,
                action="delete",
                user_id=deleted_by,
                document_id=str(doc.id),
                details="Document supprimé (soft delete)",
            )
            logs.append(log)

        return logs

    def get_available_models(self) -> list[str]:
        """
        Get list of all model names available for filtering.

        Returns
        -------
        list[str]
            Sorted list of model names.
        """
        models = self.registry.get_all_configs()
        return sorted(models.keys())
