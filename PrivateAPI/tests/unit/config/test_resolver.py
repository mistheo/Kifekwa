"""
Unit tests for configuration resolver.

Tests the ConfigResolver class and priority-based configuration merging
from decorators, YAML files, and environment variables.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any
from unittest.mock import MagicMock, patch

import pytest
import yaml

from app.config.resolver import ConfigPriority, ConfigResolver
from app.config.yaml_loader import YAMLConfigLoader

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def mock_settings() -> MagicMock:
    """
    Create a mock Settings object.

    Returns
    -------
    MagicMock
        Mock settings instance
    """
    settings = MagicMock()
    settings.APP_NAME = "TestApp"
    settings.DEBUG = True
    settings.MONGODB_URL = "mongodb://localhost:27017"
    return settings


@pytest.fixture
def yaml_config_file(tmp_path: Path) -> Path:
    """
    Create a YAML configuration file for testing.

    Parameters
    ----------
    tmp_path : Path
        Pytest temporary directory

    Returns
    -------
    Path
        Path to the YAML configuration file
    """
    config_file = tmp_path / "config.yaml"
    config_data = {
        "app": {"name": "YamlApp", "timeout": 60, "debug": False},
        "database": {"host": "yaml-db.example.com", "port": 5432},
        "cache": {"ttl": 300},
    }
    with config_file.open("w") as f:
        yaml.safe_dump(config_data, f)
    return config_file


class TestConfigPriority:
    """Test suite for ConfigPriority enum."""

    def test_priority_values(self) -> None:
        """Test that priority values are ordered correctly."""
        assert ConfigPriority.DECORATOR.value == 1
        assert ConfigPriority.YAML.value == 2
        assert ConfigPriority.ENV.value == 3

    def test_priority_ordering(self) -> None:
        """Test that priorities are ordered from lowest to highest."""
        assert ConfigPriority.DECORATOR.value < ConfigPriority.YAML.value
        assert ConfigPriority.YAML.value < ConfigPriority.ENV.value


class TestConfigResolverInit:
    """Test suite for ConfigResolver initialization."""

    def test_init_default(self, mock_settings: MagicMock) -> None:
        """Test initialization with default parameters."""
        with patch("app.config.resolver.get_settings", return_value=mock_settings):
            resolver = ConfigResolver()
            assert resolver.settings == mock_settings
            assert isinstance(resolver.yaml_loader, YAMLConfigLoader)
            assert resolver.yaml_config == {}

    def test_init_with_settings(self, mock_settings: MagicMock) -> None:
        """Test initialization with custom settings."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver.settings == mock_settings

    def test_init_with_yaml_path(self, yaml_config_file: Path, mock_settings: MagicMock) -> None:
        """Test initialization with YAML path."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        assert resolver.yaml_config["app"]["name"] == "YamlApp"
        assert resolver.yaml_config["database"]["host"] == "yaml-db.example.com"

    def test_init_with_custom_loader(self, mock_settings: MagicMock) -> None:
        """Test initialization with custom YAML loader."""
        custom_loader = YAMLConfigLoader()
        resolver = ConfigResolver(yaml_loader=custom_loader, settings=mock_settings)
        assert resolver.yaml_loader is custom_loader


class TestConfigResolverLoadYaml:
    """Test suite for YAML loading functionality."""

    def test_load_yaml_success(self, yaml_config_file: Path, mock_settings: MagicMock) -> None:
        """Test successful YAML loading."""
        resolver = ConfigResolver(settings=mock_settings)
        resolver.load_yaml(yaml_config_file)
        assert resolver.yaml_config["app"]["name"] == "YamlApp"

    def test_load_yaml_file_not_found(self, mock_settings: MagicMock) -> None:
        """Test loading non-existent YAML file."""
        resolver = ConfigResolver(settings=mock_settings)
        with pytest.raises(FileNotFoundError):
            resolver.load_yaml("nonexistent.yaml")

    def test_load_yaml_no_validation(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test loading YAML without validation."""
        resolver = ConfigResolver(settings=mock_settings)
        resolver.load_yaml(yaml_config_file, validate=False)
        assert resolver.yaml_config["app"]["name"] == "YamlApp"


class TestConfigResolverResolve:
    """Test suite for configuration resolution."""

    def test_resolve_decorator_only(self, mock_settings: MagicMock) -> None:
        """Test resolution with only decorator config."""
        resolver = ConfigResolver(settings=mock_settings)
        decorator_config = {"host": "localhost", "port": 8000}
        result = resolver.resolve(decorator_config=decorator_config)
        assert result["host"] == "localhost"
        assert result["port"] == 8000

    def test_resolve_yaml_overrides_decorator(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test that YAML config overrides decorator config."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        decorator_config = {"app": {"name": "DecoratorApp", "timeout": 30}}
        result = resolver.resolve(decorator_config=decorator_config)
        # YAML should override decorator for name and timeout
        assert result["app"]["name"] == "YamlApp"
        assert result["app"]["timeout"] == 60

    def test_resolve_env_overrides_all(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test that env variables override both decorator and YAML."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        decorator_config = {"port": 8000}
        env_overrides = {"PORT": "9000"}
        result = resolver.resolve(decorator_config=decorator_config, env_overrides=env_overrides)
        assert result["port"] == "9000"

    def test_resolve_with_yaml_section(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test resolution with specific YAML section."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        result = resolver.resolve(yaml_section="app")
        assert result["name"] == "YamlApp"
        assert result["timeout"] == 60

    def test_resolve_with_env_prefix(self, mock_settings: MagicMock) -> None:
        """Test resolution with environment variable prefix."""
        resolver = ConfigResolver(settings=mock_settings)
        env_overrides = {"APP_HOST": "example.com", "APP_PORT": "3000"}
        result = resolver.resolve(env_overrides=env_overrides, env_prefix="APP_")
        assert result["host"] == "example.com"
        assert result["port"] == "3000"

    def test_resolve_deep_merge(self, yaml_config_file: Path, mock_settings: MagicMock) -> None:
        """Test deep merging of nested configurations."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        decorator_config = {
            "database": {"host": "localhost", "pool_size": 10},
            "app": {"version": "1.0"},
        }
        result = resolver.resolve(decorator_config=decorator_config)
        # Should have merged database configs
        assert result["database"]["host"] == "yaml-db.example.com"  # From YAML
        assert result["database"]["port"] == 5432  # From YAML
        assert result["database"]["pool_size"] == 10  # From decorator
        assert result["app"]["version"] == "1.0"  # From decorator

    def test_resolve_empty_configs(self, mock_settings: MagicMock) -> None:
        """Test resolution with all empty configs."""
        resolver = ConfigResolver(settings=mock_settings)
        result = resolver.resolve()
        assert result == {}


class TestConfigResolverResolveField:
    """Test suite for single field resolution."""

    def test_resolve_field_decorator_value(self, mock_settings: MagicMock) -> None:
        """Test field resolution with decorator value."""
        resolver = ConfigResolver(settings=mock_settings)
        result = resolver.resolve_field("timeout", decorator_value=30)
        assert result == 30

    def test_resolve_field_yaml_overrides_decorator(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test that YAML value overrides decorator value."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        result = resolver.resolve_field("timeout", decorator_value=30, yaml_section="app")
        assert result == 60

    def test_resolve_field_env_overrides_all(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test that env variable overrides all other sources."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        with patch.dict(os.environ, {"TIMEOUT": "120"}):
            result = resolver.resolve_field(
                "timeout", decorator_value=30, yaml_section="app", env_var_name="TIMEOUT"
            )
            assert result == 120

    def test_resolve_field_with_default(self, mock_settings: MagicMock) -> None:
        """Test field resolution with default value."""
        resolver = ConfigResolver(settings=mock_settings)
        result = resolver.resolve_field("missing_field", default="default_value")
        assert result == "default_value"

    def test_resolve_field_custom_env_var(self, mock_settings: MagicMock) -> None:
        """Test field resolution with custom env variable name."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(os.environ, {"CUSTOM_VAR": "custom_value"}):
            result = resolver.resolve_field(
                "field", decorator_value="default", env_var_name="CUSTOM_VAR"
            )
            assert result == "custom_value"


class TestConfigResolverGetYamlSection:
    """Test suite for YAML section retrieval."""

    def test_get_yaml_section_root(self, yaml_config_file: Path, mock_settings: MagicMock) -> None:
        """Test getting root section."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        result = resolver._get_yaml_section("app")
        assert result["name"] == "YamlApp"

    def test_get_yaml_section_nested(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test getting nested section with dot notation."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        # First level exists
        result = resolver._get_yaml_section("database")
        assert result["host"] == "yaml-db.example.com"

    def test_get_yaml_section_not_found(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test getting non-existent section."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        result = resolver._get_yaml_section("nonexistent.section")
        assert result == {}


class TestConfigResolverDeepMerge:
    """Test suite for deep merge functionality."""

    def test_deep_merge_flat_dicts(self, mock_settings: MagicMock) -> None:
        """Test merging flat dictionaries."""
        resolver = ConfigResolver(settings=mock_settings)
        base = {"a": 1, "b": 2}
        override: dict[str, Any] = {"b": 3, "c": 4}
        result = resolver._deep_merge(base, override)
        assert result == {"a": 1, "b": 3, "c": 4}

    def test_deep_merge_nested_dicts(self, mock_settings: MagicMock) -> None:
        """Test merging nested dictionaries."""
        resolver = ConfigResolver(settings=mock_settings)
        base: dict[str, Any] = {"level1": {"a": 1, "b": 2}}
        override: dict[str, Any] = {"level1": {"b": 3, "c": 4}}
        result = resolver._deep_merge(base, override)
        assert result["level1"]["a"] == 1
        assert result["level1"]["b"] == 3
        assert result["level1"]["c"] == 4

    def test_deep_merge_preserves_types(self, mock_settings: MagicMock) -> None:
        """Test that merge preserves value types."""
        resolver = ConfigResolver(settings=mock_settings)
        base: dict[str, Any] = {"list": [1, 2], "str": "value"}
        override: dict[str, Any] = {"list": [3, 4], "int": 5}
        result = resolver._deep_merge(base, override)
        assert result["list"] == [3, 4]
        assert result["str"] == "value"
        assert result["int"] == 5


class TestConfigResolverConvertEnvValue:
    """Test suite for environment value conversion."""

    def test_convert_bool_true(self, mock_settings: MagicMock) -> None:
        """Test converting string to boolean true."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver._convert_env_value("true", bool) is True
        assert resolver._convert_env_value("1", bool) is True
        assert resolver._convert_env_value("yes", bool) is True
        assert resolver._convert_env_value("on", bool) is True

    def test_convert_bool_false(self, mock_settings: MagicMock) -> None:
        """Test converting string to boolean false."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver._convert_env_value("false", bool) is False
        assert resolver._convert_env_value("0", bool) is False
        assert resolver._convert_env_value("no", bool) is False

    def test_convert_int(self, mock_settings: MagicMock) -> None:
        """Test converting string to integer."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver._convert_env_value("42", int) == 42
        assert resolver._convert_env_value("-10", int) == -10

    def test_convert_float(self, mock_settings: MagicMock) -> None:
        """Test converting string to float."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver._convert_env_value("3.14", float) == 3.14
        assert resolver._convert_env_value("-2.5", float) == -2.5

    def test_convert_string(self, mock_settings: MagicMock) -> None:
        """Test keeping string as string."""
        resolver = ConfigResolver(settings=mock_settings)
        assert resolver._convert_env_value("hello", str) == "hello"


class TestConfigResolverGetPriorityInfo:
    """Test suite for priority information retrieval."""

    def test_get_priority_info_decorator_source(self, mock_settings: MagicMock) -> None:
        """Test priority info when decorator is the source."""
        resolver = ConfigResolver(settings=mock_settings)
        info = resolver.get_priority_info("timeout", decorator_value=30)
        assert info["field"] == "timeout"
        assert info["source"] == "decorator"
        assert info["final_value"] == 30
        assert info["values"]["decorator"] == 30
        assert info["values"]["yaml"] is None
        assert info["values"]["env"] is None

    def test_get_priority_info_yaml_source(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test priority info when YAML is the source."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        info = resolver.get_priority_info("timeout", decorator_value=30, yaml_section="app")
        assert info["source"] == "yaml"
        assert info["final_value"] == 60
        assert info["values"]["decorator"] == 30
        assert info["values"]["yaml"] == 60

    def test_get_priority_info_env_source(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test priority info when env is the source."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)
        with patch.dict(os.environ, {"TIMEOUT": "120"}):
            info = resolver.get_priority_info(
                "timeout",
                decorator_value=30,
                yaml_section="app",
                env_var_name="TIMEOUT",
            )
            assert info["source"] == "env"
            assert info["final_value"] == 120
            assert info["values"]["env"] == "120"


class TestConfigResolverIntegration:
    """Integration tests for ConfigResolver."""

    def test_full_priority_chain(self, yaml_config_file: Path, mock_settings: MagicMock) -> None:
        """Test complete priority chain: decorator < yaml < env."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)

        decorator_config = {"name": "DecoratorApp", "timeout": 30, "version": "1.0"}

        env_overrides = {"NAME": "EnvApp"}

        result = resolver.resolve(
            decorator_config=decorator_config,
            yaml_section="app",
            env_overrides=env_overrides,
        )

        # Name should come from env (highest priority)
        assert result["name"] == "EnvApp"
        # Timeout should come from YAML (medium priority)
        assert result["timeout"] == 60
        # Version should come from decorator (lowest priority, no override)
        assert result["version"] == "1.0"

    def test_multiple_yaml_sections(self, tmp_path: Path, mock_settings: MagicMock) -> None:
        """Test resolving from multiple YAML sections."""
        config_file = tmp_path / "multi_config.yaml"
        config_data = {
            "section1": {"value1": "a", "shared": "section1"},
            "section2": {"value2": "b", "shared": "section2"},
        }
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        resolver = ConfigResolver(yaml_path=config_file, settings=mock_settings)

        result1 = resolver.resolve(yaml_section="section1")
        assert result1["value1"] == "a"
        assert result1["shared"] == "section1"

        result2 = resolver.resolve(yaml_section="section2")
        assert result2["value2"] == "b"
        assert result2["shared"] == "section2"


class TestConfigResolverAutoEnv:
    """Test suite for automatic environment variable loading."""

    def test_auto_env_with_prefix(self, mock_settings: MagicMock) -> None:
        """Test automatic environment variable loading with prefix."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ, {"APP_HOST": "example.com", "APP_PORT": "3000", "OTHER": "ignored"}
        ):
            result = resolver.resolve(env_prefix="APP_", auto_env=True)
            assert result["host"] == "example.com"
            assert result["port"] == "3000"
            assert "other" not in result

    def test_auto_env_specific_keys(self, mock_settings: MagicMock) -> None:
        """Test automatic loading of specific environment keys."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ,
            {"APP_HOST": "example.com", "APP_PORT": "3000", "APP_DEBUG": "true"},
        ):
            result = resolver.resolve(env_keys=["APP_HOST", "APP_PORT"], auto_env=True)
            assert result["app_host"] == "example.com"
            assert result["app_port"] == "3000"
            assert "app_debug" not in result

    def test_auto_env_nested_config(self, mock_settings: MagicMock) -> None:
        """Test automatic loading with nested configuration using double underscore."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ,
            {
                "APP_DATABASE__HOST": "db.example.com",
                "APP_DATABASE__PORT": "5432",
                "APP_CACHE__TTL": "300",
            },
        ):
            result = resolver.resolve(env_prefix="APP_", auto_env=True)
            assert result["database"]["host"] == "db.example.com"
            assert result["database"]["port"] == "5432"
            assert result["cache"]["ttl"] == "300"

    def test_auto_env_with_explicit_overrides(self, mock_settings: MagicMock) -> None:
        """Test that explicit overrides take precedence over auto-loaded env vars."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(os.environ, {"APP_HOST": "auto.example.com"}):
            result = resolver.resolve(
                env_prefix="APP_",
                auto_env=True,
                env_overrides={"HOST": "explicit.example.com"},
            )
            # Explicit override should win
            assert result["host"] == "explicit.example.com"

    def test_load_from_environ_no_prefix(self, mock_settings: MagicMock) -> None:
        """Test loading from environ without prefix."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ, {"DATABASE_URL": "postgres://localhost", "API_KEY": "secret"}, clear=True
        ):
            result = resolver._load_from_environ(prefix="")
            assert result["database_url"] == "postgres://localhost"
            assert result["api_key"] == "secret"

    def test_load_from_environ_with_prefix(self, mock_settings: MagicMock) -> None:
        """Test loading from environ with prefix."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ,
            {"APP_HOST": "localhost", "APP_PORT": "8000", "OTHER_VAR": "ignored"},
        ):
            result = resolver._load_from_environ(prefix="APP_")
            assert result["host"] == "localhost"
            assert result["port"] == "8000"
            assert "other_var" not in result

    def test_set_nested_value_simple(self, mock_settings: MagicMock) -> None:
        """Test setting simple nested value."""
        resolver = ConfigResolver(settings=mock_settings)
        target: dict[str, Any] = {}
        resolver._set_nested_value(target, ["database", "host"], "localhost")
        assert target["database"]["host"] == "localhost"

    def test_set_nested_value_deep(self, mock_settings: MagicMock) -> None:
        """Test setting deeply nested value."""
        resolver = ConfigResolver(settings=mock_settings)
        target: dict[str, Any] = {}
        resolver._set_nested_value(target, ["app", "db", "pool", "size"], "10")
        assert target["app"]["db"]["pool"]["size"] == "10"

    def test_set_nested_value_existing_dict(self, mock_settings: MagicMock) -> None:
        """Test setting nested value when intermediate dicts exist."""
        resolver = ConfigResolver(settings=mock_settings)
        target: dict[str, Any] = {"database": {"host": "old"}}
        resolver._set_nested_value(target, ["database", "port"], "5432")
        assert target["database"]["host"] == "old"
        assert target["database"]["port"] == "5432"

    def test_set_nested_value_overwrite_non_dict(self, mock_settings: MagicMock) -> None:
        """Test setting nested value overwrites non-dict intermediate values."""
        resolver = ConfigResolver(settings=mock_settings)
        target: dict[str, Any] = {"database": "string_value"}
        resolver._set_nested_value(target, ["database", "host"], "localhost")
        assert isinstance(target["database"], dict)
        assert target["database"]["host"] == "localhost"


class TestConfigResolverNamingConventions:
    """Test suite for environment variable naming conventions."""

    def test_uppercase_to_lowercase(self, mock_settings: MagicMock) -> None:
        """Test conversion from UPPERCASE env vars to lowercase config keys."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(os.environ, {"DATABASE_HOST": "localhost"}):
            result = resolver._load_from_environ()
            assert "database_host" in result
            assert result["database_host"] == "localhost"

    def test_prefix_removal(self, mock_settings: MagicMock) -> None:
        """Test that prefix is correctly removed from env var names."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(os.environ, {"MYAPP_DATABASE_HOST": "localhost"}):
            result = resolver._load_from_environ(prefix="MYAPP_")
            assert "database_host" in result
            assert "myapp_database_host" not in result

    def test_double_underscore_nesting(self, mock_settings: MagicMock) -> None:
        """Test double underscore creates nested structure."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(os.environ, {"DB__HOST": "localhost", "DB__PORT": "5432"}):
            result = resolver._load_from_environ()
            assert result["db"]["host"] == "localhost"
            assert result["db"]["port"] == "5432"

    def test_mixed_single_double_underscore(self, mock_settings: MagicMock) -> None:
        """Test mixing single and double underscores."""
        resolver = ConfigResolver(settings=mock_settings)
        with patch.dict(
            os.environ,
            {"APP_DATABASE__POOL_SIZE": "10", "APP_CACHE_TTL": "300"},
        ):
            result = resolver._load_from_environ(prefix="APP_")
            # Double underscore creates nesting
            assert result["database"]["pool_size"] == "10"
            # Single underscore in key name
            assert result["cache_ttl"] == "300"


class TestConfigResolverEnvIntegration:
    """Integration tests for environment variable support."""

    def test_full_chain_with_auto_env(
        self, yaml_config_file: Path, mock_settings: MagicMock
    ) -> None:
        """Test complete chain with auto environment variable loading."""
        resolver = ConfigResolver(yaml_path=yaml_config_file, settings=mock_settings)

        decorator_config = {"timeout": 30, "retries": 3}

        with patch.dict(
            os.environ,
            {"APP_TIMEOUT": "120", "APP_DEBUG": "true", "APP_NEW_FEATURE": "enabled"},
        ):
            result = resolver.resolve(
                decorator_config=decorator_config,
                yaml_section="app",
                env_prefix="APP_",
                auto_env=True,
            )

            # From env (highest priority) - overrides YAML and decorator
            assert result["timeout"] == "120"
            assert result["debug"] == "true"  # From env
            assert result["new_feature"] == "enabled"  # From env only

            # From YAML (medium priority) - name not in decorator
            assert result["name"] == "YamlApp"

            # From decorator (lowest priority) - retries not in YAML or env
            assert result["retries"] == 3
