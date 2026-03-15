"""
JWT service for token generation and verification.

This module provides JWT token management with support for both HS256 and RS256
algorithms, including access and refresh token generation, verification, and
token blacklisting via Redis.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
from jwt.exceptions import DecodeError, ExpiredSignatureError, InvalidTokenError

from app.config.settings import get_settings
from app.core.exceptions.auth import InvalidTokenException, TokenExpiredException

logger = logging.getLogger(__name__)


class JWTService:
    """
    Service for JWT token generation and verification.

    Supports both HS256 (symmetric) and RS256 (asymmetric) algorithms.
    Provides access and refresh token generation with configurable expiration.
    Integrates with Redis for token blacklisting.

    Parameters
    ----------
    redis_client : Optional[Redis]
        Redis client for token blacklisting. If None, blacklisting is disabled.

    Examples
    --------
    >>> from app.services.jwt import JWTService
    >>> jwt_service = JWTService(redis_client=redis)
    >>> token = await jwt_service.create_access_token(
    ...     user_id="507f1f77bcf86cd799439011",
    ...     email="user@example.com",
    ...     role="user",
    ...     username="john_doe",
    ... )
    >>> claims = await jwt_service.verify_token(token)
    >>> print(claims["user_id"])
    '507f1f77bcf86cd799439011'

    Notes
    -----
    - For RS256: provide either key paths or inline keys via settings
    - For HS256: uses JWT_SECRET_KEY from settings
    - Token blacklisting requires Redis connection
    - All timestamps use UTC timezone
    """

    def __init__(self, redis_client: Any = None) -> None:
        """
        Initialize JWT service.

        Parameters
        ----------
        redis_client : Optional[Redis]
            Redis client for token blacklisting support.
        """
        self.settings = get_settings()
        self.redis_client = redis_client
        self._private_key: str | bytes | None = None
        self._public_key: str | bytes | None = None
        self._load_keys()

    def _load_keys(self) -> None:
        """
        Load RSA keys for RS256 algorithm.

        Loads keys from either file paths or inline configuration.
        Priority: inline keys > file paths.

        Raises
        ------
        ValueError
            If RS256 is configured but no keys are available.
        FileNotFoundError
            If key file paths are specified but files don't exist.
        """
        if self.settings.JWT_ALGORITHM == "RS256":
            # Try inline keys first
            if self.settings.JWT_PRIVATE_KEY and self.settings.JWT_PUBLIC_KEY:
                self._private_key = self.settings.JWT_PRIVATE_KEY.encode("utf-8")
                self._public_key = self.settings.JWT_PUBLIC_KEY.encode("utf-8")
                logger.info("Loaded RSA keys from inline configuration")
                return

            # Fall back to file paths
            if self.settings.JWT_PRIVATE_KEY_PATH and self.settings.JWT_PUBLIC_KEY_PATH:
                private_key_path = Path(self.settings.JWT_PRIVATE_KEY_PATH)
                public_key_path = Path(self.settings.JWT_PUBLIC_KEY_PATH)

                if not private_key_path.exists():
                    msg = f"Private key file not found: {private_key_path}"
                    raise FileNotFoundError(msg)
                if not public_key_path.exists():
                    msg = f"Public key file not found: {public_key_path}"
                    raise FileNotFoundError(msg)

                self._private_key = private_key_path.read_bytes()
                self._public_key = public_key_path.read_bytes()
                logger.info("Loaded RSA keys from file paths")
                return

            msg = (
                "RS256 algorithm requires either inline keys "
                "(JWT_PRIVATE_KEY/JWT_PUBLIC_KEY) or key file paths "
                "(JWT_PRIVATE_KEY_PATH/JWT_PUBLIC_KEY_PATH)"
            )
            raise ValueError(msg)

    def _get_signing_key(self) -> str | bytes:
        """
        Get the key for signing tokens.

        Returns
        -------
        str | bytes
            Private key for RS256 or secret key for HS256.

        Raises
        ------
        ValueError
            If RS256 is configured but private key is not loaded.
        """
        if self.settings.JWT_ALGORITHM == "RS256":
            if self._private_key is None:
                msg = "Private key not loaded for RS256 algorithm"
                raise ValueError(msg)
            return self._private_key
        return self.settings.JWT_SECRET_KEY

    def _get_verification_key(self) -> str | bytes:
        """
        Get the key for verifying tokens.

        Returns
        -------
        str | bytes
            Public key for RS256 or secret key for HS256.

        Raises
        ------
        ValueError
            If RS256 is configured but public key is not loaded.
        """
        if self.settings.JWT_ALGORITHM == "RS256":
            if self._public_key is None:
                msg = "Public key not loaded for RS256 algorithm"
                raise ValueError(msg)
            return self._public_key
        return self.settings.JWT_SECRET_KEY

    async def create_access_token(
        self,
        user_id: str,
        role: str,
        username: str,
        email: str | None = None,
        additional_claims: dict[str, Any] | None = None,
    ) -> tuple[str, int]:
        """
        Create a JWT access token.

        Access tokens are short-lived tokens for API authentication.
        Default expiration is 30 minutes (configurable via settings).

        Parameters
        ----------
        user_id : str
            User's unique identifier (MongoDB ObjectId as string).
        role : str
            User's role (e.g., "user", "admin", "super_admin").
        username : str
            User's username (required for Kifekwa username-based auth).
        email : str, optional
            User's email address (not used in Kifekwa, kept for compatibility).
        additional_claims : dict[str, Any], optional
            Additional custom claims to include in the token.

        Returns
        -------
        tuple[str, int]
            A tuple containing the encoded JWT access token and its expiration timestamp.

        Examples
        --------
        >>> token, expires_at = await jwt_service.create_access_token(
        ...     user_id="507f1f77bcf86cd799439011",
        ...     role="user",
        ...     username="john_doe",
        ... )
        >>> print(token[:20])
        'eyJhbGciOiJSUzI1NiIs'
        >>> print(expires_at)
        1765913366

        Notes
        -----
        Standard claims included:
        - user_id: User identifier
        - username: User username
        - role: User role
        - exp: Expiration timestamp
        - iat: Issued at timestamp
        - type: Token type ("access")
        """
        now = datetime.now(UTC)
        expiration = now + timedelta(minutes=self.settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        expiration_timestamp = int(expiration.timestamp())

        claims: dict[str, Any] = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "exp": expiration,
            "iat": now,
            "type": "access",
        }

        if email:
            claims["email"] = email

        if additional_claims:
            claims.update(additional_claims)

        token = jwt.encode(
            claims,
            self._get_signing_key(),
            algorithm=self.settings.JWT_ALGORITHM,
        )

        logger.debug(
            "Access token created",
            extra={
                "user_id": user_id,
                "username": username,
                "role": role,
                "expires_in_minutes": self.settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
            },
        )

        # PyJWT 2.x returns str, but mypy needs explicit cast for type checking
        token_str = str(token) if isinstance(token, bytes) else token
        return token_str, expiration_timestamp

    async def create_refresh_token(
        self,
        user_id: str,
        role: str,
        username: str,
        email: str | None = None,
        additional_claims: dict[str, Any] | None = None,
    ) -> tuple[str, int]:
        """
        Create a JWT refresh token.

        Refresh tokens are long-lived tokens for obtaining new access tokens.
        Default expiration is 7 days (configurable via settings).

        Parameters
        ----------
        user_id : str
            User's unique identifier (MongoDB ObjectId as string).
        role : str
            User's role (e.g., "user", "admin", "super_admin").
        username : str
            User's username (required for Kifekwa username-based auth).
        email : str, optional
            User's email address (not used in Kifekwa, kept for compatibility).
        additional_claims : dict[str, Any], optional
            Additional custom claims to include in the token.

        Returns
        -------
        tuple[str, int]
            A tuple containing the encoded JWT refresh token and its expiration timestamp.

        Examples
        --------
        >>> token, expires_at = await jwt_service.create_refresh_token(
        ...     user_id="507f1f77bcf86cd799439011",
        ...     role="user",
        ...     username="john_doe",
        ... )
        >>> print(expires_at)
        1766516366

        Notes
        -----
        Standard claims included:
        - user_id: User identifier
        - username: User username
        - role: User role
        - exp: Expiration timestamp
        - iat: Issued at timestamp
        - type: Token type ("refresh")
        """
        now = datetime.now(UTC)
        expiration = now + timedelta(days=self.settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        expiration_timestamp = int(expiration.timestamp())

        claims: dict[str, Any] = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "exp": expiration,
            "iat": now,
            "type": "refresh",
        }

        if email:
            claims["email"] = email

        if additional_claims:
            claims.update(additional_claims)

        token = jwt.encode(
            claims,
            self._get_signing_key(),
            algorithm=self.settings.JWT_ALGORITHM,
        )

        logger.debug(
            "Refresh token created",
            extra={
                "user_id": user_id,
                "username": username,
                "role": role,
                "expires_in_days": self.settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS,
            },
        )

        # PyJWT 2.x returns str, but mypy needs explicit cast for type checking
        token_str = str(token) if isinstance(token, bytes) else token
        return token_str, expiration_timestamp

    async def verify_token(self, token: str) -> dict[str, Any]:
        """
        Verify and decode a JWT token.

        Validates token signature, expiration, and format.

        Parameters
        ----------
        token : str
            The JWT token to verify.

        Returns
        -------
        dict[str, Any]
            Decoded token claims/payload.

        Raises
        ------
        TokenExpiredException
            If the token has expired.
        InvalidTokenException
            If the token is invalid (bad signature, malformed, etc.).

        Examples
        --------
        >>> claims = await jwt_service.verify_token(token)
        >>> print(claims["user_id"])
        '507f1f77bcf86cd799439011'
        >>> print(claims["role"])
        'user'

        Notes
        -----
        This method does NOT check token blacklist.
        Use is_blacklisted() separately to check blacklist status.
        """
        try:
            payload = jwt.decode(
                token,
                self._get_verification_key(),
                algorithms=[self.settings.JWT_ALGORITHM],
            )
        except ExpiredSignatureError as e:
            logger.warning("Token expired", extra={"error": str(e)})
            raise TokenExpiredException(token, "Token has expired") from e
        except (DecodeError, InvalidTokenError) as e:
            logger.warning(
                "Token validation failed",
                extra={"error": str(e), "error_type": type(e).__name__},
            )
            raise InvalidTokenException(token, "Invalid token") from e
        else:
            logger.debug(
                "Token verified successfully",
                extra={"user_id": payload.get("user_id"), "type": payload.get("type")},
            )
            return payload

    async def is_blacklisted(self, token: str) -> bool:
        """
        Check if a token has been blacklisted.

        Tokens are blacklisted when users log out or when tokens are revoked.

        Parameters
        ----------
        token : str
            The JWT token to check.

        Returns
        -------
        bool
            True if token is blacklisted, False otherwise.

        Examples
        --------
        >>> if await jwt_service.is_blacklisted(token):
        ...     raise InvalidTokenException("Token has been revoked")

        Notes
        -----
        Returns False if Redis client is not configured.
        Blacklist uses Redis with token expiration matching JWT expiration.
        """
        if not self.redis_client:
            logger.debug("Blacklist check skipped - Redis not configured")
            return False

        try:
            # Use token hash as key to save space
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            key = f"blacklist:{token_hash}"

            is_blacklisted = await self.redis_client.exists(key)

            if is_blacklisted:
                logger.info("Token is blacklisted", extra={"token_hash": token_hash})

            return bool(is_blacklisted)

        except Exception:
            logger.exception("Blacklist check failed")
            # Fail open - don't block user if Redis is down
            return False

    async def blacklist_token(self, token: str) -> None:
        """
        Add a token to the blacklist.

        Used when users log out or when tokens need to be revoked.

        Parameters
        ----------
        token : str
            The JWT token to blacklist.

        Examples
        --------
        >>> await jwt_service.blacklist_token(token)

        Notes
        -----
        Does nothing if Redis client is not configured.
        Token is blacklisted until its natural expiration time.
        Uses SHA256 hash of token as Redis key to save space.
        """
        if not self.redis_client:
            logger.debug("Token blacklist skipped - Redis not configured")
            return

        try:
            # Decode token to get expiration
            payload = jwt.decode(
                token,
                self._get_verification_key(),
                algorithms=[self.settings.JWT_ALGORITHM],
                options={"verify_exp": False},  # Don't fail on expired tokens
            )

            exp = payload.get("exp")
            if not exp:
                logger.warning("Token has no expiration claim, cannot blacklist")
                return

            # Calculate TTL (time to live) in seconds
            now = datetime.now(UTC)
            expiration_time = datetime.fromtimestamp(exp, UTC)
            ttl = int((expiration_time - now).total_seconds())

            if ttl <= 0:
                logger.debug("Token already expired, no need to blacklist")
                return

            # Use token hash as key
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            key = f"blacklist:{token_hash}"

            # Store in Redis with expiration matching token expiration
            await self.redis_client.setex(key, ttl, "1")

            logger.info(
                "Token blacklisted",
                extra={
                    "token_hash": token_hash,
                    "user_id": payload.get("user_id"),
                    "ttl_seconds": ttl,
                },
            )

        except Exception:
            logger.exception("Failed to blacklist token")
            # Don't raise - blacklisting is best-effort

    async def refresh_access_token(self, refresh_token: str) -> tuple[str, int]:
        """
        Create a new access token from a refresh token.

        Parameters
        ----------
        refresh_token : str
            Valid refresh token.

        Returns
        -------
        tuple[str, int]
            A tuple containing the new access token and its expiration timestamp.

        Raises
        ------
        InvalidTokenException
            If refresh token is invalid or not a refresh token type.
        TokenExpiredException
            If refresh token has expired.

        Examples
        --------
        >>> new_access_token, expires_at = await jwt_service.refresh_access_token(
        ...     refresh_token
        ... )

        Notes
        -----
        Validates that token type is "refresh".
        Checks if token is blacklisted.
        """
        # Verify refresh token
        claims = await self.verify_token(refresh_token)

        # Check if it's actually a refresh token
        if claims.get("type") != "refresh":
            raise InvalidTokenException(refresh_token, "Token is not a refresh token")

        # Check blacklist
        if await self.is_blacklisted(refresh_token):
            raise InvalidTokenException(refresh_token, "Refresh token has been revoked")

        # Create new access token with same claims
        return await self.create_access_token(
            user_id=claims["user_id"],
            role=claims["role"],
            username=claims.get("username", ""),  # Username is required now
            email=claims.get("email"),  # Email is optional
        )

    async def create_invitation_token(
        self,
        membership_id: str,
        group_id: str,
        invited_user_id: str,
        inviter_id: str,
        expire_hours: int = 72,
    ) -> tuple[str, int]:
        """
        Create a JWT invitation token for group membership.

        Invitation tokens are used to securely accept group invitations.
        They contain claims about the invitation and expire after a set time.
        Default expiration is 72 hours (3 days).

        Parameters
        ----------
        membership_id : str
            The membership's public UUID.
        group_id : str
            The group's public UUID or MongoDB ObjectId.
        invited_user_id : str
            The invited user's MongoDB ObjectId.
        inviter_id : str
            The inviter's MongoDB ObjectId.
        expire_hours : int, optional
            Token expiration in hours (default: 72 hours / 3 days).

        Returns
        -------
        tuple[str, int]
            A tuple containing the encoded JWT invitation token and its expiration timestamp.

        Examples
        --------
        >>> token, expires_at = await jwt_service.create_invitation_token(
        ...     membership_id="550e8400-e29b-41d4-a716-446655440000",
        ...     group_id="507f1f77bcf86cd799439011",
        ...     invited_user_id="507f1f77bcf86cd799439012",
        ...     inviter_id="507f1f77bcf86cd799439013",
        ... )
        >>> print(expires_at)
        1766002166

        Notes
        -----
        Token claims included:
        - membership_id: Membership UUID to accept
        - group_id: Group identifier
        - invited_user_id: Who was invited
        - inviter_id: Who sent the invitation
        - exp: Expiration timestamp
        - iat: Issued at timestamp
        - type: Token type ("group_invitation")

        Security features:
        - Cryptographically signed (cannot be forged)
        - Auto-expires (no manual cleanup needed)
        - Contains all context needed for validation
        - Uses same JWT infrastructure as auth tokens
        """
        now = datetime.now(UTC)
        expiration = now + timedelta(hours=expire_hours)
        expiration_timestamp = int(expiration.timestamp())

        claims: dict[str, Any] = {
            "membership_id": membership_id,
            "group_id": group_id,
            "invited_user_id": invited_user_id,
            "inviter_id": inviter_id,
            "exp": expiration,
            "iat": now,
            "type": "group_invitation",
        }

        token = jwt.encode(
            claims,
            self._get_signing_key(),
            algorithm=self.settings.JWT_ALGORITHM,
        )

        logger.debug(
            "Invitation token created",
            extra={
                "membership_id": membership_id,
                "group_id": group_id,
                "invited_user_id": invited_user_id,
                "expires_in_hours": expire_hours,
            },
        )

        # PyJWT 2.x returns str, but mypy needs explicit cast for type checking
        token_str = str(token) if isinstance(token, bytes) else token
        return token_str, expiration_timestamp

    async def verify_invitation_token(
        self,
        token: str,
        membership_id: str,
        group_id: str,
        invited_user_id: str,
    ) -> dict[str, Any]:
        """
        Verify and validate a group invitation token.

        Validates the token signature, expiration, type, and claims match.
        All parameters must match the token's claims for validation to succeed.

        Parameters
        ----------
        token : str
            The JWT invitation token to verify.
        membership_id : str
            Expected membership UUID.
        group_id : str
            Expected group ID (UUID or ObjectId).
        invited_user_id : str
            Expected invited user's ObjectId.

        Returns
        -------
        dict[str, Any]
            Decoded token claims if validation succeeds.

        Raises
        ------
        TokenExpiredException
            If the invitation token has expired.
        InvalidTokenException
            If token signature is invalid, not an invitation token,
            or claims don't match expected values.

        Examples
        --------
        >>> claims = await jwt_service.verify_invitation_token(
        ...     token=invitation_token,
        ...     membership_id="550e8400-e29b-41d4-a716-446655440000",
        ...     group_id="507f1f77bcf86cd799439011",
        ...     invited_user_id="507f1f77bcf86cd799439012",
        ... )
        >>> print(claims["inviter_id"])
        '507f1f77bcf86cd799439013'

        Notes
        -----
        Validation checks performed:
        1. Token signature is valid (not forged)
        2. Token has not expired
        3. Token type is "group_invitation"
        4. membership_id claim matches provided value
        5. group_id claim matches provided value
        6. invited_user_id claim matches provided value

        This prevents:
        - Using expired invitations
        - Using invitations for different groups/users
        - Forging invitation tokens
        - Replaying tokens from other invitations
        """
        # First verify token signature and expiration
        claims = await self.verify_token(token)

        # Verify token type
        if claims.get("type") != "group_invitation":
            raise InvalidTokenException(token, "Token is not a group invitation token")

        # Verify claims match expected values
        if claims.get("membership_id") != membership_id:
            logger.warning(
                "Invitation token membership_id mismatch",
                extra={
                    "expected": membership_id,
                    "actual": claims.get("membership_id"),
                },
            )
            raise InvalidTokenException(token, "Invitation token does not match this membership")

        if claims.get("group_id") != group_id:
            logger.warning(
                "Invitation token group_id mismatch",
                extra={
                    "expected": group_id,
                    "actual": claims.get("group_id"),
                },
            )
            raise InvalidTokenException(token, "Invitation token does not match this group")

        if claims.get("invited_user_id") != invited_user_id:
            logger.warning(
                "Invitation token user_id mismatch",
                extra={
                    "expected": invited_user_id,
                    "actual": claims.get("invited_user_id"),
                },
            )
            raise InvalidTokenException(token, "Invitation token does not match this user")

        logger.info(
            "Invitation token verified successfully",
            extra={
                "membership_id": membership_id,
                "group_id": group_id,
                "invited_user_id": invited_user_id,
            },
        )

        return claims
