"""
Application settings module for kifekwa framework.

This module provides centralized configuration management using Pydantic Settings.
All configuration values are loaded from environment variables with sensible defaults.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    This class provides type-safe configuration with validation.
    Values are loaded from .env file and environment variables.

    Attributes
    ----------
    APP_NAME : str
        Name of the application.
    API_VERSION : str
        Current API version.
    ENVIRONMENT : Literal["development", "staging", "production"]
        Current environment mode.
    DEBUG : bool
        Debug mode flag (auto-disabled in production).
    HOST : str
        Server host address.
    PORT : int
        Server port number.

    Examples
    --------
    >>> settings = get_settings()
    >>> print(settings.MONGODB_URL)
    mongodb://localhost:27017/kifekwa
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ==========================================================================
    # APPLICATION
    # ==========================================================================

    APP_NAME: str = Field(
        default="kifekwa",
        description="Application name",
    )
    API_VERSION: str = Field(
        default="1.0.0",
        description="API version",
    )
    ENVIRONMENT: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Environment mode",
    )
    DEBUG: bool = Field(
        default=True,
        description="Debug mode (auto-disabled in production)",
    )
    HOST: str = Field(
        default="127.0.0.1",
        description="Server host",
    )
    PORT: int = Field(
        default=8000,
        description="Server port",
        ge=1,
        le=65535,
    )

    # ==========================================================================
    # DATABASE - MONGODB
    # ==========================================================================

    MONGODB_URL: str = Field(
        default="mongodb://localhost:27017/kifekwa",
        description="MongoDB connection URL",
    )
    MONGODB_DB_NAME: str = Field(
        default="kifekwa",
        description="MongoDB database name",
    )
    MONGODB_MIN_POOL_SIZE: int = Field(
        default=10,
        description="Minimum connection pool size",
        ge=1,
    )
    MONGODB_MAX_POOL_SIZE: int = Field(
        default=50,
        description="Maximum connection pool size",
        ge=1,
    )

    # ==========================================================================
    # DATABASE - REDIS
    # ==========================================================================

    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    REDIS_PASSWORD: str | None = Field(
        default=None,
        description="Redis password (if required)",
    )

    # ==========================================================================
    # SECURITY - JWT
    # ==========================================================================

    JWT_SECRET_KEY: str = Field(
        default="your-super-secret-key-change-me-in-production",
        description="JWT secret key for token signing (used for HS256)",
        min_length=32,
    )
    JWT_ALGORITHM: str = Field(
        default="RS256",
        description="JWT signing algorithm (HS256 or RS256)",
    )
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Access token expiration in minutes",
        ge=1,
    )
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="Refresh token expiration in days",
        ge=1,
    )
    JWT_PRIVATE_KEY_PATH: str | None = Field(
        default=None,
        description="Path to RSA private key file for RS256 (PEM format)",
    )
    JWT_PUBLIC_KEY_PATH: str | None = Field(
        default=None,
        description="Path to RSA public key file for RS256 (PEM format)",
    )
    JWT_PRIVATE_KEY: str | None = Field(
        default=None,
        description="RSA private key content for RS256 (PEM format, inline)",
    )
    JWT_PUBLIC_KEY: str | None = Field(
        default=None,
        description="RSA public key content for RS256 (PEM format, inline)",
    )

    # ==========================================================================
    # PASSWORD HASHING
    # ==========================================================================

    BCRYPT_COST: int = Field(
        default=12,
        description="Bcrypt cost factor (higher = more secure but slower)",
        ge=4,
        le=31,
    )

    # ==========================================================================
    # CRUD CONFIGURATION
    # ==========================================================================

    ENABLE_EXTERNAL_CONFIG: bool = Field(
        default=False,
        description="Enable external YAML configuration",
    )
    
    # ==========================================================================
    # HOT RELOAD
    # ==========================================================================

    ENABLE_HOT_RELOAD: bool = Field(
        default=True,
        description="Enable hot reload (development only)",
    )

    # ==========================================================================
    # ADMIN UI
    # ==========================================================================

    ADMIN_UI_GLOBAL: bool = Field(
        default=False,
        description="Global admin UI toggle",
    )
    ADMIN_UI_PREFIX: str = Field(
        default="/admin",
        description="Admin UI URL prefix",
    )
    ADMIN_UI_TEMPLATES_DIR: str = Field(
        default="app/templates",
        description="Admin UI templates directory",
    )
    ADMIN_UI_PAGE_SIZE: int = Field(
        default=20,
        description="Admin UI default pagination size",
        ge=1,
    )
    ADMIN_UI_MAX_PAGE_SIZE: int = Field(
        default=100,
        description="Admin UI maximum page size",
        ge=1,
    )
    ADMIN_UI_REQUIRE_ADMIN: bool = Field(
        default=True,
        description="Require admin role for admin UI access",
    )

    # ==========================================================================
    # RATE LIMITING
    # ==========================================================================

    ENABLE_RATE_LIMITING: bool = Field(
        default=True,
        description="Enable rate limiting",
    )
    DEFAULT_RATE_LIMIT: str = Field(
        default="100/hour",
        description="Default rate limit",
    )
    AUTH_RATE_LIMIT: str = Field(
        default="5/minute",
        description="Authentication endpoints rate limit",
    )

    # ==========================================================================
    # BRUTE FORCE PROTECTION
    # ==========================================================================

    BRUTE_FORCE_MAX_ATTEMPTS: int = Field(
        default=5,
        description="Maximum failed login attempts before blocking",
        ge=1,
    )
    BRUTE_FORCE_BLOCK_DURATION: int = Field(
        default=900,
        description="Block duration in seconds (default: 900 = 15 minutes)",
        ge=60,
    )
    BRUTE_FORCE_ATTEMPT_WINDOW: int = Field(
        default=300,
        description="Time window to count attempts in seconds (default: 300 = 5 minutes)",
        ge=60,
    )

    # ==========================================================================
    # FILE UPLOAD
    # ==========================================================================

    UPLOAD_DIR: str = Field(
        default="uploads",
        description="Upload directory path",
    )
    MAX_FILE_SIZE: int = Field(
        default=5242880,
        description="Maximum file size in bytes (default: 5MB)",
        ge=1,
    )
    ALLOWED_EXTENSIONS: str = Field(
        default="jpg,jpeg,png,gif,webp,pdf",
        description="Allowed file extensions (comma-separated)",
    )
    ENABLE_IMAGE_OPTIMIZATION: bool = Field(
        default=True,
        description="Enable image optimization and compression",
    )
    GENERATE_THUMBNAILS: bool = Field(
        default=True,
        description="Generate thumbnails for uploaded images",
    )
    THUMBNAIL_SIZES: str = Field(
        default="150x150,300x300,600x600",
        description="Thumbnail sizes in widthxheight format (comma-separated)",
    )
    IMAGE_QUALITY: int = Field(
        default=85,
        description="JPEG quality for optimized images (1-100)",
        ge=1,
        le=100,
    )
    MAX_IMAGE_DIMENSION: int = Field(
        default=4096,
        description="Maximum width or height for uploaded images (auto-resize)",
        ge=100,
    )

    # ==========================================================================
    # LOGGING
    # ==========================================================================

    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )
    LOG_FORMAT: Literal["json", "text"] = Field(
        default="json",
        description="Log format",
    )

    # ==========================================================================
    # CORS
    # ==========================================================================

    CORS_ORIGINS: str = Field(
        default="http://localhost:3000,http://localhost:8000",
        description="Allowed CORS origins (comma-separated)",
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(
        default=True,
        description="Allow credentials in CORS requests",
    )
    CORS_ALLOW_METHODS: str = Field(
        default="GET,POST,PUT,PATCH,DELETE,OPTIONS",
        description="Allowed HTTP methods for CORS (comma-separated)",
    )
    CORS_ALLOW_HEADERS: str = Field(
        default="*",
        description="Allowed headers for CORS (comma-separated or *)",
    )
    CORS_EXPOSE_HEADERS: str = Field(
        default="",
        description="Headers to expose in CORS responses (comma-separated)",
    )
    CORS_MAX_AGE: int = Field(
        default=600,
        description="Maximum age (in seconds) for CORS preflight cache",
        ge=0,
    )

    # ==========================================================================
    # TESTING
    # ==========================================================================

    TEST_MONGODB_URL: str = Field(
        default="mongodb://localhost:27017/fastforge_test",
        description="Test MongoDB connection URL",
    )
    TEST_MONGODB_DB_NAME: str = Field(
        default="fastforge_test",
        description="Test MongoDB database name",
    )

    # ==========================================================================
    # VALIDATORS
    # ==========================================================================

    @field_validator("DEBUG", mode="before")
    @classmethod
    def disable_debug_in_production(cls, v: bool, info: ValidationInfo) -> bool:
        """
        Automatically disable debug mode in production environment.

        Parameters
        ----------
        v : bool
            The debug value from environment.
        info : ValidationInfo
            Validation context containing other field values.

        Returns
        -------
        bool
            False if environment is production, otherwise the original value.
        """
        # Access other fields via info.data
        if info.data.get("ENVIRONMENT") == "production":
            return False
        return v

    @field_validator("ENABLE_HOT_RELOAD", mode="before")
    @classmethod
    def disable_hot_reload_in_production(cls, v: bool, info: ValidationInfo) -> bool:
        """
        Automatically disable hot reload in production environment.

        Parameters
        ----------
        v : bool
            The hot reload value from environment.
        info : ValidationInfo
            Validation context containing other field values.

        Returns
        -------
        bool
            False if environment is production, otherwise the original value.
        """
        if info.data.get("ENVIRONMENT") == "production":
            return False
        return v

    # ==========================================================================
    # COMPUTED PROPERTIES
    # ==========================================================================

    @property
    def mongodb_url_str(self) -> str:
        """
        Get MongoDB URL as string.

        Returns
        -------
        str
            MongoDB connection URL as string.
        """
        return str(self.MONGODB_URL)

    @property
    def redis_url_str(self) -> str:
        """
        Get Redis URL as string.

        Returns
        -------
        str
            Redis connection URL as string.
        """
        return str(self.REDIS_URL)

    @property
    def cors_origins_list(self) -> list[str]:
        """
        Get CORS origins as a list.

        Returns
        -------
        list[str]
            List of allowed CORS origins.
        """
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def cors_methods_list(self) -> list[str]:
        """
        Get CORS allowed methods as a list.

        Returns
        -------
        list[str]
            List of allowed HTTP methods for CORS.
        """
        return [method.strip() for method in self.CORS_ALLOW_METHODS.split(",") if method.strip()]

    @property
    def cors_headers_list(self) -> list[str] | str:
        """
        Get CORS allowed headers as a list or wildcard.

        Returns
        -------
        list[str] | str
            List of allowed headers or "*" for all headers.
        """
        if self.CORS_ALLOW_HEADERS.strip() == "*":
            return "*"
        return [header.strip() for header in self.CORS_ALLOW_HEADERS.split(",") if header.strip()]

    @property
    def cors_expose_headers_list(self) -> list[str]:
        """
        Get CORS expose headers as a list.

        Returns
        -------
        list[str]
            List of headers to expose in CORS responses.
        """
        if not self.CORS_EXPOSE_HEADERS.strip():
            return []
        return [
            header.strip() for header in self.CORS_EXPOSE_HEADERS.split(",") if header.strip()
        ]

    @property
    def allowed_extensions_list(self) -> list[str]:
        """
        Get allowed file extensions as a list.

        Returns
        -------
        list[str]
            List of allowed file extensions.
        """
        return [ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(",")]

    @property
    def thumbnail_sizes_list(self) -> list[tuple[int, int]]:
        """
        Get thumbnail sizes as a list of (width, height) tuples.

        Returns
        -------
        list[tuple[int, int]]
            List of thumbnail sizes.
        """
        sizes = []
        for size_str in self.THUMBNAIL_SIZES.split(","):
            try:
                width, height = size_str.strip().split("x")
                sizes.append((int(width), int(height)))
            except ValueError:
                continue
        return sizes

    @property
    def is_development(self) -> bool:
        """
        Check if running in development mode.

        Returns
        -------
        bool
            True if environment is development.
        """
        return self.ENVIRONMENT == "development"

    @property
    def is_production(self) -> bool:
        """
        Check if running in production mode.

        Returns
        -------
        bool
            True if environment is production.
        """
        return self.ENVIRONMENT == "production"

    @property
    def is_testing(self) -> bool:
        """
        Check if running in test mode.

        Returns
        -------
        bool
            True if environment is staging (used for testing).
        """
        return self.ENVIRONMENT == "staging"


@lru_cache
def get_settings() -> Settings:
    """
    Get cached application settings instance.

    This function uses LRU cache to ensure settings are loaded only once.
    Use `get_settings.cache_clear()` to reload settings if needed.

    Returns
    -------
    Settings
        Cached Settings instance.

    Examples
    --------
    >>> settings = get_settings()
    >>> print(settings.APP_NAME)
    kifekwa

    >>> # Clear cache to reload settings
    >>> get_settings.cache_clear()
    >>> settings = get_settings()
    """
    return Settings()
