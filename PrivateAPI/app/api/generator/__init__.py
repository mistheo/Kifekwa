"""
Route Generator for kifekwa framework.

This module provides automatic CRUD route generation from registered models.
It integrates with ModelRegistry and DTOGenerator to create complete REST APIs.
"""

from __future__ import annotations

from app.api.generator.route_generator import RouteGenerator

__all__ = ["RouteGenerator"]
