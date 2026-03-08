"""
Shared fixtures for @crud_model decorator tests.
"""

from __future__ import annotations

import pytest

from app.core.registry import ModelRegistry


# Mock base class for testing
class MockDocument:
    """Mock base document class for testing."""


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()
