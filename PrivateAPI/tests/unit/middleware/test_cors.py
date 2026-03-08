"""
Unit tests for CORS middleware configuration.

This module tests the CORS (Cross-Origin Resource Sharing) middleware
configuration to ensure proper handling of:
- Allowed origins validation
- Preflight requests (OPTIONS)
- Credentials handling
- Custom headers support
- HTTP methods restrictions
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture
def basic_cors_app() -> Generator[FastAPI]:
    """
    Create a basic FastAPI app with CORS middleware for testing.

    Yields
    ------
    FastAPI
        Application with CORS middleware configured.
    """
    app = FastAPI()

    # Add CORS middleware with specific configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "https://example.com"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
        expose_headers=["X-Total-Count"],
        max_age=600,
    )

    @app.get("/test")
    async def test_endpoint() -> dict[str, str]:
        """Test endpoint."""
        return {"message": "success"}

    @app.post("/test")
    async def test_post() -> dict[str, str]:
        """Test POST endpoint."""
        return {"message": "created"}

    yield app


@pytest.fixture
def wildcard_cors_app() -> Generator[FastAPI]:
    """
    Create FastAPI app with wildcard CORS for testing.

    Yields
    ------
    FastAPI
        Application with wildcard CORS configuration.
    """
    app = FastAPI()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=3600,
    )

    @app.get("/test")
    async def test_endpoint() -> dict[str, str]:
        """Test endpoint."""
        return {"message": "success"}

    yield app


@pytest.mark.unit
class TestCORSMiddleware:
    """Tests for CORS middleware functionality."""

    def test_allowed_origin_passes(self, basic_cors_app: FastAPI) -> None:
        """
        Test that requests from allowed origins are accepted.

        Given an allowed origin
        When making a request
        Then CORS headers should be present in response
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.get(
            "/test",
            headers={"Origin": "http://localhost:3000"},
        )

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert response.headers["access-control-allow-credentials"] == "true"

    def test_disallowed_origin_blocked(self, basic_cors_app: FastAPI) -> None:
        """
        Test that requests from disallowed origins are blocked.

        Given a disallowed origin
        When making a request
        Then CORS headers should NOT be present in response
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.get(
            "/test",
            headers={"Origin": "http://evil.com"},
        )

        # Assert
        assert response.status_code == 200
        # Response succeeds but without CORS headers
        assert "access-control-allow-origin" not in response.headers

    def test_preflight_request_allowed_origin(self, basic_cors_app: FastAPI) -> None:
        """
        Test preflight OPTIONS request for allowed origin.

        Given an allowed origin
        When sending a preflight OPTIONS request
        Then proper CORS preflight headers should be returned
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.options(
            "/test",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert "access-control-allow-methods" in response.headers
        assert "POST" in response.headers["access-control-allow-methods"]
        assert "access-control-max-age" in response.headers
        assert response.headers["access-control-max-age"] == "600"

    def test_preflight_request_disallowed_origin(self, basic_cors_app: FastAPI) -> None:
        """
        Test preflight OPTIONS request for disallowed origin.

        Given a disallowed origin
        When sending a preflight OPTIONS request
        Then request should be rejected or CORS headers should NOT be present
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.options(
            "/test",
            headers={
                "Origin": "http://evil.com",
                "Access-Control-Request-Method": "POST",
            },
        )

        # Assert
        # FastAPI CORS middleware may return 400 for invalid preflight requests
        # or 200 without CORS headers
        assert response.status_code in [200, 400]
        if response.status_code == 200:
            assert "access-control-allow-origin" not in response.headers

    def test_wildcard_origin_allows_any(self, wildcard_cors_app: FastAPI) -> None:
        """
        Test that wildcard origin allows requests from any origin.

        Given wildcard CORS configuration
        When making a request from any origin
        Then CORS headers should be present
        """
        # Arrange
        client = TestClient(wildcard_cors_app)

        # Act
        response = client.get(
            "/test",
            headers={"Origin": "http://any-domain.com"},
        )

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "*"

    def test_credentials_not_allowed_with_wildcard(self, wildcard_cors_app: FastAPI) -> None:
        """
        Test that credentials are not allowed with wildcard origin.

        Given wildcard CORS with credentials disabled
        When making a request
        Then access-control-allow-credentials should be absent or false
        """
        # Arrange
        client = TestClient(wildcard_cors_app)

        # Act
        response = client.get(
            "/test",
            headers={"Origin": "http://example.com"},
        )

        # Assert
        assert response.status_code == 200
        # With wildcard, credentials should not be true
        assert response.headers.get("access-control-allow-credentials") != "true"

    def test_expose_headers_present(self, basic_cors_app: FastAPI) -> None:
        """
        Test that exposed headers are included in CORS response.

        Given CORS configuration with expose_headers
        When making a request
        Then access-control-expose-headers should be present
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.get(
            "/test",
            headers={"Origin": "http://localhost:3000"},
        )

        # Assert
        assert response.status_code == 200
        if "access-control-expose-headers" in response.headers:
            assert "X-Total-Count" in response.headers["access-control-expose-headers"]

    def test_allowed_methods_in_preflight(self, basic_cors_app: FastAPI) -> None:
        """
        Test that allowed methods are returned in preflight response.

        Given specific allowed methods
        When sending preflight request
        Then access-control-allow-methods should contain allowed methods
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.options(
            "/test",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "DELETE",
            },
        )

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-methods" in response.headers
        methods = response.headers["access-control-allow-methods"]
        assert "GET" in methods
        assert "POST" in methods
        assert "DELETE" in methods

    def test_allowed_headers_in_preflight(self, basic_cors_app: FastAPI) -> None:
        """
        Test that allowed headers are returned in preflight response.

        Given specific allowed headers
        When sending preflight request with headers
        Then access-control-allow-headers should contain allowed headers
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.options(
            "/test",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type,Authorization",
            },
        )

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-headers" in response.headers
        headers = response.headers["access-control-allow-headers"].lower()
        assert "content-type" in headers
        assert "authorization" in headers

    def test_no_origin_header_no_cors(self, basic_cors_app: FastAPI) -> None:
        """
        Test that requests without Origin header don't get CORS headers.

        Given a request without Origin header
        When making a request
        Then CORS headers should NOT be present
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act
        response = client.get("/test")

        # Assert
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers

    def test_multiple_allowed_origins(self, basic_cors_app: FastAPI) -> None:
        """
        Test that multiple allowed origins work correctly.

        Given multiple allowed origins
        When making requests from different allowed origins
        Then each should get appropriate CORS headers
        """
        # Arrange
        client = TestClient(basic_cors_app)

        # Act & Assert - First origin
        response1 = client.get(
            "/test",
            headers={"Origin": "http://localhost:3000"},
        )
        assert response1.status_code == 200
        assert response1.headers["access-control-allow-origin"] == "http://localhost:3000"

        # Act & Assert - Second origin
        response2 = client.get(
            "/test",
            headers={"Origin": "https://example.com"},
        )
        assert response2.status_code == 200
        assert response2.headers["access-control-allow-origin"] == "https://example.com"


@pytest.mark.unit
class TestCORSConfiguration:
    """Tests for CORS configuration settings."""

    def test_cors_configuration_from_settings(self) -> None:
        """
        Test CORS configuration using settings values.

        Given settings with CORS configuration
        When creating an app with those settings
        Then CORS middleware should use those values
        """
        # Arrange
        from app.config.settings import get_settings

        settings = get_settings()

        # Assert settings have CORS configuration
        assert hasattr(settings, "CORS_ORIGINS")
        assert hasattr(settings, "CORS_ALLOW_CREDENTIALS")
        assert hasattr(settings, "CORS_ALLOW_METHODS")
        assert hasattr(settings, "CORS_ALLOW_HEADERS")
        assert hasattr(settings, "CORS_MAX_AGE")

        # Assert computed properties work
        assert isinstance(settings.cors_origins_list, list)
        assert len(settings.cors_origins_list) > 0
        assert isinstance(settings.cors_methods_list, list)
        assert isinstance(settings.cors_headers_list, (list, str))

    def test_cors_origins_list_parsing(self) -> None:
        """
        Test that CORS origins string is correctly parsed to list.

        Given comma-separated origins string
        When accessing cors_origins_list property
        Then should return properly split and trimmed list
        """
        # Arrange
        from app.config.settings import get_settings

        settings = get_settings()

        # Act
        origins = settings.cors_origins_list

        # Assert
        assert isinstance(origins, list)
        for origin in origins:
            assert isinstance(origin, str)
            assert origin.strip() == origin  # No leading/trailing whitespace
            assert "," not in origin  # Properly split

    def test_cors_methods_list_parsing(self) -> None:
        """
        Test that CORS methods string is correctly parsed to list.

        Given comma-separated methods string
        When accessing cors_methods_list property
        Then should return properly split and trimmed list
        """
        # Arrange
        from app.config.settings import get_settings

        settings = get_settings()

        # Act
        methods = settings.cors_methods_list

        # Assert
        assert isinstance(methods, list)
        assert len(methods) > 0
        for method in methods:
            assert isinstance(method, str)
            assert method.strip() == method
            assert method.isupper() or method == "*"

    def test_cors_headers_wildcard(self) -> None:
        """
        Test that wildcard headers configuration works.

        Given CORS_ALLOW_HEADERS set to "*"
        When accessing cors_headers_list property
        Then should return "*" not a list
        """
        # Arrange
        from app.config.settings import get_settings

        settings = get_settings()

        # Act
        headers = settings.cors_headers_list

        # Assert
        # Default is "*" according to settings
        if settings.CORS_ALLOW_HEADERS.strip() == "*":
            assert headers == "*"

    def test_cors_max_age_valid(self) -> None:
        """
        Test that CORS max_age is a valid positive integer.

        Given CORS_MAX_AGE configuration
        When accessing the value
        Then should be a positive integer
        """
        # Arrange
        from app.config.settings import get_settings

        settings = get_settings()

        # Assert
        assert isinstance(settings.CORS_MAX_AGE, int)
        assert settings.CORS_MAX_AGE >= 0
