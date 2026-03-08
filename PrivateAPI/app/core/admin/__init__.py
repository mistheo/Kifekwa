"""
Admin UI generation module for kifekwa framework.

This module provides automatic Admin UI generation based on model configurations.
It generates CRUD interfaces (list, create, edit, detail views) for models with
admin_ui=True in their configuration.
"""

from __future__ import annotations

from app.core.admin.generator import AdminUIGenerator

__all__ = ["AdminUIGenerator"]
