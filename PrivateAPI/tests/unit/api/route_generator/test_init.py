"""
Unit tests for RouteGenerator initialization.

Tests basic initialization and representation of RouteGenerator.
"""

from __future__ import annotations

import pytest

from app.api.generator import RouteGenerator


@pytest.mark.unit
class TestRouteGeneratorInit:
    """Test RouteGenerator initialization."""

    def test_init_creates_instance(self) -> None:
        """Test that RouteGenerator can be instantiated."""
        generator = RouteGenerator()
        assert isinstance(generator, RouteGenerator)
        assert generator._registry is not None
        assert generator._dto_generator is not None

    def test_repr(self, generator: RouteGenerator) -> None:
        """Test string representation."""
        repr_str = repr(generator)
        assert "RouteGenerator" in repr_str
        assert "registered_models" in repr_str
