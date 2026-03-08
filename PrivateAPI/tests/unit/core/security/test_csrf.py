"""Unit tests for CSRF protection."""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from starlette.datastructures import Headers
from unittest.mock import MagicMock

from app.core.security.csrf import (
    generate_csrf_token,
    validate_csrf_token,
    require_csrf_token,
    get_csrf_token,
)


@pytest.mark.unit
def test_generate_csrf_token():
    """Test CSRF token generation."""
    # Act
    token1 = generate_csrf_token("session_1")
    token2 = generate_csrf_token("session_2")

    # Assert
    assert len(token1) > 32  # Should be a long random string
    assert len(token2) > 32
    assert token1 != token2  # Different sessions get different tokens


@pytest.mark.unit
def test_validate_csrf_token_valid():
    """Test CSRF token validation with valid token."""
    # Arrange
    session_id = "test_session"
    token = generate_csrf_token(session_id)

    # Act
    is_valid = validate_csrf_token(session_id, token)

    # Assert
    assert is_valid is True


@pytest.mark.unit
def test_validate_csrf_token_invalid():
    """Test CSRF token validation with invalid token."""
    # Arrange
    session_id = "test_session"
    generate_csrf_token(session_id)

    # Act
    is_valid = validate_csrf_token(session_id, "invalid_token")

    # Assert
    assert is_valid is False


@pytest.mark.unit
def test_validate_csrf_token_wrong_session():
    """Test CSRF token validation with wrong session."""
    # Arrange
    token = generate_csrf_token("session_1")

    # Act
    is_valid = validate_csrf_token("session_2", token)

    # Assert
    assert is_valid is False


@pytest.mark.unit
def test_validate_csrf_token_nonexistent_session():
    """Test CSRF token validation with non-existent session."""
    # Act
    is_valid = validate_csrf_token("nonexistent", "some_token")

    # Assert
    assert is_valid is False


@pytest.mark.unit
def test_require_csrf_token_valid():
    """Test require_csrf_token with valid token."""
    # Arrange
    request = MagicMock()
    request.client.host = "127.0.0.1"
    request.headers.get.return_value = "test-agent"

    session_id = "127.0.0.1:test-agent"
    token = generate_csrf_token(session_id)

    # Act & Assert - Should not raise
    require_csrf_token(request, token)


@pytest.mark.unit
def test_require_csrf_token_invalid():
    """Test require_csrf_token with invalid token."""
    # Arrange
    request = MagicMock()
    request.client.host = "127.0.0.1"
    request.headers.get.return_value = "test-agent"

    generate_csrf_token("127.0.0.1:test-agent")

    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        require_csrf_token(request, "invalid_token")

    assert exc_info.value.status_code == 403
    assert "invalid or expired" in exc_info.value.detail.lower()


@pytest.mark.unit
def test_require_csrf_token_missing():
    """Test require_csrf_token with missing token."""
    # Arrange
    request = MagicMock()
    request.headers.get.return_value = None

    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        require_csrf_token(request, None)

    assert exc_info.value.status_code == 403
    assert "missing" in exc_info.value.detail.lower()


@pytest.mark.unit
def test_require_csrf_token_from_header():
    """Test require_csrf_token gets token from header."""
    # Arrange
    request = MagicMock()
    request.client.host = "127.0.0.1"

    session_id = "127.0.0.1:test-agent"
    token = generate_csrf_token(session_id)

    request.headers.get.side_effect = lambda key: token if key == "X-CSRF-Token" else "test-agent"

    # Act & Assert - Should not raise
    require_csrf_token(request, None)


@pytest.mark.unit
def test_get_csrf_token():
    """Test get_csrf_token generates or retrieves token."""
    # Arrange
    request = MagicMock()
    request.client.host = "127.0.0.1"
    request.headers.get.return_value = "test-agent"
    request.state = MagicMock()
    request.state.user_id = None

    # Act
    token1 = get_csrf_token(request)
    token2 = get_csrf_token(request)

    # Assert
    assert len(token1) > 32
    assert token1 == token2  # Same session should get same token


@pytest.mark.unit
def test_get_csrf_token_with_user_id():
    """Test get_csrf_token uses user_id from request state."""
    # Arrange
    request = MagicMock()
    request.state.user_id = "user_123"

    # Act
    token = get_csrf_token(request)

    # Assert
    assert len(token) > 32
    # Verify it's stored under user_id
    assert validate_csrf_token("user_123", token)
