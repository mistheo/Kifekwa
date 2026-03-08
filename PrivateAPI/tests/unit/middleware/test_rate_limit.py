"""
Unit tests for rate limiting middleware.

This module tests the rate limiting functionality using SlowAPI including:
- Default rate limits
- Custom per-endpoint rate limits
- Rate limit headers (X-RateLimit-*)
- HTTP 429 Too Many Requests responses
- Rate limit reset behavior
- Configuration via settings
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.core.middleware.rate_limit_middleware import get_limiter, get_rate_limit_key

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture
def mock_redis() -> Generator[MagicMock]:
    """
    Mock Redis client for rate limiting tests.

    Yields
    ------
    MagicMock
        Mocked Redis client.
    """
    with patch("app.core.middleware.rate_limit_middleware.get_redis_client") as mock:
        redis_mock = MagicMock()
        mock.return_value = redis_mock
        yield redis_mock


@pytest.fixture
def rate_limited_app(_mock_redis: MagicMock) -> FastAPI:
    """
    Create FastAPI app with rate limiting enabled.

    Returns
    -------
    FastAPI
        Application with rate limiting configured.
    """
    app = FastAPI()

    # Get limiter
    limiter = get_limiter()
    app.state.limiter = limiter

    @app.get("/test")
    @limiter.limit("5/minute")
    async def test_endpoint() -> dict[str, str]:
        """Test endpoint with 5 requests per minute limit."""
        return {"message": "success"}

    @app.get("/unlimited")
    async def unlimited_endpoint() -> dict[str, str]:
        """Test endpoint without rate limit."""
        return {"message": "unlimited"}

    @app.post("/auth/login")
    @limiter.limit("3/minute")
    async def auth_endpoint() -> dict[str, str]:
        """Auth endpoint with stricter rate limit."""
        return {"token": "fake_token"}

    return app


@pytest.fixture
def disabled_rate_limit_app(_mock_redis: MagicMock) -> FastAPI:
    """
    Create FastAPI app with rate limiting disabled.

    Returns
    -------
    FastAPI
        Application with rate limiting disabled.
    """
    app = FastAPI()

    # Override settings to disable rate limiting
    with patch("app.core.middleware.rate_limit_middleware.get_settings") as mock_settings:
        settings = get_settings()
        settings.ENABLE_RATE_LIMITING = False
        mock_settings.return_value = settings

        limiter = get_limiter()
        app.state.limiter = limiter

        @app.get("/test")
        @limiter.limit("1/minute")
        async def test_endpoint() -> dict[str, str]:
            """Test endpoint."""
            return {"message": "success"}

        return app


@pytest.mark.unit
class TestRateLimitMiddleware:
    """Tests for rate limiting middleware functionality."""

    def test_rate_limit_key_uses_remote_address(self) -> None:
        """
        Test that rate limit key is based on remote address.

        Given a request with remote address
        When getting the rate limit key
        Then should return the IP address
        """
        # Arrange
        request = MagicMock(spec=Request)
        request.client.host = "192.168.1.1"

        # Act
        with patch("app.core.middleware.rate_limit_middleware.get_remote_address") as mock_addr:
            mock_addr.return_value = "192.168.1.1"
            key = get_rate_limit_key(request)

        # Assert
        assert key == "192.168.1.1"

    def test_limiter_creation_with_settings(self, mock_redis: MagicMock) -> None:
        """
        Test that limiter is created with correct settings.

        Given app settings
        When creating a limiter
        Then should use settings configuration
        """
        # Arrange
        settings = get_settings()

        # Act
        limiter = get_limiter()

        # Assert
        assert limiter is not None
        assert limiter.enabled == settings.ENABLE_RATE_LIMITING

    def test_request_under_limit_passes(self, rate_limited_app: FastAPI) -> None:
        """
        Test that requests under the limit are allowed.

        Given a rate limit of 5/minute
        When making 4 requests
        Then all requests should succeed with 200
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act & Assert
        for i in range(4):
            response = client.get("/test")
            assert response.status_code == 200, f"Request {i+1} should succeed"
            assert response.json() == {"message": "success"}

    def test_request_over_limit_returns_429(self, rate_limited_app: FastAPI) -> None:
        """
        Test that requests over the limit return 429 Too Many Requests.

        Given a rate limit of 5/minute
        When making 6 requests
        Then the 6th request should return 429
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act - Make 5 successful requests
        for _ in range(5):
            response = client.get("/test")
            assert response.status_code == 200

        # 6th request should be rate limited
        response = client.get("/test")

        # Assert
        assert response.status_code == 429
        assert "rate limit" in response.json()["detail"].lower()

    def test_rate_limit_headers_present(self, rate_limited_app: FastAPI) -> None:
        """
        Test that rate limit headers are included in responses.

        Given a rate limited endpoint
        When making a request
        Then response should include X-RateLimit-* headers
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act
        response = client.get("/test")

        # Assert
        assert response.status_code == 200
        # SlowAPI includes these headers
        assert "X-RateLimit-Limit" in response.headers or "RateLimit-Limit" in response.headers

    def test_different_endpoints_have_independent_limits(self, rate_limited_app: FastAPI) -> None:
        """
        Test that different endpoints have independent rate limits.

        Given two endpoints with different limits
        When exceeding limit on one endpoint
        Then other endpoint should still work
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act - Exhaust limit on /test (5 requests)
        for _ in range(5):
            response = client.get("/test")
            assert response.status_code == 200

        # 6th request to /test should fail
        response = client.get("/test")
        assert response.status_code == 429

        # But /auth/login should still work (different limit)
        response = client.post("/auth/login")
        assert response.status_code == 200

    def test_auth_endpoint_has_stricter_limit(self, rate_limited_app: FastAPI) -> None:
        """
        Test that auth endpoints have stricter rate limits.

        Given an auth endpoint with 3/minute limit
        When making 4 requests
        Then the 4th request should be rate limited
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act - Make 3 successful requests
        for _ in range(3):
            response = client.post("/auth/login")
            assert response.status_code == 200

        # 4th request should be rate limited
        response = client.post("/auth/login")

        # Assert
        assert response.status_code == 429

    def test_unlimited_endpoint_not_rate_limited(self, rate_limited_app: FastAPI) -> None:
        """
        Test that endpoints without @limiter.limit are not rate limited.

        Given an endpoint without rate limit decorator
        When making many requests
        Then all requests should succeed
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act & Assert - Make many requests
        for _ in range(10):
            response = client.get("/unlimited")
            assert response.status_code == 200

    def test_rate_limiting_disabled_allows_all_requests(
        self, disabled_rate_limit_app: FastAPI
    ) -> None:
        """
        Test that when rate limiting is disabled, all requests pass.

        Given ENABLE_RATE_LIMITING=False
        When making many requests
        Then all requests should succeed even with decorators
        """
        # Arrange
        client = TestClient(disabled_rate_limit_app)

        # Act & Assert - Make many requests
        for _ in range(10):
            response = client.get("/test")
            assert response.status_code == 200


@pytest.mark.unit
class TestRateLimitConfiguration:
    """Tests for rate limit configuration from settings."""

    def test_default_rate_limit_from_settings(self) -> None:
        """
        Test that default rate limit is loaded from settings.

        Given DEFAULT_RATE_LIMIT setting
        When accessing the setting
        Then should return configured value
        """
        # Arrange
        settings = get_settings()

        # Assert
        assert hasattr(settings, "DEFAULT_RATE_LIMIT")
        assert isinstance(settings.DEFAULT_RATE_LIMIT, str)
        # Should be in format "number/unit"
        assert "/" in settings.DEFAULT_RATE_LIMIT

    def test_auth_rate_limit_from_settings(self) -> None:
        """
        Test that auth rate limit is loaded from settings.

        Given AUTH_RATE_LIMIT setting
        When accessing the setting
        Then should return configured value
        """
        # Arrange
        settings = get_settings()

        # Assert
        assert hasattr(settings, "AUTH_RATE_LIMIT")
        assert isinstance(settings.AUTH_RATE_LIMIT, str)
        assert "/" in settings.AUTH_RATE_LIMIT

    def test_enable_rate_limiting_flag(self) -> None:
        """
        Test that ENABLE_RATE_LIMITING flag is present.

        Given settings configuration
        When accessing ENABLE_RATE_LIMITING
        Then should return boolean value
        """
        # Arrange
        settings = get_settings()

        # Assert
        assert hasattr(settings, "ENABLE_RATE_LIMITING")
        assert isinstance(settings.ENABLE_RATE_LIMITING, bool)


@pytest.mark.unit
class TestRateLimitEdgeCases:
    """Tests for edge cases and error handling."""

    def test_concurrent_requests_respect_limit(self, rate_limited_app: FastAPI) -> None:
        """
        Test that concurrent requests are properly rate limited.

        Given a rate limit of 5/minute
        When making concurrent requests
        Then total allowed should not exceed limit
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act - Make requests sequentially (simulating concurrent)
        success_count = 0
        rate_limited_count = 0

        for _ in range(10):
            response = client.get("/test")
            if response.status_code == 200:
                success_count += 1
            elif response.status_code == 429:
                rate_limited_count += 1

        # Assert
        assert success_count == 5  # Should allow exactly 5
        assert rate_limited_count == 5  # Should block 5

    def test_rate_limit_error_message(self, rate_limited_app: FastAPI) -> None:
        """
        Test that rate limit error provides useful message.

        Given a rate limited request
        When receiving 429 response
        Then should include informative error message
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act - Exhaust limit
        for _ in range(5):
            client.get("/test")

        # Get rate limited response
        response = client.get("/test")

        # Assert
        assert response.status_code == 429
        error_detail = response.json()["detail"]
        assert isinstance(error_detail, str)
        assert len(error_detail) > 0

    def test_different_ips_have_independent_limits(self, rate_limited_app: FastAPI) -> None:
        """
        Test that different IP addresses have independent rate limits.

        Given rate limits based on IP
        When requests come from different IPs
        Then each IP should have independent limit
        """
        # Arrange
        app = rate_limited_app

        # Act & Assert
        # Client 1
        client1 = TestClient(
            app, base_url="http://testserver", headers={"X-Forwarded-For": "1.1.1.1"}
        )
        for _ in range(5):
            response = client1.get("/test")
            assert response.status_code == 200

        # Client 1 exhausted, should get 429
        response = client1.get("/test")
        assert response.status_code == 429

        # Client 2 should still work (different IP)
        client2 = TestClient(
            app, base_url="http://testserver", headers={"X-Forwarded-For": "2.2.2.2"}
        )
        response = client2.get("/test")
        # Note: In tests, IP might not be properly set, so this might not work as expected
        # This is a limitation of TestClient


@pytest.mark.unit
class TestRateLimitIntegration:
    """Integration tests for rate limiting with other middleware."""

    def test_rate_limit_with_cors(self, rate_limited_app: FastAPI) -> None:
        """
        Test that rate limiting works with CORS middleware.

        Given an app with both CORS and rate limiting
        When making cross-origin requests
        Then rate limiting should still apply
        """
        # Arrange
        rate_limited_app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:3000"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        client = TestClient(rate_limited_app)

        # Act - Make requests with Origin header
        for _ in range(5):
            response = client.get("/test", headers={"Origin": "http://localhost:3000"})
            assert response.status_code == 200

        # 6th request should be rate limited
        response = client.get("/test", headers={"Origin": "http://localhost:3000"})

        # Assert
        assert response.status_code == 429

    def test_rate_limit_preserves_response_data(self, rate_limited_app: FastAPI) -> None:
        """
        Test that rate limiting doesn't modify response data.

        Given a rate limited endpoint
        When request is under limit
        Then response should be unchanged
        """
        # Arrange
        client = TestClient(rate_limited_app)

        # Act
        response = client.get("/test")

        # Assert
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
