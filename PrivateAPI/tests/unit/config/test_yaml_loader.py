"""
Unit tests for YAML configuration loader.

Tests the YAMLConfigLoader class and related functionality for loading,
parsing, validating, and merging YAML configuration files.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
import yaml
from pydantic import BaseModel, ValidationError

from app.config.yaml_loader import (
    YAMLConfigLoader,
    YAMLConfigSchema,
    load_yaml_config,
)

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def temp_yaml_file(tmp_path: Path) -> Path:
    """
    Create a temporary YAML file for testing.

    Parameters
    ----------
    tmp_path : Path
        Pytest temporary directory fixture

    Returns
    -------
    Path
        Path to the temporary YAML file
    """
    yaml_file = tmp_path / "test_config.yaml"
    config_data = {
        "app": {"name": "TestApp", "version": "1.0.0", "debug": True},
        "database": {
            "mongodb": {"url": "mongodb://localhost:27017", "db_name": "testdb"},
            "redis": {"url": "redis://localhost:6379"},
        },
        "security": {"jwt_secret": "test_secret", "algorithm": "HS256"},
    }
    with yaml_file.open("w") as f:
        yaml.safe_dump(config_data, f)
    return yaml_file


@pytest.fixture
def invalid_yaml_file(tmp_path: Path) -> Path:
    """
    Create an invalid YAML file for testing.

    Parameters
    ----------
    tmp_path : Path
        Pytest temporary directory fixture

    Returns
    -------
    Path
        Path to the invalid YAML file
    """
    yaml_file = tmp_path / "invalid_config.yaml"
    with yaml_file.open("w") as f:
        f.write("invalid: yaml: content:\n  - broken")
    return yaml_file


@pytest.fixture
def empty_yaml_file(tmp_path: Path) -> Path:
    """
    Create an empty YAML file for testing.

    Parameters
    ----------
    tmp_path : Path
        Pytest temporary directory fixture

    Returns
    -------
    Path
        Path to the empty YAML file
    """
    yaml_file = tmp_path / "empty_config.yaml"
    yaml_file.touch()
    return yaml_file


@pytest.fixture
def non_dict_yaml_file(tmp_path: Path) -> Path:
    """
    Create a YAML file with non-dict root for testing.

    Parameters
    ----------
    tmp_path : Path
        Pytest temporary directory fixture

    Returns
    -------
    Path
        Path to the YAML file
    """
    yaml_file = tmp_path / "non_dict.yaml"
    with yaml_file.open("w") as f:
        yaml.safe_dump(["item1", "item2", "item3"], f)
    return yaml_file


class TestYAMLConfigSchema:
    """Test suite for YAMLConfigSchema validation."""

    def test_valid_config_structure(self) -> None:
        """Test validation of a valid configuration structure."""
        config = {
            "app": {"name": "TestApp"},
            "database": {"mongodb": {"url": "mongodb://localhost"}},
            "security": {"jwt_secret": "secret"},
        }
        schema = YAMLConfigSchema(**config)
        assert schema.app == {"name": "TestApp"}
        assert schema.database == {"mongodb": {"url": "mongodb://localhost"}}
        assert schema.security == {"jwt_secret": "secret"}

    def test_optional_sections(self) -> None:
        """Test that all sections are optional."""
        schema = YAMLConfigSchema()
        assert schema.app is None
        assert schema.database is None
        assert schema.security is None
        assert schema.custom is None

    def test_empty_dict_validation_error(self) -> None:
        """Test that empty configuration sections raise validation errors."""
        with pytest.raises(ValidationError) as exc_info:
            YAMLConfigSchema(app={})
        assert "Configuration section cannot be empty" in str(exc_info.value)

    def test_custom_section(self) -> None:
        """Test custom configuration section."""
        config = {"custom": {"feature_flags": {"new_ui": True}}}
        schema = YAMLConfigSchema(**config)
        assert schema.custom == {"feature_flags": {"new_ui": True}}


class TestYAMLConfigLoader:
    """Test suite for YAMLConfigLoader class."""

    def test_init_default_schema(self) -> None:
        """Test loader initialization with default schema."""
        loader = YAMLConfigLoader()
        assert loader.schema == YAMLConfigSchema
        assert loader.strict is False

    def test_init_custom_schema(self) -> None:
        """Test loader initialization with custom schema."""

        class CustomSchema(BaseModel):
            custom_field: str

        loader = YAMLConfigLoader(schema=CustomSchema, strict=True)
        assert loader.schema == CustomSchema
        assert loader.strict is True

    def test_load_config_success(self, temp_yaml_file: Path) -> None:
        """Test successful configuration file loading."""
        loader = YAMLConfigLoader()
        config = loader.load_config(temp_yaml_file)

        assert isinstance(config, dict)
        assert config["app"]["name"] == "TestApp"
        assert config["app"]["version"] == "1.0.0"
        assert config["database"]["mongodb"]["url"] == "mongodb://localhost:27017"
        assert config["security"]["jwt_secret"] == "test_secret"

    def test_load_config_with_string_path(self, temp_yaml_file: Path) -> None:
        """Test loading configuration with string path."""
        loader = YAMLConfigLoader()
        config = loader.load_config(str(temp_yaml_file))

        assert isinstance(config, dict)
        assert config["app"]["name"] == "TestApp"

    def test_load_config_file_not_found(self) -> None:
        """Test loading non-existent configuration file."""
        loader = YAMLConfigLoader()
        with pytest.raises(FileNotFoundError) as exc_info:
            loader.load_config("non_existent_config.yaml")
        assert "Configuration file not found" in str(exc_info.value)

    def test_load_config_invalid_path(self, tmp_path: Path) -> None:
        """Test loading with directory path instead of file."""
        loader = YAMLConfigLoader()
        with pytest.raises(ValueError, match="Path is not a file"):
            loader.load_config(tmp_path)

    def test_load_config_invalid_yaml(self, invalid_yaml_file: Path) -> None:
        """Test loading malformed YAML file."""
        loader = YAMLConfigLoader()
        with pytest.raises(yaml.YAMLError) as exc_info:
            loader.load_config(invalid_yaml_file)
        assert "Failed to parse YAML file" in str(exc_info.value)

    def test_load_config_empty_file(self, empty_yaml_file: Path) -> None:
        """Test loading empty YAML file."""
        loader = YAMLConfigLoader()
        config = loader.load_config(empty_yaml_file, validate=False)
        assert config == {}

    def test_load_config_non_dict_root(self, non_dict_yaml_file: Path) -> None:
        """Test loading YAML file with non-dictionary root."""
        loader = YAMLConfigLoader()
        with pytest.raises(TypeError, match="YAML root must be a mapping/dictionary"):
            loader.load_config(non_dict_yaml_file)

    def test_load_config_no_validation(self, temp_yaml_file: Path) -> None:
        """Test loading without validation."""
        loader = YAMLConfigLoader()
        config = loader.load_config(temp_yaml_file, validate=False)
        assert isinstance(config, dict)

    def test_load_config_validation_strict_mode(self, tmp_path: Path) -> None:
        """Test validation in strict mode with invalid data."""
        yaml_file = tmp_path / "invalid_structure.yaml"
        with yaml_file.open("w") as f:
            yaml.safe_dump({"app": {}}, f)  # Empty section - invalid

        loader = YAMLConfigLoader(strict=True)
        with pytest.raises(ValidationError):
            loader.load_config(yaml_file, validate=True)

    def test_load_config_validation_non_strict_mode(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Test validation in non-strict mode with invalid data."""
        yaml_file = tmp_path / "invalid_structure.yaml"
        with yaml_file.open("w") as f:
            yaml.safe_dump({"app": {}}, f)  # Empty section - invalid

        loader = YAMLConfigLoader(strict=False)
        config = loader.load_config(yaml_file, validate=True)

        assert isinstance(config, dict)
        assert "Configuration validation warning" in caplog.text


class TestYAMLConfigLoaderMerge:
    """Test suite for multiple configuration file merging."""

    def test_load_multiple_configs(self, tmp_path: Path) -> None:
        """Test loading and merging multiple configuration files."""
        base_file = tmp_path / "base.yaml"
        override_file = tmp_path / "override.yaml"

        base_config = {
            "app": {"name": "BaseApp", "version": "1.0.0", "debug": False},
            "database": {"mongodb": {"url": "mongodb://localhost:27017"}},
        }
        override_config = {
            "app": {"debug": True, "environment": "development"},
            "security": {"jwt_secret": "override_secret"},
        }

        with base_file.open("w") as f:
            yaml.safe_dump(base_config, f)
        with override_file.open("w") as f:
            yaml.safe_dump(override_config, f)

        loader = YAMLConfigLoader()
        merged = loader.load_multiple([base_file, override_file])

        assert merged["app"]["name"] == "BaseApp"
        assert merged["app"]["version"] == "1.0.0"
        assert merged["app"]["debug"] is True
        assert merged["app"]["environment"] == "development"
        assert merged["database"]["mongodb"]["url"] == "mongodb://localhost:27017"
        assert merged["security"]["jwt_secret"] == "override_secret"

    def test_deep_merge_nested_dicts(self) -> None:
        """Test deep merging of nested dictionaries."""
        loader = YAMLConfigLoader()

        base: dict[str, Any] = {
            "level1": {"level2": {"key1": "value1", "key2": "value2"}},
            "other": "data",
        }
        override: dict[str, Any] = {
            "level1": {"level2": {"key2": "new_value2", "key3": "value3"}},
            "new_key": "new_data",
        }

        result = loader._deep_merge(base, override)

        assert result["level1"]["level2"]["key1"] == "value1"
        assert result["level1"]["level2"]["key2"] == "new_value2"
        assert result["level1"]["level2"]["key3"] == "value3"
        assert result["other"] == "data"
        assert result["new_key"] == "new_data"

    def test_deep_merge_list_override(self) -> None:
        """Test that lists are replaced, not merged."""
        loader = YAMLConfigLoader()

        base: dict[str, Any] = {"items": [1, 2, 3]}
        override: dict[str, Any] = {"items": [4, 5]}

        result = loader._deep_merge(base, override)
        assert result["items"] == [4, 5]


class TestYAMLConfigLoaderDump:
    """Test suite for configuration dumping functionality."""

    def test_dump_config_success(self, tmp_path: Path) -> None:
        """Test successful configuration file writing."""
        output_file = tmp_path / "output.yaml"
        config_data = {
            "app": {"name": "TestApp", "version": "2.0.0"},
            "database": {"mongodb": {"url": "mongodb://localhost"}},
        }

        loader = YAMLConfigLoader()
        loader.dump_config(config_data, output_file, validate=False)

        assert output_file.exists()

        with output_file.open() as f:
            loaded_data = yaml.safe_load(f)

        assert loaded_data == config_data

    def test_dump_config_creates_directories(self, tmp_path: Path) -> None:
        """Test that dump_config creates parent directories if needed."""
        output_file = tmp_path / "nested" / "dir" / "config.yaml"
        config_data = {"app": {"name": "TestApp"}}

        loader = YAMLConfigLoader()
        loader.dump_config(config_data, output_file, validate=False)

        assert output_file.exists()
        assert output_file.parent.exists()

    def test_dump_config_with_validation(self, tmp_path: Path) -> None:
        """Test dumping with validation enabled."""
        output_file = tmp_path / "validated.yaml"
        config_data = {"app": {"name": "TestApp"}, "database": {"key": "value"}}

        loader = YAMLConfigLoader(strict=False)
        loader.dump_config(config_data, output_file, validate=True)

        assert output_file.exists()

    def test_dump_config_validation_strict_error(self, tmp_path: Path) -> None:
        """Test dumping invalid data in strict mode."""
        output_file = tmp_path / "invalid.yaml"
        config_data = {"app": {}}  # Empty section - invalid

        loader = YAMLConfigLoader(strict=True)
        with pytest.raises(ValidationError):
            loader.dump_config(config_data, output_file, validate=True)


class TestLoadYAMLConfigFunction:
    """Test suite for the convenience function load_yaml_config."""

    def test_load_yaml_config_default_params(self, temp_yaml_file: Path) -> None:
        """Test load_yaml_config with default parameters."""
        config = load_yaml_config(temp_yaml_file)

        assert isinstance(config, dict)
        assert config["app"]["name"] == "TestApp"

    def test_load_yaml_config_custom_schema(self, tmp_path: Path) -> None:
        """Test load_yaml_config with custom schema."""

        class CustomSchema(BaseModel):
            custom_field: str

        yaml_file = tmp_path / "custom.yaml"
        with yaml_file.open("w") as f:
            yaml.safe_dump({"custom_field": "test_value"}, f)

        config = load_yaml_config(yaml_file, schema=CustomSchema, strict=False)
        assert config["custom_field"] == "test_value"

    def test_load_yaml_config_no_validation(self, temp_yaml_file: Path) -> None:
        """Test load_yaml_config without validation."""
        config = load_yaml_config(temp_yaml_file, validate=False)
        assert isinstance(config, dict)

    def test_load_yaml_config_strict_mode(self, tmp_path: Path) -> None:
        """Test load_yaml_config in strict mode with invalid data."""
        yaml_file = tmp_path / "invalid.yaml"
        with yaml_file.open("w") as f:
            yaml.safe_dump({"app": {}}, f)

        with pytest.raises(ValidationError):
            load_yaml_config(yaml_file, strict=True)
