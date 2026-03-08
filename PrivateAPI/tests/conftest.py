"""
Pytest configuration and fixtures for kifekwa tests.

This module provides test fixtures and configuration for unit, integration,
and e2e tests. Fixtures are organized in the fixtures/ directory and
automatically imported here.
"""

import asyncio
from typing import Any

import pytest

# Import fixtures from dedicated modules
# This allows pytest to discover them automatically
pytest_plugins = [
    "tests.fixtures.database",
    "tests.fixtures.users",
]


# ==========================================================================
# PYTEST CONFIGURATION
# ==========================================================================


def pytest_configure(config: Any) -> None:
    """Configure pytest markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "e2e: End-to-end tests")
    config.addinivalue_line("markers", "slow: Slow running tests")


# ==========================================================================
# EVENT LOOP
# ==========================================================================


@pytest.fixture(scope="session")
def event_loop() -> Any:
    """
    Create an event loop for async tests.

    This fixture provides a session-scoped event loop for all async tests.
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
