"""
DTO Generator for kifekwa framework.

This module provides automatic DTO (Data Transfer Object) generation from
registered models. It scans the ModelRegistry and generates Pydantic schemas
for CRUD operations based on model configurations and field visibility rules.
"""

from __future__ import annotations

from app.schemas.generator.class_generator import DTOGenerator
from app.schemas.generator.config import DTOConfig
from app.schemas.generator.metadata import ModelMetadata, PaginationMetadata

__all__ = [
    "DTOConfig",
    "DTOGenerator",
    "ModelMetadata",
    "PaginationMetadata",
]
