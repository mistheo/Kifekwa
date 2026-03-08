"""
Unit tests for JWT service.

Tests token generation, verification, blacklisting, and key management
for both HS256 and RS256 algorithms.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
import pytest
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.exceptions.auth import InvalidTokenException, TokenExpiredException
from app.services.jwt import JWTService


@pytest.fixture
def rsa_keys() -> tuple[bytes, bytes]:
    """Generate RSA key pair for testing."""
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=default_backend()
    )

    # Serialize private key
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    # Serialize public key
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return private_pem, public_pem


@pytest.fixture
def mock_redis() -> MagicMock:
    """Create a mock Redis client."""
    redis = MagicMock()
    redis.exists = AsyncMock(return_value=False)
    redis.setex = AsyncMock()
    return redis


class TestJWTServiceHS256:
    """Tests for JWT service with HS256 algorithm."""

    @pytest.fixture
    def jwt_service(self, mock_redis: MagicMock) -> JWTService:
        """Create JWT service with HS256 configuration."""
        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "HS256"
            settings.JWT_SECRET_KEY = "test-secret-key-minimum-32-characters-long"
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings
            return JWTService(redis_client=mock_redis)

    @pytest.mark.asyncio
    async def test_create_access_token(self, jwt_service: JWTService) -> None:
        """Test access token creation with HS256."""
        # Arrange
        user_id = "507f1f77bcf86cd799439011"
        email = "test@example.com"
        role = "user"
        username = "testuser"

        # Act
        token, expires_at = await jwt_service.create_access_token(
            user_id=user_id, email=email, role=role, username=username
        )

        # Assert
        assert isinstance(token, str)
        assert len(token) > 0
        assert isinstance(expires_at, int)

        # Decode and verify claims
        payload = jwt.decode(
            token,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        assert payload["user_id"] == user_id
        assert payload["email"] == email
        assert payload["role"] == role
        assert payload["username"] == username
        assert payload["type"] == "access"
        assert "exp" in payload
        assert "iat" in payload
        assert payload["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_create_refresh_token(self, jwt_service: JWTService) -> None:
        """Test refresh token creation with HS256."""
        # Arrange
        user_id = "507f1f77bcf86cd799439011"
        email = "test@example.com"
        role = "admin"

        # Act
        token, expires_at = await jwt_service.create_refresh_token(
            user_id=user_id, email=email, role=role
        )

        # Assert
        assert isinstance(token, str)
        assert isinstance(expires_at, int)
        payload = jwt.decode(
            token,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        assert payload["user_id"] == user_id
        assert payload["email"] == email
        assert payload["role"] == role
        assert payload["type"] == "refresh"
        assert "username" not in payload  # Not provided
        assert payload["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_verify_valid_token(self, jwt_service: JWTService) -> None:
        """Test verification of valid token."""
        # Arrange
        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Act
        claims = await jwt_service.verify_token(token)

        # Assert
        assert claims["user_id"] == "123"
        assert claims["email"] == "test@example.com"
        assert claims["role"] == "user"

    @pytest.mark.asyncio
    async def test_verify_expired_token(self, jwt_service: JWTService) -> None:
        """Test verification of expired token raises exception."""
        # Arrange - create token that expires immediately
        now = datetime.now(UTC)
        expired_claims = {
            "user_id": "123",
            "email": "test@example.com",
            "role": "user",
            "exp": now - timedelta(minutes=1),  # Expired 1 minute ago
            "iat": now - timedelta(minutes=31),
            "type": "access",
        }
        expired_token = jwt.encode(
            expired_claims,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithm="HS256",
        )

        # Act & Assert
        with pytest.raises(TokenExpiredException):
            await jwt_service.verify_token(expired_token)

    @pytest.mark.asyncio
    async def test_verify_invalid_signature(self, jwt_service: JWTService) -> None:
        """Test verification of token with invalid signature."""
        # Arrange - create token with different secret
        invalid_token = jwt.encode(
            {"user_id": "123", "email": "test@example.com", "role": "user"},
            "wrong-secret-key",
            algorithm="HS256",
        )

        # Act & Assert
        with pytest.raises(InvalidTokenException):
            await jwt_service.verify_token(invalid_token)

    @pytest.mark.asyncio
    async def test_verify_malformed_token(self, jwt_service: JWTService) -> None:
        """Test verification of malformed token."""
        # Arrange
        malformed_token = "not.a.valid.jwt.token"

        # Act & Assert
        with pytest.raises(InvalidTokenException):
            await jwt_service.verify_token(malformed_token)

    @pytest.mark.asyncio
    async def test_access_token_expiration(self, jwt_service: JWTService) -> None:
        """Test that access token has correct expiration time."""
        # Arrange
        before = datetime.now(UTC)

        # Act
        token, expires_at = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Assert
        payload = jwt.decode(
            token,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        exp_time = datetime.fromtimestamp(payload["exp"], UTC)
        expected_exp = before + timedelta(
            minutes=jwt_service.settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

        # Allow 5 second tolerance for test execution time
        assert abs((exp_time - expected_exp).total_seconds()) < 5
        assert payload["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_refresh_token_expiration(self, jwt_service: JWTService) -> None:
        """Test that refresh token has correct expiration time."""
        # Arrange
        before = datetime.now(UTC)

        # Act
        token, expires_at = await jwt_service.create_refresh_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Assert
        payload = jwt.decode(
            token,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        exp_time = datetime.fromtimestamp(payload["exp"], UTC)
        expected_exp = before + timedelta(days=jwt_service.settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)

        # Allow 5 second tolerance
        assert abs((exp_time - expected_exp).total_seconds()) < 5
        assert payload["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_additional_claims(self, jwt_service: JWTService) -> None:
        """Test adding custom claims to token."""
        # Arrange
        additional = {"custom_field": "custom_value", "user_level": 5}

        # Act
        token, _ = await jwt_service.create_access_token(
            user_id="123",
            email="test@example.com",
            role="user",
            additional_claims=additional,
        )

        # Assert
        payload = jwt.decode(
            token,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
        )
        assert payload["custom_field"] == "custom_value"
        assert payload["user_level"] == 5


class TestJWTServiceRS256:
    """Tests for JWT service with RS256 algorithm."""

    @pytest.fixture
    def jwt_service(self, mock_redis: MagicMock, rsa_keys: tuple[bytes, bytes]) -> JWTService:
        """Create JWT service with RS256 configuration."""
        private_key, public_key = rsa_keys

        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "RS256"
            settings.JWT_PRIVATE_KEY = private_key.decode("utf-8")
            settings.JWT_PUBLIC_KEY = public_key.decode("utf-8")
            settings.JWT_PRIVATE_KEY_PATH = None
            settings.JWT_PUBLIC_KEY_PATH = None
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings
            return JWTService(redis_client=mock_redis)

    @pytest.mark.asyncio
    async def test_create_access_token_rs256(self, jwt_service: JWTService) -> None:
        """Test access token creation with RS256."""
        # Arrange
        user_id = "507f1f77bcf86cd799439011"
        email = "test@example.com"
        role = "user"

        # Act
        token, expires_at = await jwt_service.create_access_token(
            user_id=user_id, email=email, role=role
        )

        # Assert
        assert isinstance(token, str)
        assert isinstance(expires_at, int)
        payload = jwt.decode(
            token,
            jwt_service._public_key,  # noqa: SLF001
            algorithms=["RS256"],
        )
        assert payload["user_id"] == user_id
        assert payload["email"] == email
        assert payload["role"] == role
        assert payload["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_verify_rs256_token(self, jwt_service: JWTService) -> None:
        """Test verification of RS256 token."""
        # Arrange
        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="admin"
        )

        # Act
        claims = await jwt_service.verify_token(token)

        # Assert
        assert claims["user_id"] == "123"
        assert claims["role"] == "admin"

    @pytest.mark.asyncio
    async def test_rs256_key_mismatch(
        self,
        jwt_service: JWTService,
        rsa_keys: tuple[bytes, bytes],  # noqa: ARG002
    ) -> None:
        """Test that token signed with different key fails verification."""
        # Arrange - generate different key pair
        other_private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048, backend=default_backend()
        )
        other_private_pem = other_private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        # Create token with different key
        now = datetime.now(UTC)
        claims = {
            "user_id": "123",
            "email": "test@example.com",
            "role": "user",
            "exp": now + timedelta(minutes=30),
            "iat": now,
            "type": "access",
        }
        invalid_token = jwt.encode(claims, other_private_pem, algorithm="RS256")

        # Act & Assert
        with pytest.raises(InvalidTokenException):
            await jwt_service.verify_token(invalid_token)


class TestJWTServiceBlacklist:
    """Tests for JWT token blacklisting."""

    @pytest.fixture
    def jwt_service(self, mock_redis: MagicMock) -> JWTService:
        """Create JWT service with Redis for blacklisting."""
        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "HS256"
            settings.JWT_SECRET_KEY = "test-secret-key-minimum-32-characters-long"
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings
            return JWTService(redis_client=mock_redis)

    @pytest.mark.asyncio
    async def test_is_blacklisted_not_blacklisted(
        self, jwt_service: JWTService, mock_redis: MagicMock
    ) -> None:
        """Test checking if token is not blacklisted."""
        # Arrange
        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )
        mock_redis.exists.return_value = False

        # Act
        result = await jwt_service.is_blacklisted(token)

        # Assert
        assert result is False
        mock_redis.exists.assert_called_once()

    @pytest.mark.asyncio
    async def test_is_blacklisted_blacklisted(
        self, jwt_service: JWTService, mock_redis: MagicMock
    ) -> None:
        """Test checking if token is blacklisted."""
        # Arrange
        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )
        mock_redis.exists.return_value = True

        # Act
        result = await jwt_service.is_blacklisted(token)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_blacklist_token(self, jwt_service: JWTService, mock_redis: MagicMock) -> None:
        """Test blacklisting a token."""
        # Arrange
        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Act
        await jwt_service.blacklist_token(token)

        # Assert
        mock_redis.setex.assert_called_once()
        # Verify TTL is reasonable (should be around 30 minutes for access token)
        call_args = mock_redis.setex.call_args
        ttl = call_args[0][1]
        assert 1700 < ttl < 1900  # ~30 minutes in seconds

    @pytest.mark.asyncio
    async def test_blacklist_expired_token(
        self, jwt_service: JWTService, mock_redis: MagicMock
    ) -> None:
        """Test that blacklisting an expired token is skipped."""
        # Arrange - create already expired token
        now = datetime.now(UTC)
        expired_claims = {
            "user_id": "123",
            "email": "test@example.com",
            "role": "user",
            "exp": now - timedelta(minutes=1),  # Already expired
            "iat": now - timedelta(minutes=31),
            "type": "access",
        }
        expired_token = jwt.encode(
            expired_claims,
            jwt_service.settings.JWT_SECRET_KEY,
            algorithm="HS256",
        )

        # Act
        await jwt_service.blacklist_token(expired_token)

        # Assert - should not call Redis
        mock_redis.setex.assert_not_called()

    @pytest.mark.asyncio
    async def test_is_blacklisted_no_redis(self) -> None:
        """Test blacklist check when Redis is not configured."""
        # Arrange
        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "HS256"
            settings.JWT_SECRET_KEY = "test-secret-key-minimum-32-characters-long"
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings
            jwt_service = JWTService(redis_client=None)

        token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Act
        result = await jwt_service.is_blacklisted(token)

        # Assert - should return False (fail open)
        assert result is False


class TestJWTServiceRefresh:
    """Tests for refresh token functionality."""

    @pytest.fixture
    def jwt_service(self, mock_redis: MagicMock) -> JWTService:
        """Create JWT service."""
        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "HS256"
            settings.JWT_SECRET_KEY = "test-secret-key-minimum-32-characters-long"
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings
            return JWTService(redis_client=mock_redis)

    @pytest.mark.asyncio
    async def test_refresh_access_token(
        self, jwt_service: JWTService, mock_redis: MagicMock
    ) -> None:
        """Test creating new access token from refresh token."""
        # Arrange
        refresh_token, _ = await jwt_service.create_refresh_token(
            user_id="123", email="test@example.com", role="user", username="testuser"
        )
        mock_redis.exists.return_value = False  # Not blacklisted

        # Act
        new_access_token, expires_at = await jwt_service.refresh_access_token(refresh_token)

        # Assert
        assert isinstance(new_access_token, str)
        assert isinstance(expires_at, int)
        claims = await jwt_service.verify_token(new_access_token)
        assert claims["user_id"] == "123"
        assert claims["email"] == "test@example.com"
        assert claims["role"] == "user"
        assert claims["username"] == "testuser"
        assert claims["type"] == "access"
        assert claims["exp"] == expires_at

    @pytest.mark.asyncio
    async def test_refresh_with_access_token_fails(self, jwt_service: JWTService) -> None:
        """Test that using access token for refresh fails."""
        # Arrange
        access_token, _ = await jwt_service.create_access_token(
            user_id="123", email="test@example.com", role="user"
        )

        # Act & Assert
        with pytest.raises(InvalidTokenException, match="not a refresh token"):
            await jwt_service.refresh_access_token(access_token)

    @pytest.mark.asyncio
    async def test_refresh_blacklisted_token_fails(
        self, jwt_service: JWTService, mock_redis: MagicMock
    ) -> None:
        """Test that blacklisted refresh token cannot be used."""
        # Arrange
        refresh_token, _ = await jwt_service.create_refresh_token(
            user_id="123", email="test@example.com", role="user"
        )
        mock_redis.exists.return_value = True  # Blacklisted

        # Act & Assert
        with pytest.raises(InvalidTokenException, match="revoked"):
            await jwt_service.refresh_access_token(refresh_token)


class TestJWTServiceKeyLoading:
    """Tests for RSA key loading mechanisms."""

    @pytest.mark.asyncio
    async def test_rs256_missing_keys_raises_error(self) -> None:
        """Test that RS256 without keys raises ValueError."""
        # Arrange
        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "RS256"
            settings.JWT_PRIVATE_KEY = None
            settings.JWT_PUBLIC_KEY = None
            settings.JWT_PRIVATE_KEY_PATH = None
            settings.JWT_PUBLIC_KEY_PATH = None
            mock_settings.return_value = settings

            # Act & Assert
            with pytest.raises(ValueError, match="RS256 algorithm requires"):
                JWTService()

    @pytest.mark.asyncio
    async def test_rs256_inline_keys_priority(self, rsa_keys: tuple[bytes, bytes]) -> None:
        """Test that inline keys take priority over file paths."""
        # Arrange
        private_key, public_key = rsa_keys

        with patch("app.services.jwt.get_settings") as mock_settings:
            settings = MagicMock()
            settings.JWT_ALGORITHM = "RS256"
            settings.JWT_PRIVATE_KEY = private_key.decode("utf-8")
            settings.JWT_PUBLIC_KEY = public_key.decode("utf-8")
            settings.JWT_PRIVATE_KEY_PATH = "/fake/path/private.pem"
            settings.JWT_PUBLIC_KEY_PATH = "/fake/path/public.pem"
            settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
            mock_settings.return_value = settings

            # Act
            jwt_service = JWTService()

            # Assert - should use inline keys, not attempt to read files
            assert jwt_service._private_key == private_key  # noqa: SLF001
            assert jwt_service._public_key == public_key  # noqa: SLF001
