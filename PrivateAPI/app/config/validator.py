"""
Configuration validator for kifekwa framework.

This module provides validation for external configurations using Pydantic schemas,
with inconsistency detection and clear error messages.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.config.yaml_loader import load_yaml_config

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseConfig(BaseModel):
    """Database configuration schema."""

    host: str = Field(..., description="Database host address")
    port: int = Field(..., ge=1, le=65535, description="Database port number")
    name: str = Field(..., min_length=1, description="Database name")
    username: str | None = Field(None, description="Database username")
    password: str | None = Field(None, description="Database password")
    pool_size: int = Field(10, ge=1, le=100, description="Connection pool size")
    timeout: int = Field(30, ge=1, description="Connection timeout in seconds")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate database name format."""
        if not v.replace("_", "").replace("-", "").isalnum():
            msg = (
                "Database name must contain only alphanumeric characters, underscores, and hyphens"
            )
            raise ValueError(msg)
        return v


class CacheConfig(BaseModel):
    """Cache configuration schema."""

    enabled: bool = Field(True, description="Enable caching")
    ttl: int = Field(300, ge=1, description="Time to live in seconds")
    max_size: int = Field(1000, ge=1, description="Maximum cache size")
    backend: str = Field("redis", description="Cache backend")

    @field_validator("backend")
    @classmethod
    def validate_backend(cls, v: str) -> str:
        """Validate cache backend."""
        allowed = {"redis", "memcached", "memory"}
        if v.lower() not in allowed:
            msg = f"Cache backend must be one of: {', '.join(allowed)}"
            raise ValueError(msg)
        return v.lower()


class SecurityConfig(BaseModel):
    """Security configuration schema."""

    jwt_secret: str = Field(..., min_length=32, description="JWT secret key")
    jwt_algorithm: str = Field("HS256", description="JWT algorithm")
    access_token_expire: int = Field(30, ge=1, description="Access token expiration (minutes)")
    refresh_token_expire: int = Field(7, ge=1, description="Refresh token expiration (days)")
    cors_origins: list[str] = Field(default_factory=list, description="CORS allowed origins")

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_algorithm(cls, v: str) -> str:
        """Validate JWT algorithm."""
        allowed = {"HS256", "HS384", "HS512", "RS256", "RS384", "RS512"}
        if v.upper() not in allowed:
            msg = f"JWT algorithm must be one of: {', '.join(allowed)}"
            raise ValueError(msg)
        return v.upper()


class AppConfig(BaseModel):
    """Application configuration schema."""

    name: str = Field(..., min_length=1, description="Application name")
    version: str = Field("1.0.0", description="Application version")
    debug: bool = Field(False, description="Debug mode")
    environment: str = Field("development", description="Environment")
    host: str = Field("127.0.0.1", description="Server host")
    port: int = Field(8000, ge=1, le=65535, description="Server port")

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment value."""
        allowed = {"development", "staging", "production"}
        if v.lower() not in allowed:
            msg = f"Environment must be one of: {', '.join(allowed)}"
            raise ValueError(msg)
        return v.lower()


class FullConfig(BaseModel):
    """Complete configuration schema."""

    app: AppConfig
    database: DatabaseConfig | None = None
    cache: CacheConfig | None = None
    security: SecurityConfig | None = None


class ValidationResult:
    """
    Result of configuration validation.

    Attributes
    ----------
    valid : bool
        Whether the configuration is valid
    errors : list[str]
        List of validation errors
    warnings : list[str]
        List of validation warnings
    config : dict[str, Any] | None
        Validated configuration if valid
    """

    def __init__(
        self,
        valid: bool,
        errors: list[str] | None = None,
        warnings: list[str] | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        """
        Initialize validation result.

        Parameters
        ----------
        valid : bool
            Whether validation passed
        errors : list[str] | None, optional
            Validation errors, by default None
        warnings : list[str] | None, optional
            Validation warnings, by default None
        config : dict[str, Any] | None, optional
            Validated configuration, by default None
        """
        self.valid = valid
        self.errors = errors or []
        self.warnings = warnings or []
        self.config = config

    def __bool__(self) -> bool:
        """Return validation status."""
        return self.valid

    def __repr__(self) -> str:
        """Return a string representation."""
        status = "Valid" if self.valid else "Invalid"
        return (
            f"ValidationResult(status={status}, errors={len(self.errors)}, "
            f"warnings={len(self.warnings)})"
        )


class ConfigValidator:
    """
    Configuration validator with Pydantic schemas.

    This class validates external configurations, detects inconsistencies,
    and provides clear error messages.

    Examples
    --------
    >>> validator = ConfigValidator()
    >>> config = {"app": {"name": "MyApp", "port": 8000}}
    >>> result = validator.validate(config)
    >>> if result:
    ...     print("Configuration is valid")
    """

    def __init__(self, schema: type[BaseModel] | None = None, strict: bool = True) -> None:
        """
        Initialize the configuration validator.

        Parameters
        ----------
        schema : type[BaseModel] | None, optional
            Pydantic schema to validate against, by default FullConfig
        strict : bool, optional
            If True, raise exception on validation errors, by default True
        """
        self.schema = schema or FullConfig
        self.strict = strict

    def validate(
        self,
        config: dict[str, Any],
        detect_inconsistencies: bool = True,
    ) -> ValidationResult:
        """
        Validate configuration against schema.

        Parameters
        ----------
        config : dict[str, Any]
            Configuration dictionary to validate
        detect_inconsistencies : bool, optional
            Whether to detect inconsistencies, by default True

        Returns
        -------
        ValidationResult
            Validation result with errors and warnings

        Raises
        ------
        ValidationError
            If validation fails and strict mode is enabled
        """
        errors: list[str] = []
        warnings: list[str] = []

        # Validate with Pydantic schema
        try:
            validated = self.schema(**config)
            validated_config = validated.model_dump()
        except ValidationError as e:
            errors.extend(self._format_pydantic_errors(e))
            if self.strict:
                raise
            return ValidationResult(valid=False, errors=errors)

        # Detect inconsistencies
        if detect_inconsistencies:
            inconsistencies = self._detect_inconsistencies(validated_config)
            warnings.extend(inconsistencies)

        is_valid = len(errors) == 0
        return ValidationResult(
            valid=is_valid,
            errors=errors,
            warnings=warnings,
            config=validated_config if is_valid else None,
        )

    def validate_file(
        self,
        file_path: str | Path,
        detect_inconsistencies: bool = True,
    ) -> ValidationResult:
        """
        Validate configuration from a YAML file.

        Parameters
        ----------
        file_path : str | Path
            Path to YAML configuration file
        detect_inconsistencies : bool, optional
            Whether to detect inconsistencies, by default True

        Returns
        -------
        ValidationResult
            Validation result with errors and warnings
        """
        try:
            config = load_yaml_config(file_path, validate=False)
        except Exception as e:
            return ValidationResult(
                valid=False,
                errors=[f"Failed to load YAML file: {e!s}"],
            )

        return self.validate(config, detect_inconsistencies=detect_inconsistencies)

    def _format_pydantic_errors(self, error: ValidationError) -> list[str]:
        """
        Format Pydantic validation errors into clear messages.

        Parameters
        ----------
        error : ValidationError
            Pydantic validation error

        Returns
        -------
        list[str]
            List of formatted error messages
        """
        errors = []
        for err in error.errors():
            location = ".".join(str(loc) for loc in err["loc"])
            msg = err["msg"]
            error_type = err["type"]

            # Create clear error message
            if error_type == "missing":
                errors.append(f"Missing required field: '{location}'")
            elif error_type == "value_error":
                errors.append(f"Invalid value for '{location}': {msg}")
            elif error_type in ("int_parsing", "float_parsing", "bool_parsing"):
                errors.append(f"Invalid type for '{location}': expected {error_type.split('_')[0]}")
            elif error_type == "string_too_short":
                errors.append(f"Value for '{location}' is too short: {msg}")
            elif error_type == "string_too_long":
                errors.append(f"Value for '{location}' is too long: {msg}")
            elif error_type in (
                "greater_than",
                "greater_than_equal",
                "less_than",
                "less_than_equal",
            ):
                errors.append(f"Value for '{location}' is out of range: {msg}")
            else:
                errors.append(f"Validation error for '{location}': {msg}")

        return errors

    def _detect_inconsistencies(self, config: dict[str, Any]) -> list[str]:
        """
        Detect inconsistencies in the configuration.

        Parameters
        ----------
        config : dict[str, Any]
            Validated configuration dictionary

        Returns
        -------
        list[str]
            List of warning messages for detected inconsistencies
        """
        warnings = []

        # Check app config inconsistencies
        if "app" in config:
            app = config["app"]

            # Debug mode in production
            if app.get("environment") == "production" and app.get("debug") is True:
                warnings.append(
                    "Inconsistency: Debug mode is enabled in production environment. "
                    "This is not recommended for security and performance reasons."
                )

            # Port conflicts
            if app.get("port") == 80 and app.get("environment") == "development":  # noqa: PLR2004
                warnings.append(
                    "Warning: Using port 80 in development environment may require root privileges."
                )

        # Check database config inconsistencies
        if config.get("database"):
            db = config["database"]

            # Pool size vs environment
            if "app" in config:
                env = config["app"].get("environment")
                pool_size = db.get("pool_size", 10)

                if env == "production" and pool_size < 20:  # noqa: PLR2004
                    warnings.append(
                        f"Warning: Database pool size ({pool_size}) may be too small "
                        "for production environment. Consider increasing it for better performance."
                    )

            # Timeout too small
            if db.get("timeout", 30) < 5:  # noqa: PLR2004
                warnings.append(
                    "Warning: Database timeout is very small (<5s). "
                    "This may cause connection issues with slow networks."
                )

        # Check cache config inconsistencies
        if config.get("cache"):
            cache = config["cache"]

            # Cache disabled but configured
            if not cache.get("enabled", True):
                warnings.append(
                    "Info: Cache is disabled but configuration is provided. "
                    "Remove cache config if not needed."
                )

            # Very short TTL
            if cache.get("ttl", 300) < 10:  # noqa: PLR2004
                warnings.append(
                    "Warning: Cache TTL is very short (<10s). "
                    "This may reduce caching effectiveness."
                )

        # Check security config inconsistencies
        if config.get("security"):
            sec = config["security"]

            # Short JWT secret
            if len(sec.get("jwt_secret", "")) < 64:  # noqa: PLR2004
                warnings.append(
                    "Warning: JWT secret is shorter than 64 characters. "
                    "Consider using a longer secret for better security."
                )

            # Long token expiration in production
            if "app" in config and config["app"].get("environment") == "production":
                access_expire = sec.get("access_token_expire", 30)
                if access_expire > 60:  # noqa: PLR2004
                    warnings.append(
                        f"Warning: Access token expiration ({access_expire} minutes) "
                        "is quite long for production. Consider reducing it for better security."
                    )

        return warnings


def validate_config(
    config: dict[str, Any],
    schema: type[BaseModel] | None = None,
    strict: bool = True,
) -> ValidationResult:
    """
    Validate configuration dictionary.

    Convenience function for quick validation.

    Parameters
    ----------
    config : dict[str, Any]
        Configuration to validate
    schema : type[BaseModel] | None, optional
        Pydantic schema to use, by default FullConfig
    strict : bool, optional
        Whether to raise on errors, by default True

    Returns
    -------
    ValidationResult
        Validation result

    Examples
    --------
    >>> config = {"app": {"name": "MyApp"}}
    >>> result = validate_config(config, strict=False)
    >>> if not result:
    ...     print(f"Errors: {result.errors}")
    """
    validator = ConfigValidator(schema=schema, strict=strict)
    return validator.validate(config)
