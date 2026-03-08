"""
Tests for configuration validator.

This module tests the ConfigValidator class, Pydantic schemas,
ValidationResult, and inconsistency detection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError

from app.config.validator import (
    AppConfig,
    CacheConfig,
    ConfigValidator,
    DatabaseConfig,
    FullConfig,
    SecurityConfig,
    ValidationResult,
    validate_config,
)

if TYPE_CHECKING:
    from pathlib import Path


class TestDatabaseConfig:
    """Test DatabaseConfig schema."""

    def test_valid_database_config(self) -> None:
        """Test valid database configuration."""
        config = DatabaseConfig(
            host="localhost",
            port=27017,
            name="testdb",
            username="user",
            password="pass",
            pool_size=20,
            timeout=60,
        )
        assert config.host == "localhost"
        assert config.port == 27017
        assert config.name == "testdb"
        assert config.pool_size == 20
        assert config.timeout == 60

    def test_database_config_defaults(self) -> None:
        """Test database configuration with defaults."""
        config = DatabaseConfig(host="localhost", port=27017, name="testdb")
        assert config.username is None
        assert config.password is None
        assert config.pool_size == 10
        assert config.timeout == 30

    def test_database_config_invalid_port(self) -> None:
        """Test database configuration with invalid port."""
        with pytest.raises(ValidationError) as exc_info:
            DatabaseConfig(host="localhost", port=70000, name="testdb")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("port",) for err in errors)

    def test_database_config_invalid_name(self) -> None:
        """Test database configuration with invalid name."""
        with pytest.raises(ValidationError) as exc_info:
            DatabaseConfig(host="localhost", port=27017, name="test@db!")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("name",) for err in errors)

    def test_database_config_empty_name(self) -> None:
        """Test database configuration with empty name."""
        with pytest.raises(ValidationError) as exc_info:
            DatabaseConfig(host="localhost", port=27017, name="")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("name",) for err in errors)


class TestCacheConfig:
    """Test CacheConfig schema."""

    def test_valid_cache_config(self) -> None:
        """Test valid cache configuration."""
        config = CacheConfig(enabled=True, ttl=600, max_size=5000, backend="redis")
        assert config.enabled is True
        assert config.ttl == 600
        assert config.max_size == 5000
        assert config.backend == "redis"

    def test_cache_config_defaults(self) -> None:
        """Test cache configuration with defaults."""
        config = CacheConfig()
        assert config.enabled is True
        assert config.ttl == 300
        assert config.max_size == 1000
        assert config.backend == "redis"

    def test_cache_config_invalid_backend(self) -> None:
        """Test cache configuration with invalid backend."""
        with pytest.raises(ValidationError) as exc_info:
            CacheConfig(backend="invalid")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("backend",) for err in errors)

    def test_cache_config_backend_case_insensitive(self) -> None:
        """Test cache backend is case insensitive."""
        config = CacheConfig(backend="REDIS")
        assert config.backend == "redis"


class TestSecurityConfig:
    """Test SecurityConfig schema."""

    def test_valid_security_config(self) -> None:
        """Test valid security configuration."""
        config = SecurityConfig(
            jwt_secret="a" * 32,
            jwt_algorithm="HS256",
            access_token_expire=60,
            refresh_token_expire=14,
            cors_origins=["http://localhost:3000"],
        )
        assert len(config.jwt_secret) == 32
        assert config.jwt_algorithm == "HS256"
        assert config.access_token_expire == 60
        assert len(config.cors_origins) == 1

    def test_security_config_defaults(self) -> None:
        """Test security configuration with defaults."""
        config = SecurityConfig(jwt_secret="a" * 32)
        assert config.jwt_algorithm == "HS256"
        assert config.access_token_expire == 30
        assert config.refresh_token_expire == 7
        assert config.cors_origins == []

    def test_security_config_short_secret(self) -> None:
        """Test security configuration with short secret."""
        with pytest.raises(ValidationError) as exc_info:
            SecurityConfig(jwt_secret="short")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("jwt_secret",) for err in errors)

    def test_security_config_invalid_algorithm(self) -> None:
        """Test security configuration with invalid algorithm."""
        with pytest.raises(ValidationError) as exc_info:
            SecurityConfig(jwt_secret="a" * 32, jwt_algorithm="INVALID")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("jwt_algorithm",) for err in errors)

    def test_security_config_algorithm_case_insensitive(self) -> None:
        """Test JWT algorithm is case insensitive."""
        config = SecurityConfig(jwt_secret="a" * 32, jwt_algorithm="hs256")
        assert config.jwt_algorithm == "HS256"


class TestAppConfig:
    """Test AppConfig schema."""

    def test_valid_app_config(self) -> None:
        """Test valid application configuration."""
        config = AppConfig(
            name="TestApp",
            version="2.0.0",
            debug=True,
            environment="development",
            host="0.0.0.0",
            port=9000,
        )
        assert config.name == "TestApp"
        assert config.version == "2.0.0"
        assert config.debug is True
        assert config.environment == "development"
        assert config.port == 9000

    def test_app_config_defaults(self) -> None:
        """Test application configuration with defaults."""
        config = AppConfig(name="TestApp")
        assert config.version == "1.0.0"
        assert config.debug is False
        assert config.environment == "development"
        assert config.host == "127.0.0.1"
        assert config.port == 8000

    def test_app_config_invalid_environment(self) -> None:
        """Test application configuration with invalid environment."""
        with pytest.raises(ValidationError) as exc_info:
            AppConfig(name="TestApp", environment="invalid")
        errors = exc_info.value.errors()
        assert any(err["loc"] == ("environment",) for err in errors)

    def test_app_config_environment_case_insensitive(self) -> None:
        """Test environment is case insensitive."""
        config = AppConfig(name="TestApp", environment="PRODUCTION")
        assert config.environment == "production"


class TestFullConfig:
    """Test FullConfig schema."""

    def test_valid_full_config(self) -> None:
        """Test valid full configuration."""
        config = FullConfig(
            app=AppConfig(name="TestApp"),
            database=DatabaseConfig(host="localhost", port=27017, name="testdb"),
            cache=CacheConfig(backend="redis"),
            security=SecurityConfig(jwt_secret="a" * 32),
        )
        assert config.app.name == "TestApp"
        assert config.database.host == "localhost"
        assert config.cache.backend == "redis"
        assert len(config.security.jwt_secret) == 32

    def test_full_config_minimal(self) -> None:
        """Test full configuration with only required app section."""
        config = FullConfig(app=AppConfig(name="TestApp"))
        assert config.app.name == "TestApp"
        assert config.database is None
        assert config.cache is None
        assert config.security is None


class TestValidationResult:
    """Test ValidationResult class."""

    def test_validation_result_valid(self) -> None:
        """Test ValidationResult for valid config."""
        result = ValidationResult(
            valid=True, errors=[], warnings=[], config={"app": {"name": "TestApp"}}
        )
        assert result.valid is True
        assert bool(result) is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 0
        assert result.config is not None

    def test_validation_result_invalid(self) -> None:
        """Test ValidationResult for invalid config."""
        result = ValidationResult(valid=False, errors=["Error 1", "Error 2"])
        assert result.valid is False
        assert bool(result) is False
        assert len(result.errors) == 2
        assert result.config is None

    def test_validation_result_with_warnings(self) -> None:
        """Test ValidationResult with warnings."""
        result = ValidationResult(
            valid=True,
            warnings=["Warning 1"],
            config={"app": {"name": "TestApp"}},
        )
        assert result.valid is True
        assert len(result.warnings) == 1

    def test_validation_result_repr(self) -> None:
        """Test ValidationResult string representation."""
        result = ValidationResult(valid=True, errors=[], warnings=["Warning 1"])
        repr_str = repr(result)
        assert "Valid" in repr_str
        assert "errors=0" in repr_str
        assert "warnings=1" in repr_str


class TestConfigValidatorBasic:
    """Test ConfigValidator basic functionality."""

    def test_validator_init_default(self) -> None:
        """Test validator initialization with defaults."""
        validator = ConfigValidator()
        assert validator.schema == FullConfig
        assert validator.strict is True

    def test_validator_init_custom_schema(self) -> None:
        """Test validator initialization with custom schema."""
        validator = ConfigValidator(schema=AppConfig, strict=False)
        assert validator.schema == AppConfig
        assert validator.strict is False

    def test_validate_valid_config(self) -> None:
        """Test validating a valid configuration."""
        validator = ConfigValidator()
        config = {"app": {"name": "TestApp", "port": 8000}}
        result = validator.validate(config)
        assert result.valid is True
        assert len(result.errors) == 0
        assert result.config is not None
        assert result.config["app"]["name"] == "TestApp"

    def test_validate_invalid_config_strict(self) -> None:
        """Test validating invalid config in strict mode."""
        validator = ConfigValidator(strict=True)
        config = {"app": {"name": "TestApp", "port": 70000}}  # Invalid port
        with pytest.raises(ValidationError):
            validator.validate(config)

    def test_validate_invalid_config_non_strict(self) -> None:
        """Test validating invalid config in non-strict mode."""
        validator = ConfigValidator(strict=False)
        config = {"app": {"name": "TestApp", "port": 70000}}  # Invalid port
        result = validator.validate(config)
        assert result.valid is False
        assert len(result.errors) > 0
        assert result.config is None

    def test_validate_missing_required_field(self) -> None:
        """Test validation with missing required field."""
        validator = ConfigValidator(strict=False)
        config = {}  # Missing required 'app' field
        result = validator.validate(config)
        assert result.valid is False
        assert any("Missing required field" in err for err in result.errors)


class TestConfigValidatorErrorFormatting:
    """Test ConfigValidator error message formatting."""

    def test_format_missing_field_error(self) -> None:
        """Test formatting of missing field errors."""
        validator = ConfigValidator(strict=False)
        config = {}
        result = validator.validate(config)
        assert any("Missing required field: 'app'" in err for err in result.errors)

    def test_format_value_error(self) -> None:
        """Test formatting of value errors."""
        validator = ConfigValidator(strict=False)
        config = {
            "app": {"name": "TestApp"},
            "database": {"host": "localhost", "port": 27017, "name": "test@db"},
        }
        result = validator.validate(config)
        assert any("Invalid value for" in err for err in result.errors)

    def test_format_type_error(self) -> None:
        """Test formatting of type errors."""
        validator = ConfigValidator(strict=False)
        config = {"app": {"name": "TestApp", "port": "not_a_number"}}
        result = validator.validate(config)
        assert any(
            "Invalid type for" in err or "Validation error for" in err for err in result.errors
        )

    def test_format_range_error(self) -> None:
        """Test formatting of range errors."""
        validator = ConfigValidator(strict=False)
        config = {"app": {"name": "TestApp", "port": 70000}}
        result = validator.validate(config)
        assert any("out of range" in err or "Validation error for" in err for err in result.errors)


class TestConfigValidatorInconsistencies:
    """Test ConfigValidator inconsistency detection."""

    def test_detect_debug_in_production(self) -> None:
        """Test detection of debug mode in production."""
        validator = ConfigValidator()
        config = {"app": {"name": "TestApp", "environment": "production", "debug": True}}
        result = validator.validate(config)
        assert result.valid is True
        assert any("Debug mode is enabled in production" in warn for warn in result.warnings)

    def test_detect_small_pool_size_production(self) -> None:
        """Test detection of small pool size in production."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp", "environment": "production"},
            "database": {"host": "localhost", "port": 27017, "name": "testdb", "pool_size": 5},
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any("pool size" in warn and "production" in warn for warn in result.warnings)

    def test_detect_small_timeout(self) -> None:
        """Test detection of very small database timeout."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp"},
            "database": {"host": "localhost", "port": 27017, "name": "testdb", "timeout": 3},
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any("timeout is very small" in warn for warn in result.warnings)

    def test_detect_cache_disabled_but_configured(self) -> None:
        """Test detection of disabled cache with configuration."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp"},
            "cache": {"enabled": False, "ttl": 300},
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any(
            "Cache is disabled but configuration is provided" in warn for warn in result.warnings
        )

    def test_detect_short_cache_ttl(self) -> None:
        """Test detection of very short cache TTL."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp"},
            "cache": {"ttl": 5},
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any("Cache TTL is very short" in warn for warn in result.warnings)

    def test_detect_short_jwt_secret(self) -> None:
        """Test detection of short JWT secret."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp"},
            "security": {"jwt_secret": "a" * 40},  # Less than 64 chars
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any("JWT secret is shorter than 64 characters" in warn for warn in result.warnings)

    def test_detect_long_token_expiration(self) -> None:
        """Test detection of long token expiration in production."""
        validator = ConfigValidator()
        config = {
            "app": {"name": "TestApp", "environment": "production"},
            "security": {"jwt_secret": "a" * 64, "access_token_expire": 120},
        }
        result = validator.validate(config)
        assert result.valid is True
        assert any(
            "Access token expiration" in warn and "long for production" in warn
            for warn in result.warnings
        )

    def test_detect_port_80_in_development(self) -> None:
        """Test detection of port 80 in development."""
        validator = ConfigValidator()
        config = {"app": {"name": "TestApp", "environment": "development", "port": 80}}
        result = validator.validate(config)
        assert result.valid is True
        assert any("port 80" in warn and "development" in warn for warn in result.warnings)

    def test_no_inconsistencies_when_disabled(self) -> None:
        """Test that inconsistencies are not detected when disabled."""
        validator = ConfigValidator()
        config = {"app": {"name": "TestApp", "environment": "production", "debug": True}}
        result = validator.validate(config, detect_inconsistencies=False)
        assert result.valid is True
        assert len(result.warnings) == 0


class TestConfigValidatorFile:
    """Test ConfigValidator file validation."""

    def test_validate_file_valid(self, tmp_path: Path) -> None:
        """Test validating a valid YAML file."""
        yaml_file = tmp_path / "config.yaml"
        yaml_file.write_text(
            """
app:
  name: TestApp
  port: 8000
database:
  host: localhost
  port: 27017
  name: testdb
"""
        )

        validator = ConfigValidator()
        result = validator.validate_file(yaml_file)
        assert result.valid is True
        assert result.config is not None
        assert result.config["app"]["name"] == "TestApp"

    def test_validate_file_invalid_yaml(self, tmp_path: Path) -> None:
        """Test validating an invalid YAML file."""
        yaml_file = tmp_path / "config.yaml"
        yaml_file.write_text("invalid: yaml: content: [")

        validator = ConfigValidator()
        result = validator.validate_file(yaml_file)
        assert result.valid is False
        assert any("Failed to load YAML file" in err for err in result.errors)

    def test_validate_file_not_found(self) -> None:
        """Test validating a non-existent file."""
        validator = ConfigValidator()
        result = validator.validate_file("/nonexistent/config.yaml")
        assert result.valid is False
        assert any("Failed to load YAML file" in err for err in result.errors)

    def test_validate_file_with_inconsistencies(self, tmp_path: Path) -> None:
        """Test validating a file with inconsistencies."""
        yaml_file = tmp_path / "config.yaml"
        yaml_file.write_text(
            """
app:
  name: TestApp
  environment: production
  debug: true
"""
        )

        validator = ConfigValidator()
        result = validator.validate_file(yaml_file)
        assert result.valid is True
        assert any("Debug mode is enabled in production" in warn for warn in result.warnings)


class TestValidateConfigFunction:
    """Test validate_config convenience function."""

    def test_validate_config_function_valid(self) -> None:
        """Test validate_config function with valid config."""
        config = {"app": {"name": "TestApp", "port": 8000}}
        result = validate_config(config, strict=False)
        assert result.valid is True
        assert result.config is not None

    def test_validate_config_function_invalid(self) -> None:
        """Test validate_config function with invalid config."""
        config = {"app": {"name": "TestApp", "port": 70000}}
        result = validate_config(config, strict=False)
        assert result.valid is False
        assert len(result.errors) > 0

    def test_validate_config_function_custom_schema(self) -> None:
        """Test validate_config function with custom schema."""
        config = {"name": "TestApp", "port": 8000}
        result = validate_config(config, schema=AppConfig, strict=False)
        assert result.valid is True
        assert result.config["name"] == "TestApp"

    def test_validate_config_function_strict_mode(self) -> None:
        """Test validate_config function in strict mode."""
        config = {"app": {"name": "TestApp", "port": 70000}}
        with pytest.raises(ValidationError):
            validate_config(config, strict=True)


class TestConfigValidatorIntegration:
    """Test ConfigValidator integration scenarios."""

    def test_full_config_validation(self) -> None:
        """Test validation of a complete configuration."""
        config = {
            "app": {
                "name": "MyApp",
                "version": "1.0.0",
                "environment": "production",
                "debug": False,
                "host": "0.0.0.0",
                "port": 8000,
            },
            "database": {
                "host": "db.example.com",
                "port": 27017,
                "name": "myapp_db",
                "username": "dbuser",
                "password": "dbpass",
                "pool_size": 50,
                "timeout": 60,
            },
            "cache": {"enabled": True, "ttl": 600, "max_size": 5000, "backend": "redis"},
            "security": {
                "jwt_secret": "a" * 64,
                "jwt_algorithm": "HS256",
                "access_token_expire": 30,
                "refresh_token_expire": 7,
                "cors_origins": ["http://localhost:3000", "https://app.example.com"],
            },
        }

        validator = ConfigValidator()
        result = validator.validate(config)
        assert result.valid is True
        assert result.config is not None
        assert len(result.warnings) == 0  # No inconsistencies

    def test_multiple_inconsistencies(self) -> None:
        """Test detection of multiple inconsistencies."""
        config = {
            "app": {
                "name": "MyApp",
                "environment": "production",
                "debug": True,  # Inconsistency 1
            },
            "database": {
                "host": "localhost",
                "port": 27017,
                "name": "testdb",
                "pool_size": 5,  # Inconsistency 2
                "timeout": 3,  # Inconsistency 3
            },
            "cache": {"enabled": False, "ttl": 5},  # Inconsistencies 4 & 5
            "security": {
                "jwt_secret": "a" * 40,  # Inconsistency 6 (< 64 chars)
                "access_token_expire": 120,  # Inconsistency 7
            },
        }

        validator = ConfigValidator()
        result = validator.validate(config)
        assert result.valid is True
        assert len(result.warnings) >= 5  # Multiple warnings detected

    def test_partial_config_validation(self) -> None:
        """Test validation of partial configuration."""
        config = {
            "app": {"name": "MinimalApp"},
            "security": {"jwt_secret": "a" * 64},
        }

        validator = ConfigValidator()
        result = validator.validate(config)
        assert result.valid is True
        assert result.config["app"]["name"] == "MinimalApp"
        assert result.config["database"] is None
        assert result.config["cache"] is None
