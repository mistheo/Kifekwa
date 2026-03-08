"""
Tests for DTOGenerator initialization.

This module tests the basic initialization and representation of DTOGenerator.
"""

from __future__ import annotations

import pytest

from app.schemas.generator import DTOGenerator


@pytest.mark.unit
class TestDTOGeneratorInit:
    """Test DTOGenerator initialization."""

    def test_init_creates_instance(self) -> None:
        """Test that DTOGenerator can be instantiated."""
        generator = DTOGenerator()
        assert isinstance(generator, DTOGenerator)
        assert generator._registry is not None

    def test_repr(self, generator: DTOGenerator) -> None:
        """Test string representation."""
        repr_str = repr(generator)
        assert "DTOGenerator" in repr_str
        assert "registered_models" in repr_str
