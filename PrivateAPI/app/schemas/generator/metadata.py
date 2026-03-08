"""Metadata classes for DTO generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic.fields import FieldInfo

    from app.core.registry import FieldVisibilityConfig


@dataclass
class ModelMetadata:
    """
    Metadata extracted from a registered model.

    This dataclass contains all relevant information about a model needed
    for DTO generation, including field definitions, visibility rules, and
    validators.

    Attributes
    ----------
    model_name : str
        Name of the model class.
    model_class : type
        The actual model class.
    table_name : str
        Database table/collection name.
    fields : dict[str, FieldInfo]
        Pydantic field definitions from model_fields.
    field_visibility : FieldVisibilityConfig | None
        Field visibility configuration for access levels.
    searchable_fields : list[str]
        Fields that can be used in search queries.
    filterable_fields : list[str]
        Fields that can be filtered.
    sortable_fields : list[str]
        Fields that can be sorted.
    validators : dict[str, list[Callable]]
        Custom validators by field name.
    soft_delete : bool
        Whether soft delete is enabled for this model.

    Examples
    --------
    >>> metadata = ModelMetadata(
    ...     model_name="User",
    ...     model_class=User,
    ...     table_name="users",
    ...     fields=User.model_fields,
    ...     field_visibility=FieldVisibilityConfig(public=["id", "username"]),
    ... )
    >>> "email" in metadata.fields
    True
    """

    model_name: str
    model_class: type
    table_name: str
    fields: dict[str, FieldInfo]
    field_visibility: FieldVisibilityConfig | None = None
    searchable_fields: list[str] = field(default_factory=list)
    filterable_fields: list[str] = field(default_factory=list)
    sortable_fields: list[str] = field(default_factory=list)
    validators: dict[str, list[Callable]] = field(default_factory=dict)
    soft_delete: bool = True


class PaginationMetadata(BaseModel):
    """
    Metadata for paginated list responses.

    Contains information about the current page, total items, and pagination.

    Attributes
    ----------
    total : int
        Total number of items across all pages.
    page : int
        Current page number (1-indexed).
    limit : int
        Number of items per page.
    pages : int
        Total number of pages.

    Examples
    --------
    >>> metadata = PaginationMetadata(total=100, page=1, limit=10, pages=10)
    >>> metadata.total
    100
    """

    total: int = Field(description="Total number of items", examples=[100])
    page: int = Field(description="Current page number (1-indexed)", examples=[1])
    limit: int = Field(description="Number of items per page", examples=[10])
    pages: int = Field(description="Total number of pages", examples=[10])
