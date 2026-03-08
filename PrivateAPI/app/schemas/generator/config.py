"""Configuration classes for DTO generation."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DTOConfig:
    """
    Configuration for DTO generation.

    Defines which fields to include/exclude and how to handle optional fields
    for different CRUD operations.

    Attributes
    ----------
    include_fields : list[str] | None
        Specific fields to include. None means all fields.
    exclude_fields : list[str]
        Fields to explicitly exclude from the DTO.
    optional_fields : list[str]
        Fields that should be optional (not required).
    read_only_fields : list[str]
        Fields that should be read-only (excluded from create/update).
    access_level : str | None
        Access level for field visibility filtering ("public", "users", "owner", "admin").

    Examples
    --------
    >>> config = DTOConfig(
    ...     exclude_fields=["hashed_password", "deleted_by"],
    ...     optional_fields=["bio", "avatar_url"],
    ...     access_level="public",
    ... )
    """

    include_fields: list[str] | None = None
    exclude_fields: list[str] = field(default_factory=list)
    optional_fields: list[str] = field(default_factory=list)
    read_only_fields: list[str] = field(default_factory=list)
    access_level: str | None = None
